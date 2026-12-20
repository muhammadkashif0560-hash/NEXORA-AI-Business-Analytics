"""Deterministic demo business: 'Nexora Mart' (electronics & lifestyle retailer), 180 days of data.
Planted, discoverable stories: stock-outs on best sellers, a declining product, weak vs strong campaigns,
churning customers, and a healthy-but-improvable profit margin."""
import random, math
from datetime import date, timedelta
from . import db

PRODUCTS = [  # name, category, price, cost, stock, reorder, lead, popularity, trend(-1 decline .. +1 growth)
 ("Wireless Earbuds Pro","Electronics",8500,5200,18,40,7,5.0,+0.8),
 ("Smart Watch Fit","Electronics",14500,9800,150,30,10,2.8,-1.0),
 ("Power Bank 20000mAh","Electronics",4200,2600,140,50,6,4.0,0.0),
 ("Bluetooth Speaker","Electronics",6800,4300,55,30,8,3.0,+0.1),
 ("Phone Case Premium","Accessories",1200,450,380,150,4,6.0,0.0),
 ("USB-C Fast Charger","Accessories",2200,1100,25,60,5,5.0,+0.3),
 ("Laptop Backpack","Lifestyle",5400,3000,90,25,9,2.5,0.0),
 ("Yoga Mat Pro","Fitness",3600,1900,260,40,8,0.8,0.0),
 ("Steel Water Bottle","Lifestyle",1800,800,110,60,5,3.0,0.0),
 ("LED Desk Lamp","Home",3900,2200,70,30,7,1.5,0.0),
 ("Gaming Mouse","Electronics",5200,3200,12,30,8,3.5,+0.5),
 ("Fitness Band Lite","Fitness",4800,3300,80,25,9,1.2,-0.7),
]
CITIES = ["Karachi","Lahore","Islamabad","Faisalabad","Multan","Peshawar"]
CHANNELS = [("Website",.45),("Instagram",.25),("Marketplace",.20),("Walk-in",.10)]
FIRST = ["Ali","Sara","Hamza","Ayesha","Bilal","Zainab","Usman","Hira","Omar","Fatima","Danish","Maryam","Saad","Noor","Imran","Iqra","Talha","Sana","Faisal","Mehwish"]
LAST = ["Khan","Ahmed","Malik","Sheikh","Raza","Butt","Siddiqui","Hussain","Qureshi","Javed"]
DAYS = 180
D = lambda d: d.isoformat()

