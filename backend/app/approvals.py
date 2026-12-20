"""Approval-controlled operations. Agents only PROPOSE; a human approves; then the change is applied atomically and audited."""
import json
from datetime import datetime
from . import db

def _now(): return datetime.now().isoformat(timespec="seconds")
def _row(r):
    r = dict(r); r["payload"] = json.loads(r["payload"]); return r

def create_from_actions(tx, workflow_id, actions):
    made = []
    for a in actions:
        key = a.get("product_id") if a["type"] == "restock" else a.get("campaign_id")
        dup = [x for x in tx.query("SELECT payload FROM approvals WHERE status='pending' AND action_type=?", (a["type"],))
               if (json.loads(x["payload"]).get("product_id") if a["type"] == "restock" else json.loads(x["payload"]).get("campaign_id")) == key]
        if dup: continue
        i = tx.insert("approvals", dict(workflow_id=workflow_id, action_type=a["type"], title=a["title"], payload=json.dumps(a), status="pending", created_at=_now()))
        made.append(dict(id=i, action_type=a["type"], title=a["title"], status="pending", reason=a.get("reason", "")))
    return made

def list_approvals(status=None):
    with db.Tx() as tx:
        rows = tx.query("SELECT * FROM approvals " + ("WHERE status=? " if status else "") + "ORDER BY id DESC LIMIT 100", (status,) if status else ())
    return [_row(r) for r in rows]

def decide(approval_id, approve, by="demo_manager"):
    with db.Tx() as tx:
        rows = tx.query("SELECT * FROM approvals WHERE id=?", (approval_id,))
        if not rows: raise KeyError("approval not found")
        ap = _row(rows[0])
        if ap["status"] != "pending": raise ValueError(f"already {ap['status']}")
        note = "Rejected by manager. No data changed."
        if approve:
            p = ap["payload"]
            if ap["action_type"] == "restock":
                n = tx.execute("UPDATE inventory SET stock = stock + ? WHERE product_id=?", (p["qty"], p["product_id"]))
                if not n: raise ValueError("product not found in inventory")
                tx.insert("transactions", dict(txn_date=datetime.now().date().isoformat(), type="expense", category="Inventory Purchase", amount=p["total_cost"], description=f"Approved restock #{approval_id}: {p['qty']} x {p['product']}"))
                note = f"Stock of {p['product']} increased by {p['qty']}; expense of {p['total_cost']:,.0f} recorded."
            elif ap["action_type"] == "campaign_status":
                tx.execute("UPDATE campaigns SET status=? WHERE id=?", (p["new_status"], p["campaign_id"]))
                note = f"Campaign #{p['campaign_id']} set to '{p['new_status']}'."
            else: raise ValueError("unknown action type")
        tx.execute("UPDATE approvals SET status=?, decided_at=?, decided_by=?, result_note=? WHERE id=?", ("approved" if approve else "rejected", _now(), by, note, approval_id))
    return dict(id=approval_id, status="approved" if approve else "rejected", result_note=note)
