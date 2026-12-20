"""Central Orchestrator: understand query -> select agents -> run them -> combine -> recommend -> create approvals.
Design principle: the LLM PLANS and WRITES, but numbers come from agents (code) and data changes need human approval."""
import json, re, time
from datetime import datetime
from . import db, agents as A
from .llm import gemini_json, LLMUnavailable
from .approvals import create_from_actions

KEYWORDS = {
 "sales": "sale sales revenue sell selling growth trend bestseller top-selling declin demand order channel बिक्री सेल राजस्व",
 "finance": "profit loss margin expense cost cash finance financial budget salary rent earning मुनाफा खर्च लाभ नुकसान",
 "inventory": "stock inventory reorder supplier warehouse stockout shortage overstock supply स्टॉक इन्वेंटरी माल",
 "customer": "customer client churn retention loyal loyalty segment clv repeat win-back ग्राहक कस्टमर",
 "marketing": "marketing campaign ads advert roi roas promotion promote channel discount offer influencer कैंपेन विज्ञापन प्रचार",
}
BROAD = "overall whole everything grow improve problem business health strategy decline falling drop plan पूरा बिजनेस सुधार"
DEPENDS = {"finance": ["sales"], "marketing": ["sales"]}

def plan_rule_based(q):
    ql = q.lower(); words = set(re.findall(r"[\w\-]+", ql))
    hit = {k: [w for w in v.split() if w in ql] for k, v in KEYWORDS.items()}
    chosen = [k for k, v in hit.items() if v]
    if any(w in ql for w in BROAD.split()) or not chosen: chosen = list(A.AGENTS)
    for k in list(chosen):
        for d in DEPENDS.get(k, []):
            if d not in chosen and len(chosen) < 4: chosen.append(d)
    order = list(A.AGENTS); chosen = sorted(set(chosen), key=order.index)
    why = {k: ("matched keywords: " + ", ".join(hit[k][:4])) if hit.get(k) else "needed for a complete business picture" for k in chosen}
    return dict(agents=chosen, reasons=why, mode="rule-based")

def plan_with_llm(q):
    p = gemini_json(f"""You are the orchestrator of a multi-agent business intelligence system.
Available agents: sales (revenue, products, channels), finance (P&L, margins, expenses), inventory (stock, stock-outs, reorder),
customer (segments, churn, lifetime value), marketing (campaign ROI, channel spend).
Pick the minimum set of agents needed to answer the business question (use all five for broad strategic questions).
Question: {q}
Return JSON: {{"agents": ["sales"], "reasons": {{"sales": "why"}}}}""")
    ag = [a for a in p.get("agents", []) if a in A.AGENTS]
    if not ag: raise LLMUnavailable("empty plan")
    return dict(agents=ag, reasons={a: str(p.get("reasons", {}).get(a, "selected by Gemini")) for a in ag}, mode="gemini")

def synthesize_rule_based(q, results):
    sev = {"high": 0, "medium": 1, "positive": 2, "low": 3}; findings, recs = [], []
    for r in results:
        for i in sorted(r["insights"], key=lambda z: sev.get(z["severity"], 9))[:2]:
            findings.append(dict(agent=r["agent"], severity=i["severity"], finding=i["text"]))
        for x in r["recommendations"]: recs.append(dict(priority=x["priority"], title=x["text"], owner_agent=r["agent"]))
    pr = {"High": 0, "Medium": 1, "Low": 2}; recs.sort(key=lambda z: pr.get(z["priority"], 3)); findings.sort(key=lambda z: sev.get(z["severity"], 9))
    highs = [f for f in findings if f["severity"] == "high"]
    summary = f"Analysed '{q}' using {len(results)} specialist agent(s). " + " ".join(r["summary"] for r in results[:3]) + (f" {len(highs)} high-priority issue(s) need attention." if highs else "")
    return dict(executive_summary=summary, key_findings=findings[:8], recommendations=recs[:8], risks=[f["finding"] for f in highs[:4]], generated_by="rule-based synthesis")

def synthesize_with_llm(q, results):
    compact = [dict(agent=r["agent"], summary=r["summary"], insights=r["insights"], recommendations=r["recommendations"], evidence=r["evidence"]) for r in results]
    hindi = bool(re.search(r"[\u0900-\u097F]", q))
    p = gemini_json(f"""You are a senior business consultant. Using ONLY the verified agent findings below (do not invent numbers), answer the user's question.
Write in {'Hindi (Devanagari)' if hindi else 'English'}. Question: {q}
Agent findings: {json.dumps(compact)[:14000]}
Return JSON: {{"executive_summary": "3-4 sentences", "key_findings": [{{"agent":"sales","severity":"high|medium|low|positive","finding":"..."}}],
"recommendations": [{{"priority":"High|Medium|Low","title":"specific action","expected_impact":"...","owner_agent":"sales"}}], "risks": ["..."]}}""")
    if not p.get("executive_summary") or not p.get("recommendations"): raise LLMUnavailable("bad synthesis")
    p["generated_by"] = "gemini"; return p

def run(query):
    query = (query or "").strip()[:1000]; trace = []; t0 = time.time()
    def step(name, detail): trace.append(dict(step=name, detail=detail, at_ms=round((time.time() - t0) * 1000)))
    step("Receive query", query)
    try: plan = plan_with_llm(query)
    except LLMUnavailable: plan = plan_rule_based(query)
    step("Select agents", f"{', '.join(plan['agents'])} (planner: {plan['mode']})")
    results = []
    for name in plan["agents"]:
        s = time.time(); r = A.AGENTS[name](); r["reason_selected"] = plan["reasons"].get(name, ""); r["runtime_ms"] = round((time.time() - s) * 1000); results.append(r)
        step(f"Run {r['title']}", f"{r['summary']} ({r['runtime_ms']} ms)")
    try: report = synthesize_with_llm(query, results)
    except LLMUnavailable: report = synthesize_rule_based(query, results)
    step("Combine results", f"{len(report['key_findings'])} findings, {len(report['recommendations'])} recommendations ({report['generated_by']})")
    actions = [dict(a, agent=r["agent"]) for r in results for a in r["actions"]]
    with db.Tx() as tx:
        wid = tx.insert("workflows", dict(query=query, created_at=datetime.now().isoformat(timespec="seconds"), agents=json.dumps(plan["agents"]), trace="[]", report="{}"))
        approvals = create_from_actions(tx, wid, actions)
        step("Approval gate", f"{len(approvals)} action(s) waiting for human approval" if approvals else "No data-changing actions proposed")
        out = dict(id=wid, query=query, planner=plan, trace=trace, agents=results, report=report, approvals=approvals)
        tx.execute("UPDATE workflows SET trace=?, report=? WHERE id=?", (json.dumps(trace), json.dumps(report), wid))
    return out