def seed(today=None, force=False):
    db.init_schema()
    with db.Tx() as tx:
        if tx.query("SELECT COUNT(*) AS n FROM products")[0]["n"] and not force: return False
        for t in ["approvals","workflows","order_items","orders","transactions","campaigns","inventory","customers","products"]:
            tx.execute(f"DELETE FROM {t}")
        rnd = random.Random(42); today = today or date.today(); start = today - timedelta(days=DAYS - 1)
        pids = []
        for i, p in enumerate(PRODUCTS, 1):
            pid = tx.insert("products", dict(sku=f"NX-{1000+i}", name=p[0], category=p[1], price=p[2], cost=p[3])); pids.append(pid)
            tx.insert("inventory", dict(product_id=pid, stock=p[4], reorder_level=p[5], lead_days=p[6]))
        # customers: join dates + activity window (some churn ~60-120 days ago)
        cust = []
        for i in range(140):
            name = f"{rnd.choice(FIRST)} {rnd.choice(LAST)}"; join = start + timedelta(days=int(rnd.random() ** 1.3 * (DAYS - 5)))
            active_until = today
            if rnd.random() < 0.28: active_until = today - timedelta(days=rnd.randint(50, 130))
            cid = tx.insert("customers", dict(name=name, email=f"{name.lower().replace(' ','.')}{i}@mail.com", city=rnd.choice(CITIES), joined_date=D(join)))
            cust.append(dict(id=cid, join=join, until=max(active_until, join), w=rnd.choice([1, 1, 1, 2, 3, 6])))
        daily_rev, daily_cogs = {}, {}
        oid_rows, item_rows = [], []
        for n in range(DAYS):
            d = start + timedelta(days=n)
            base = 5.5 + 0.012 * n + (1.8 if d.weekday() in (4, 5) else 0)
            for _ in range(max(1, int(rnd.gauss(base, 1.6)))):
                pool = [c for c in cust if c["join"] <= d <= c["until"]]
                if not pool: continue
                c = rnd.choices(pool, weights=[x["w"] for x in pool])[0]
                ch = rnd.choices([x[0] for x in CHANNELS], [x[1] for x in CHANNELS])[0]
                status = rnd.choices(["completed", "cancelled", "returned"], [.92, .04, .04])[0]
                oid = tx.insert("orders", dict(customer_id=c["id"], order_date=D(d), status=status, channel=ch))
                for _ in range(rnd.choice([1, 1, 1, 2, 2, 3])):
                    w = [p[7] * max(0.15, 1 + p[8] * (n / DAYS - 0.5) * 2.4) for p in PRODUCTS]
                    k = rnd.choices(range(len(PRODUCTS)), weights=w)[0]; q = rnd.choice([1, 1, 1, 2])
                    tx.insert("order_items", dict(order_id=oid, product_id=pids[k], qty=q, unit_price=PRODUCTS[k][2]))
                    if status == "completed":
                        daily_rev[d] = daily_rev.get(d, 0) + q * PRODUCTS[k][2]; daily_cogs[d] = daily_cogs.get(d, 0) + q * PRODUCTS[k][3]
        txns = []
        for n in range(DAYS):
            d = start + timedelta(days=n)
            if d in daily_rev:
                txns.append(dict(txn_date=D(d), type="income", category="Sales", amount=round(daily_rev[d], 2), description="Daily sales receipts"))
                txns.append(dict(txn_date=D(d), type="expense", category="Logistics", amount=round(daily_rev[d] * 0.022, 2), description="Shipping & delivery"))
            for cat, monthly in (("Rent", 90000), ("Salaries", 230000), ("Utilities", 26000)):
                txns.append(dict(txn_date=D(d), type="expense", category=cat, amount=round(monthly / 30, 2), description=f"{cat} (daily accrual)"))
            if n % 14 == 6:
                txns.append(dict(txn_date=D(d), type="expense", category="Inventory Purchase", amount=round(sum(daily_cogs.get(d - timedelta(days=k), 0) for k in range(14)) * 0.95, 2), description="Supplier restock"))
        tx.insert_many("transactions", txns)
        camps = [("Eid Mega Sale","Instagram",120000,118000,410000,"completed",-150,-110),
                 ("Google Search - Earbuds","Google Ads",80000,76000,290000,"active",-90,0),
                 ("Facebook Retargeting","Facebook",60000,58000,71000,"active",-70,0),
                 ("Influencer - Smart Watch","Influencer",90000,88000,95000,"active",-60,0),
                 ("Email Newsletter","Email",15000,12000,120000,"active",-120,0),
                 ("Marketplace Sponsored Ads","Marketplace",50000,45000,150000,"active",-80,0)]
        for name, ch, bud, sp, rev, st, s, e in camps:
            cs, ce = today + timedelta(days=s), today + timedelta(days=e)
            tx.insert("campaigns", dict(name=name, channel=ch, budget=bud, spend=sp, revenue=rev, status=st, start_date=D(cs), end_date=D(ce)))
            span = max(1, (ce - cs).days + 1); mk = []
            for k in range(span):
                dd = cs + timedelta(days=k)
                if start <= dd <= today: mk.append(dict(txn_date=D(dd), type="expense", category="Marketing", amount=round(sp / span, 2), description=f"{name} (daily spend)"))
            tx.insert_many("transactions", mk)
    return True

if __name__ == "__main__":
    print("seeded" if seed(force=True) else "already seeded")
