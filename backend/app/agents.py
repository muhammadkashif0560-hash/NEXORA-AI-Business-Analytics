"""Five specialist intelligence agents. Each reads REAL data from the database, does the maths in code
(never in the LLM), and returns the same structured JSON contract:
{agent,title,summary,kpis[],insights[],recommendations[],evidence[],charts{},actions[]}"""
import math, os
from collections import defaultdict
from datetime import date, timedelta
from . import db

CUR = os.getenv("CURRENCY", "Rs")
def money(x): 
    x = float(x); a = abs(x)
    s = f"{a/1e6:.2f}M" if a >= 1e6 else f"{a/1e3:.1f}K" if a >= 1e4 else f"{a:,.0f}"
    return f"{'-' if x < 0 else ''}{CUR} {s}"
def pct(a, b): return round((a - b) / b * 100, 1) if b else 0.0
def _d(s): return date.fromisoformat(str(s)[:10])

def as_of():
    r = db.query("SELECT MAX(order_date) AS d FROM orders")
    return _d(r[0]["d"]) if r and r[0]["d"] else date.today()

def lines():
    return db.query("""SELECT o.id AS order_id, o.order_date, o.customer_id, o.channel, oi.product_id, p.name AS product,
        p.category, oi.qty, oi.unit_price, p.cost FROM orders o JOIN order_items oi ON oi.order_id=o.id
        JOIN products p ON p.id=oi.product_id WHERE o.status='completed'""")

def win(rows, key, t, a, b):  # rows with date in [t-a, t-b]
    lo, hi = t - timedelta(days=a), t - timedelta(days=b)
    return [r for r in rows if lo <= _d(r[key]) <= hi]
rev = lambda rs: sum(r["qty"] * r["unit_price"] for r in rs)
cogs = lambda rs: sum(r["qty"] * r["cost"] for r in rs)
def buckets(t, n=6): return [(t - timedelta(days=30 * (i + 1) - 1 if False else 30 * (i + 1) - 1), t - timedelta(days=30 * i)) for i in reversed(range(n))]
def blabel(lo): return lo.strftime("%d %b")

def out(agent, title, summary, kpis, insights, recs, evidence, charts, actions=None):
    return dict(agent=agent, title=title, summary=summary, kpis=kpis, insights=insights, recommendations=recs,
                evidence=evidence, charts=charts, actions=actions or [])
def kpi(label, value, delta=None, good_when_up=True): return dict(label=label, value=value, delta=delta, good_when_up=good_when_up)
def ins(sev, text): return dict(severity=sev, text=text)
def rec(pri, text): return dict(priority=pri, text=text)

