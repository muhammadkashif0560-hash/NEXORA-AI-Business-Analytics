"""Tiny DB layer: SQLite for local demo, PostgreSQL (Supabase) when DATABASE_URL is set.
Write SQL with `?` placeholders; they are converted for PostgreSQL automatically."""
import os, sqlite3

def _url(): return os.getenv("DATABASE_URL", "").strip()
def is_pg(): return _url().startswith("postgres")
def _sqlite_path():
    return os.getenv("SQLITE_PATH") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "nexora.db")

class Tx:
    """One connection = one transaction. Use `with Tx() as tx:`."""
    def __init__(self):
        if is_pg():
            import psycopg
            from psycopg.rows import dict_row
            self.conn = psycopg.connect(_url(), row_factory=dict_row, prepare_threshold=None)
        else:
            self.conn = sqlite3.connect(_sqlite_path(), check_same_thread=False)
            self.conn.row_factory = sqlite3.Row
    def __enter__(self): return self
    def __exit__(self, et, ev, tb):
        (self.conn.rollback if et else self.conn.commit)()
        self.conn.close()
    @staticmethod
    def _q(sql): return sql.replace("?", "%s") if is_pg() else sql
    def query(self, sql, params=()):
        cur = self.conn.cursor(); cur.execute(self._q(sql), tuple(params))
        return [dict(r) for r in cur.fetchall()]
    def execute(self, sql, params=()):
        cur = self.conn.cursor(); cur.execute(self._q(sql), tuple(params)); return cur.rowcount
    def insert(self, table, data):
        cols = ",".join(data); ph = ",".join("?" * len(data)); sql = f"INSERT INTO {table} ({cols}) VALUES ({ph})"
        cur = self.conn.cursor()
        if is_pg():
            cur.execute(self._q(sql) + " RETURNING id", tuple(data.values())); return cur.fetchone()["id"]
        cur.execute(sql, tuple(data.values())); return cur.lastrowid
    def insert_many(self, table, rows):
        if not rows: return
        cols = list(rows[0]); ph = ",".join("?" * len(cols))
        sql = self._q(f"INSERT INTO {table} ({','.join(cols)}) VALUES ({ph})")
        self.conn.cursor().executemany(sql, [tuple(r[c] for c in cols) for r in rows])

def query(sql, params=()):
    with Tx() as tx: return tx.query(sql, params)

def schema_statements():
    pk = "SERIAL PRIMARY KEY" if is_pg() else "INTEGER PRIMARY KEY AUTOINCREMENT"
    f = "DOUBLE PRECISION" if is_pg() else "REAL"
    return [
     f"CREATE TABLE IF NOT EXISTS products (id {pk}, sku TEXT, name TEXT NOT NULL, category TEXT NOT NULL, price {f} NOT NULL, cost {f} NOT NULL)",
     f"CREATE TABLE IF NOT EXISTS customers (id {pk}, name TEXT NOT NULL, email TEXT, city TEXT, joined_date TEXT)",
     f"CREATE TABLE IF NOT EXISTS orders (id {pk}, customer_id INTEGER NOT NULL REFERENCES customers(id), order_date TEXT NOT NULL, status TEXT NOT NULL, channel TEXT)",
     f"CREATE TABLE IF NOT EXISTS order_items (id {pk}, order_id INTEGER NOT NULL REFERENCES orders(id), product_id INTEGER NOT NULL REFERENCES products(id), qty INTEGER NOT NULL, unit_price {f} NOT NULL)",
     "CREATE TABLE IF NOT EXISTS inventory (product_id INTEGER PRIMARY KEY REFERENCES products(id), stock INTEGER NOT NULL, reorder_level INTEGER NOT NULL, lead_days INTEGER NOT NULL)",
     f"CREATE TABLE IF NOT EXISTS transactions (id {pk}, txn_date TEXT NOT NULL, type TEXT NOT NULL, category TEXT NOT NULL, amount {f} NOT NULL, description TEXT)",
     f"CREATE TABLE IF NOT EXISTS campaigns (id {pk}, name TEXT NOT NULL, channel TEXT NOT NULL, budget {f} NOT NULL, spend {f} NOT NULL, revenue {f} NOT NULL, status TEXT NOT NULL, start_date TEXT, end_date TEXT)",
     f"CREATE TABLE IF NOT EXISTS workflows (id {pk}, query TEXT NOT NULL, created_at TEXT NOT NULL, agents TEXT, trace TEXT, report TEXT)",
     f"CREATE TABLE IF NOT EXISTS approvals (id {pk}, workflow_id INTEGER, action_type TEXT NOT NULL, title TEXT NOT NULL, payload TEXT NOT NULL, status TEXT NOT NULL, created_at TEXT NOT NULL, decided_at TEXT, decided_by TEXT, result_note TEXT)",
     "CREATE INDEX IF NOT EXISTS idx_orders_date ON orders(order_date)",
     "CREATE INDEX IF NOT EXISTS idx_txn_date ON transactions(txn_date)",
    ]

def init_schema():
    with Tx() as tx:
        for s in schema_statements(): tx.execute(s)
