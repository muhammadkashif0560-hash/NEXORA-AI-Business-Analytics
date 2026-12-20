import os, sys, tempfile, unittest
os.environ["SQLITE_PATH"] = os.path.join(tempfile.mkdtemp(), "t.db"); os.environ.pop("GEMINI_API_KEY", None); os.environ.pop("DATABASE_URL", None)
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from app import db, seed, agents as A, orchestrator, approvals, importer

class Core(unittest.TestCase):
    @classmethod
    def setUpClass(cls): seed.seed(force=True)

    def test_data_integrity(self):
        self.assertGreaterEqual(db.query("SELECT COUNT(*) n FROM products")[0]["n"], 12)
        self.assertGreater(db.query("SELECT COUNT(*) n FROM orders")[0]["n"], 800)
        self.assertEqual(db.query("SELECT COUNT(*) n FROM order_items oi LEFT JOIN orders o ON o.id=oi.order_id WHERE o.id IS NULL")[0]["n"], 0)

    def test_revenue_matches_sql(self):
        t = A.as_of(); r = A.sales_agent()
        sql = db.query("""SELECT SUM(oi.qty*oi.unit_price) s FROM orders o JOIN order_items oi ON oi.order_id=o.id
            WHERE o.status='completed' AND o.order_date>=? AND o.order_date<=?""", ((t - A.timedelta(days=29)).isoformat(), t.isoformat()))[0]["s"]
        self.assertIn(A.money(sql), r["kpis"][0]["value"] + " " + r["kpis"][0]["value"])

    def test_finance_identity(self):
        r = A.finance_agent(); k = {x["label"]: x["value"] for x in r["kpis"]}
        self.assertTrue(k["Net profit"].startswith(A.CUR))

    def test_inventory_flags_best_sellers(self):
        names = {a["product"] for a in A.inventory_agent()["actions"]}
        self.assertIn("Wireless Earbuds Pro", names); self.assertIn("Gaming Mouse", names)

    def test_marketing_pause_actions(self):
        self.assertEqual({a["new_status"] for a in A.marketing_agent()["actions"]}, {"paused"})

    def test_agent_contract(self):
        for f in A.AGENTS.values():
            r = f()
            for k in ("agent", "title", "summary", "kpis", "insights", "recommendations", "evidence", "charts", "actions"): self.assertIn(k, r)

    def test_routing(self):
        self.assertEqual(orchestrator.plan_rule_based("which products are low on stock?")["agents"], ["inventory"])
        self.assertIn("finance", orchestrator.plan_rule_based("why is profit falling")["agents"])
        self.assertEqual(len(orchestrator.plan_rule_based("how do we grow the business")["agents"]), 5)
        self.assertIn("inventory", orchestrator.plan_rule_based("स्टॉक की स्थिति बताओ")["agents"])

    def test_workflow_and_approval_flow(self):
        out = orchestrator.run("How can we grow our business and fix problems?")
        self.assertEqual(len(out["agents"]), 5); self.assertTrue(out["report"]["recommendations"]); self.assertTrue(out["approvals"])
        ap = next(a for a in out["approvals"] if a["action_type"] == "restock"); pid = next(x for x in approvals.list_approvals("pending") if x["id"] == ap["id"])["payload"]["product_id"]
        before = db.query("SELECT stock FROM inventory WHERE product_id=?", (pid,))[0]["stock"]
        res = approvals.decide(ap["id"], True); after = db.query("SELECT stock FROM inventory WHERE product_id=?", (pid,))[0]["stock"]
        self.assertGreater(after, before); self.assertEqual(res["status"], "approved")
        with self.assertRaises(ValueError): approvals.decide(ap["id"], True)       # no double execution
        again = orchestrator.run("check stock levels"); self.assertFalse([a for a in again["approvals"] if a["id"] == ap["id"]])

    def test_reject_changes_nothing(self):
        orchestrator.run("review campaign ROI")
        mk = [a for a in approvals.list_approvals("pending") if a["action_type"] == "campaign_status"][0]
        approvals.decide(mk["id"], False)
        self.assertEqual(db.query("SELECT status FROM campaigns WHERE id=?", (mk["payload"]["campaign_id"],))[0]["status"], "active")

    def test_csv_import_validation(self):
        bad = importer.import_csv("products", "name,category,price,cost\nX,Y,abc,5\n,Z,10,5\n"); self.assertEqual(bad["inserted"], 0); self.assertEqual(bad["total_errors"], 2)
        good = importer.import_csv("products", "name,category,price,cost,stock\nTest Item,Misc,100,60,10\n"); self.assertEqual(good["inserted"], 1)
        with self.assertRaises(ValueError): importer.import_csv("products", "name,price\nA,1\n")

if __name__ == "__main__": unittest.main(verbosity=2)