# ---------------------------------------------------------------- SALES
def sales_agent():
    t = as_of(); L = lines(); cur, prev = win(L, "order_date", t, 29, 0), win(L, "order_date", t, 59, 30)
    r1, r0 = rev(cur), rev(prev); o1, o0 = len({x["order_id"] for x in cur}), len({x["order_id"] for x in prev})
    g = pct(r1, r0); aov = r1 / o1 if o1 else 0
    per = defaultdict(lambda: [0.0, 0.0, 0]); 
    for x in cur: per[x["product"]][0] += x["qty"] * x["unit_price"]; per[x["product"]][2] += x["qty"]
    for x in prev: per[x["product"]][1] += x["qty"] * x["unit_price"]
    prods = sorted([dict(name=k, revenue=round(v[0]), prev=round(v[1]), growth=pct(v[0], v[1]), units=v[2]) for k, v in per.items()], key=lambda z: -z["revenue"])
    ch, cat, day = defaultdict(float), defaultdict(float), defaultdict(float)
    for x in cur: ch[x["channel"]] += x["qty"] * x["unit_price"]; cat[x["category"]] += x["qty"] * x["unit_price"]; day[x["order_date"]] += x["qty"] * x["unit_price"]
    trend = [dict(label=blabel(lo), revenue=round(rev(win(L, "order_date", hi, (hi - lo).days, 0)))) for lo, hi in buckets(t)]
    daily = [dict(date=(t - timedelta(days=i)).isoformat()[5:], revenue=round(day.get((t - timedelta(days=i)).isoformat(), 0))) for i in reversed(range(30))]
    insights, evidence, recs = [], [], []
    insights.append(ins("positive" if g >= 0 else "high", f"Revenue {'grew' if g >= 0 else 'fell'} {abs(g)}% vs the previous 30 days ({money(r0)} to {money(r1)})."))
    top = prods[0] if prods else None
    if top:
        share = round(top["revenue"] / r1 * 100, 1) if r1 else 0
        insights.append(ins("medium" if share > 25 else "low", f"{top['name']} is the top seller with {share}% of revenue ({money(top['revenue'])})."))
    dec = [p for p in prods if p["prev"] > 0.05 * r0 and p["growth"] <= -20]; star = [p for p in prods if p["prev"] > 0 and p["growth"] >= 25]
    for p in dec:
        insights.append(ins("high", f"{p['name']} is declining: {p['growth']}% ({money(p['prev'])} to {money(p['revenue'])})."))
        evidence.append(f"{p['name']}: {p['units']} units in last 30 days, revenue {p['growth']}% vs prior 30 days.")
        recs.append(rec("High", f"Run a clearance or bundle offer for {p['name']} and review pricing/positioning before reordering stock."))
    for p in star[:2]:
        insights.append(ins("positive", f"{p['name']} is accelerating (+{p['growth']}%)."))
        recs.append(rec("Medium", f"Protect supply and feature {p['name']} in campaigns - demand is rising."))
    if ch:
        c = max(ch, key=ch.get); insights.append(ins("low", f"{c} is the strongest channel with {round(ch[c]/r1*100)}% of revenue."))
    evidence += [f"Orders last 30 days: {o1} (previous: {o0}); average order value {money(aov)}."]
    if not recs: recs.append(rec("Medium", "Sales are stable - focus on raising average order value with bundles."))
    kpis = [kpi("Revenue (30d)", money(r1), g), kpi("Orders (30d)", f"{o1}", pct(o1, o0)), kpi("Avg order value", money(aov), pct(aov, r0 / o0 if o0 else 0)), kpi("Units sold (30d)", f"{sum(x['qty'] for x in cur)}")]
    summary = f"Revenue is {money(r1)} in the last 30 days ({'+' if g>=0 else ''}{g}%). " + (f"{len(dec)} product(s) declining." if dec else "No major product declines.")
    return out("sales", "Sales Intelligence", summary, kpis, insights, recs, evidence,
               dict(revenue_trend=trend, daily=daily, top_products=prods[:8], all_products=prods, channels=[dict(name=k, revenue=round(v)) for k, v in sorted(ch.items(), key=lambda z: -z[1])],
                    categories=[dict(name=k, revenue=round(v)) for k, v in sorted(cat.items(), key=lambda z: -z[1])]))

