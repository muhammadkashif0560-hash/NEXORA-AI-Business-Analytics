"""CSV import with validation. All-or-nothing: if any row is invalid nothing is written and every error is reported."""
import csv, io
from datetime import date
from . import db

SPECS = {
 "products": dict(required=["name", "category", "price", "cost"], num=["price", "cost"], opt=["sku", "stock", "reorder_level", "lead_days"]),
 "customers": dict(required=["name"], num=[], opt=["email", "city", "joined_date"]),
 "transactions": dict(required=["txn_date", "type", "category", "amount"], num=["amount"], opt=["description"]),
}
MAX_ROWS = 5000

def import_csv(table, text):
    if table not in SPECS: raise ValueError(f"table must be one of {list(SPECS)}")
    spec = SPECS[table]; rd = csv.DictReader(io.StringIO(text))
    if not rd.fieldnames: raise ValueError("empty file")
    head = [h.strip().lower() for h in rd.fieldnames]; missing = [c for c in spec["required"] if c not in head]
    if missing: raise ValueError(f"missing required column(s): {', '.join(missing)}")
    rows, errors = [], []
    for n, raw in enumerate(rd, start=2):
        if n - 1 > MAX_ROWS: raise ValueError(f"too many rows (max {MAX_ROWS})")
        r = {k.strip().lower(): (v or "").strip() for k, v in raw.items() if k}
        for c in spec["required"]:
            if not r.get(c): errors.append(f"row {n}: '{c}' is required")
        for c in spec["num"] + [x for x in ("stock", "reorder_level", "lead_days") if table == "products"]:
            if r.get(c):
                try:
                    r[c] = float(r[c]); assert r[c] >= 0
                except Exception: errors.append(f"row {n}: '{c}' must be a non-negative number")
        if table == "transactions":
            if r.get("type") not in ("income", "expense"): errors.append(f"row {n}: type must be income or expense")
            try: date.fromisoformat(r.get("txn_date", ""))
            except ValueError: errors.append(f"row {n}: txn_date must be YYYY-MM-DD")
        rows.append(r)
    if errors: return dict(inserted=0, errors=errors[:50], total_errors=len(errors))
    with db.Tx() as tx:
        for r in rows:
            if table == "products":
                pid = tx.insert("products", dict(sku=r.get("sku") or None, name=r["name"], category=r["category"], price=r["price"], cost=r["cost"]))
                tx.insert("inventory", dict(product_id=pid, stock=int(r.get("stock") or 0), reorder_level=int(r.get("reorder_level") or 20), lead_days=int(r.get("lead_days") or 7)))
            elif table == "customers":
                tx.insert("customers", dict(name=r["name"], email=r.get("email") or None, city=r.get("city") or None, joined_date=r.get("joined_date") or date.today().isoformat()))
            else:
                tx.insert("transactions", dict(txn_date=r["txn_date"], type=r["type"], category=r["category"], amount=r["amount"], description=r.get("description") or None))
    return dict(inserted=len(rows), errors=[], total_errors=0)