# ---------------------------------------------------------------- FINANCE
def finance_agent():
    t = as_of(); L = lines(); T = db.query("SELECT txn_date,type,category,amount FROM transactions")
    def pnl(a, b):
        ls = win(L, "order_date", t, a, b); R, C = rev(ls), cogs(ls)
        ex = defaultdict(float)
        for x in win(T, "txn_date", t, a, b):
            if x["type"] == "expense" and x["category"] != "Inventory Purchase": ex[x["category"]] += x["amount"]
        O = sum(ex.values()); return dict(rev=R, cogs=C, gp=R - C, opex=O, net=R - C - O, ex=ex)
    c, p = pnl(29, 0), pnl(59, 30)
    gm = round(c["gp"] / c["rev"] * 100, 1) if c["rev"] else 0; gm0 = round(p["gp"] / p["rev"] * 100, 1) if p["rev"] else 0
    nm = round(c["net"] / c["rev"] * 100, 1) if c["rev"] else 0; nm0 = round(p["net"] / p["rev"] * 100, 1) if p["rev"] else 0
    purchases = sum(x["amount"] for x in win(T, "txn_date", t, 29, 0) if x["category"] == "Inventory Purchase")
    trend = []
    for lo, hi in buckets(t):
        n = (hi - lo).days; q = pnl((t - lo).days, (t - hi).days); trend.append(dict(label=blabel(lo), revenue=round(q["rev"]), cogs=round(q["cogs"]), opex=round(q["opex"]), profit=round(q["net"])))
    catm = defaultdict(lambda: [0.0, 0.0])
    for x in win(L, "order_date", t, 29, 0): catm[x["category"]][0] += x["qty"] * x["unit_price"]; catm[x["category"]][1] += x["qty"] * x["cost"]
    cm = [dict(name=k, margin=round((a - b) / a * 100, 1), revenue=round(a)) for k, (a, b) in catm.items() if a]
    exp = sorted([dict(name=k, value=round(v)) for k, v in c["ex"].items()], key=lambda z: -z["value"])
    insights, recs, ev = [], [], []
    dn = pct(c["net"], p["net"]) if p["net"] else 0
    insights.append(ins("positive" if c["net"] > 0 and dn >= 0 else "high", f"Net profit is {money(c['net'])} ({nm}% margin) vs {money(p['net'])} ({nm0}%) in the prior 30 days."))
    insights.append(ins("medium" if gm < gm0 - 1 else "low", f"Gross margin {gm}% (prior {gm0}%)."))
    if exp:
        e = exp[0]; insights.append(ins("low", f"Largest expense is {e['name']}: {money(e['value'])} ({round(e['value']/c['opex']*100)}% of operating costs)."))
    mk = c["ex"].get("Marketing", 0); mk0 = p["ex"].get("Marketing", 0)
    if c["rev"] and mk / c["rev"] > 0.08: insights.append(ins("medium", f"Marketing consumes {round(mk/c['rev']*100,1)}% of revenue."))
    lowm = sorted(cm, key=lambda z: z["margin"])[:1]
    if lowm: insights.append(ins("low", f"Lowest-margin category: {lowm[0]['name']} at {lowm[0]['margin']}%."))
    if nm < 10: recs.append(rec("High", "Net margin is thin - cut or pause low-ROAS marketing spend and renegotiate supplier prices on top sellers."))
    if gm < gm0 - 1: recs.append(rec("High", "Gross margin is shrinking - check discounting and supplier cost changes."))
    recs.append(rec("Medium", f"Keep a cash buffer: inventory purchases were {money(purchases)} in the last 30 days; align restocks to sales velocity."))
    if lowm and lowm[0]["margin"] < 35: recs.append(rec("Medium", f"Raise prices or bundle items in {lowm[0]['name']} to lift margin above 35%."))
    ev = [f"Revenue {money(c['rev'])}, COGS {money(c['cogs'])}, gross profit {money(c['gp'])}, operating expenses {money(c['opex'])}.",
          f"Marketing spend {money(mk)} (prior {money(mk0)}); logistics {money(c['ex'].get('Logistics',0))}."]
    kpis = [kpi("Revenue (30d)", money(c["rev"]), pct(c["rev"], p["rev"])), kpi("Gross profit", money(c["gp"]), pct(c["gp"], p["gp"])), kpi("Operating expenses", money(c["opex"]), pct(c["opex"], p["opex"]), False), kpi("Net profit", money(c["net"]), dn), kpi("Net margin", f"{nm}%", round(nm - nm0, 1))]
    return out("finance", "Financial Intelligence", f"Net profit {money(c['net'])} at {nm}% margin; gross margin {gm}%.", kpis, insights, recs, ev, dict(pnl_trend=trend, expenses=exp, category_margin=cm))

# ---------------------------------------------------------------- INVENTORY
def inventory_agent():
    t = as_of(); L = win(lines(), "order_date", t, 29, 0); units = defaultdict(int)
    for x in L: units[x["product_id"]] += x["qty"]
    rows = db.query("SELECT p.id,p.name,p.price,p.cost,i.stock,i.reorder_level,i.lead_days FROM products p JOIN inventory i ON i.product_id=p.id")
    items, actions = [], []
    for r in rows:
        v = units[r["id"]] / 30; cover = r["stock"] / v if v > 0 else 999
        status = "critical" if cover < r["lead_days"] + 3 or r["stock"] <= r["reorder_level"] * 0.5 else "low" if r["stock"] <= r["reorder_level"] or cover < 21 else "overstock" if cover > 150 else "healthy"
        qty = max(0, math.ceil(v * (r["lead_days"] + 30)) - r["stock"]) if status in ("critical", "low") else 0
        items.append(dict(product_id=r["id"], name=r["name"], stock=r["stock"], reorder_level=r["reorder_level"], daily_velocity=round(v, 2), days_cover=round(min(cover, 999), 1),
                          lead_days=r["lead_days"], status=status, suggested_qty=qty, restock_cost=round(qty * r["cost"]), stock_value=round(r["stock"] * r["cost"]), daily_revenue_at_risk=round(v * r["price"])))
        if qty > 0:
            actions.append(dict(type="restock", product_id=r["id"], product=r["name"], qty=qty, unit_cost=r["cost"], total_cost=round(qty * r["cost"]),
                                title=f"Restock {qty} x {r['name']} ({money(qty*r['cost'])})", reason=f"{round(min(cover,999),1)} days of cover left, supplier lead time {r['lead_days']} days."))
    crit = [i for i in items if i["status"] == "critical"]; low = [i for i in items if i["status"] == "low"]; over = [i for i in items if i["status"] == "overstock"]
    excess = sum(max(0, i["stock"] - i["daily_velocity"] * 60) * (next(r["cost"] for r in rows if r["id"] == i["product_id"])) for i in over)
    insights, recs, ev = [], [], []
    for i in sorted(crit, key=lambda z: z["days_cover"]):
        insights.append(ins("high", f"{i['name']} will stock out in ~{i['days_cover']} days (lead time {i['lead_days']} days); {money(i['daily_revenue_at_risk'])}/day revenue at risk."))
        ev.append(f"{i['name']}: stock {i['stock']}, selling {i['daily_velocity']}/day, reorder level {i['reorder_level']}.")
    for i in low: insights.append(ins("medium", f"{i['name']} is running low ({i['days_cover']} days cover)."))
    if over: insights.append(ins("medium", f"{len(over)} item(s) overstocked, about {money(excess)} of excess capital tied up: " + ", ".join(i["name"] for i in over) + "."))
    tot = sum(a["total_cost"] for a in actions)
    if actions: recs.append(rec("High", f"Place restock orders for {len(actions)} product(s) totalling {money(tot)} - approval required."))
    if over: recs.append(rec("Medium", "Discount or bundle overstocked items and pause reordering until cover drops below 90 days."))
    if not recs: recs.append(rec("Low", "Inventory is healthy; keep monitoring weekly."))
    kpis = [kpi("Stock value (cost)", money(sum(i["stock_value"] for i in items))), kpi("Critical items", str(len(crit)), None, False), kpi("Low items", str(len(low)), None, False), kpi("Overstocked", str(len(over)), None, False), kpi("Suggested restock", money(tot))]
    return out("inventory", "Inventory Intelligence", f"{len(crit)} critical, {len(low)} low, {len(over)} overstocked products.", kpis, insights, recs, ev, dict(stock_levels=items), actions)

# ---------------------------------------------------------------- CUSTOMERS
def customer_agent():
    t = as_of(); L = lines(); cs = {c["id"]: c for c in db.query("SELECT id,name,city FROM customers")}
    agg = defaultdict(lambda: dict(orders=set(), rev=0.0, first=None, last=None))
    for x in L:
        a = agg[x["customer_id"]]; a["orders"].add(x["order_id"]); a["rev"] += x["qty"] * x["unit_price"]; d = _d(x["order_date"])
        a["first"] = d if not a["first"] or d < a["first"] else a["first"]; a["last"] = d if not a["last"] or d > a["last"] else a["last"]
    people = []
    for cid, a in agg.items():
        rc = (t - a["last"]).days; n = len(a["orders"])
        seg = "Lost" if rc > 90 else "At Risk" if rc > 45 else "New" if (t - a["first"]).days < 30 else "Champion" if n >= 4 else "Loyal" if n >= 2 else "Occasional"
        people.append(dict(id=cid, name=cs[cid]["name"], city=cs[cid]["city"], orders=n, revenue=round(a["rev"]), last_order=a["last"].isoformat(), recency_days=rc, segment=seg))
    segs = defaultdict(lambda: [0, 0])
    for p in people: segs[p["segment"]][0] += 1; segs[p["segment"]][1] += p["revenue"]
    order = ["Champion", "Loyal", "New", "Occasional", "At Risk", "Lost"]
    seglist = [dict(name=s, count=segs[s][0], revenue=segs[s][1]) for s in order if s in segs]
    city = defaultdict(float)
    for p in people: city[p["city"]] += p["revenue"]
    total = sum(p["revenue"] for p in people) or 1; n = len(people) or 1
    top = sorted(people, key=lambda z: -z["revenue"]); k = max(1, n // 10); topshare = round(sum(p["revenue"] for p in top[:k]) / total * 100)
    active = sum(1 for p in people if p["recency_days"] <= 30); repeat = round(sum(1 for p in people if p["orders"] >= 2) / n * 100)
    ar = [p for p in people if p["segment"] == "At Risk"]; lost = [p for p in people if p["segment"] == "Lost"]
    arv = sum(p["revenue"] for p in ar); lv = sum(p["revenue"] for p in lost)
    insights = [ins("low", f"Top 10% of customers ({k}) generate {topshare}% of revenue."), ins("low", f"Repeat-purchase rate is {repeat}%; average customer lifetime value {money(total/n)}.")]
    recs, ev = [], []
    if ar: insights.append(ins("high", f"{len(ar)} previously valuable customers are At Risk (no purchase in 45-90 days), worth {money(arv)} historic revenue.")); recs.append(rec("High", f"Launch a personalised win-back offer (email/WhatsApp) to the {len(ar)} At-Risk customers before they churn."))
    if lost: insights.append(ins("medium", f"{len(lost)} customers are Lost (90+ days inactive), historic value {money(lv)}.")); recs.append(rec("Medium", "Send a re-activation voucher to Lost customers; exclude them from paid retargeting if no response."))
    ch = [p for p in people if p["segment"] == "Champion"]
    if ch: recs.append(rec("Medium", f"Create a VIP/loyalty tier for {len(ch)} Champions (early access, free shipping)."))
    ev = [f"{p['name']} ({p['city']}): {p['orders']} orders, {money(p['revenue'])}, last purchase {p['recency_days']} days ago." for p in sorted(ar, key=lambda z: -z["revenue"])[:3]]
    kpis = [kpi("Customers (bought)", str(len(people))), kpi("Active (30d)", str(active)), kpi("Repeat rate", f"{repeat}%"), kpi("Avg lifetime value", money(total / n)), kpi("At-risk revenue", money(arv), None, False)]
    return out("customer", "Customer Intelligence", f"{len(people)} customers; {len(ar)} at risk, {len(lost)} lost, {len(ch)} champions.", kpis, insights, recs, ev,
               dict(segments=seglist, cities=[dict(name=a, revenue=round(b)) for a, b in sorted(city.items(), key=lambda z: -z[1])], top_customers=top[:10], at_risk=sorted(ar, key=lambda z: -z["revenue"])[:10]))

# ---------------------------------------------------------------- MARKETING
def marketing_agent():
    rows = db.query("SELECT id,name,channel,budget,spend,revenue,status FROM campaigns"); items, actions = [], []
    for r in rows:
        roas = r["revenue"] / r["spend"] if r["spend"] else 0
        verdict = "scale" if roas >= 4 else "keep" if roas >= 2.5 else "optimise" if roas >= 1.5 else "stop"
        items.append(dict(id=r["id"], name=r["name"], channel=r["channel"], budget=r["budget"], spend=r["spend"], revenue=r["revenue"], roas=round(roas, 2), roi_pct=round((r["revenue"] - r["spend"]) / r["spend"] * 100) if r["spend"] else 0, status=r["status"], verdict=verdict))
        if r["status"] == "active" and roas < 1.5:
            actions.append(dict(type="campaign_status", campaign_id=r["id"], new_status="paused", title=f"Pause campaign '{r['name']}' (ROAS {roas:.2f}x)", reason=f"Earns {roas:.2f} per 1 spent; frees about {money(r['budget']-r['spend'])} of remaining budget."))
    sp = sum(i["spend"] for i in items); rv = sum(i["revenue"] for i in items); best = max(items, key=lambda z: z["roas"]); worst = min(items, key=lambda z: z["roas"])
    insights = [ins("low", f"Blended ROAS is {rv/sp:.2f}x on {money(sp)} total spend."), ins("positive", f"Best performer: {best['name']} ({best['roas']}x ROAS)."), ins("high" if worst["roas"] < 1.5 else "medium", f"Weakest: {worst['name']} ({worst['roas']}x ROAS).")]
    recs, ev = [], []
    for a in actions: recs.append(rec("High", f"{a['title']} - {a['reason']}"))
    for i in items:
        if i["verdict"] == "scale" and i["status"] != "completed": recs.append(rec("High", f"Scale '{i['name']}' ({i['roas']}x ROAS): increase budget 25-30% in steps while ROAS stays above 4x."))
    waste = sum(i["spend"] - i["revenue"] for i in items if i["roas"] < 1.5 and i["status"] == "active")
    ev = [f"{i['name']}: spend {money(i['spend'])}, revenue {money(i['revenue'])}, ROAS {i['roas']}x." for i in sorted(items, key=lambda z: z["roas"])[:3]]
    kpis = [kpi("Total spend", money(sp)), kpi("Attributed revenue", money(rv)), kpi("Blended ROAS", f"{rv/sp:.2f}x"), kpi("Campaigns to stop", str(len(actions)), None, False)]
    chn = defaultdict(lambda: [0.0, 0.0])
    for i in items: chn[i["channel"]][0] += i["spend"]; chn[i["channel"]][1] += i["revenue"]
    return out("marketing", "Marketing Strategy", f"Blended ROAS {rv/sp:.2f}x; {len(actions)} campaign(s) below break-even threshold.", kpis, insights, recs, ev,
               dict(campaigns=items, channels=[dict(name=k, spend=v[0], revenue=v[1], roas=round(v[1] / v[0], 2)) for k, v in chn.items()]), actions)

AGENTS = {"sales": sales_agent, "finance": finance_agent, "inventory": inventory_agent, "customer": customer_agent, "marketing": marketing_agent}
