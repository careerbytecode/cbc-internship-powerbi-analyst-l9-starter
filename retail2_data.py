"""Practice data of the Power BI & Excel Business Analyst internship, Level 2 Explorer (CareerByteCode). Plain Python 3.
The same retail chain as Level 1, now a full year and a real data model: orders, customers, returns, month-end stock and a
budget. The data is clean (Level 1 was the cleaning); Level 2 is the modelling: CALCULATE, RANKX, budget variance, RFM,
cohorts, basket analysis, stock cover, forecasts, row-level security and what-if. Every set (1-20) is its own chain.
The scripts write CSV files for Power BI Desktop (free, Windows), Excel or Google Sheets + Looker Studio, and print the exact
numbers each visual must show. Write yours in answers/day-NN.txt to compare."""
import csv, os, random

CHAINS = ["Anna Stores", "Kumar Retail", "Green Basket", "Sri Fashions", "Book Corner", "Fresh Choice", "Spark Home",
          "Glow Beauty", "Fit Gear", "Paws Mart", "Toy World", "Sweet Treats", "Print Plus", "Cycle Hub", "Herbal Life",
          "Pizza Express Mart", "Shoe Street", "Craft Corner", "Tech Point", "Flower Mart"]
CITIES = ["Chennai", "Madurai", "Bengaluru", "Coimbatore", "Pune", "Hyderabad", "Kochi", "Mumbai", "Delhi", "Jaipur",
          "Lucknow", "Kolkata", "Ahmedabad", "Mysuru", "Trichy", "Chandigarh", "Indore", "Goa", "Vizag", "Puducherry"]
REGIONS = ["North", "South", "East", "West"]
CATS = {"Home": ["Lamp", "Cushion", "Mug", "Clock"], "Fashion": ["T-shirt", "Jeans", "Cap", "Socks"],
        "Electronics": ["Earbuds", "Charger", "Cable", "Speaker"], "Grocery": ["Rice", "Oil", "Tea", "Biscuits"]}
MONTHS = ["2025-12"] + [f"2026-{m:02d}" for m in range(1, 12)]          # 12 months: Dec 2025 to Nov 2026
FIRST = ["Asha", "Ravi", "Meena", "Arun", "Divya", "Karthik", "Priya", "Vikram", "Lakshmi", "Suresh", "Nisha", "Gopal", "Farah", "Joseph"]
LAST = ["Kumar", "Iyer", "Shah", "Reddy", "Nair", "Das", "Khan", "Singh", "Rao", "Pillai"]


def shop(s):
    s = max(1, min(20, int(s)))
    return {"set": s, "biz": CHAINS[s - 1], "city": CITIES[s - 1], "kind": "retail chain with 4 stores and a full year of data"}


def stores(s):
    c = CITIES[int(s) - 1]
    return [{"store_id": f"S{i + 1}", "store": f"{c} {r}", "region": r, "manager": f"manager{i + 1}@store.example"} for i, r in enumerate(REGIONS)]


def products(s):
    r = random.Random(6200 + int(s)); out = []
    for cat in sorted(CATS):
        for p in CATS[cat]:
            price = r.randint(2, 60) * 20
            out.append({"product_id": f"P{len(out) + 1:02d}", "product": p, "category": cat, "price": price, "cost": price * r.randint(45, 75) // 100})
    return out


def customers(s):
    r = random.Random(6300 + int(s)); out = []
    for k in range(1, 241 + 3 * int(s)):
        out.append({"customer_id": f"C{k:04d}", "name": f"{r.choice(FIRST)} {r.choice(LAST)}", "segment": r.choice(["Retail", "Retail", "Business"]),
                    "joined": r.choice(MONTHS[:9])})
    return out


def orders(s):
    """Order lines: order_id, line, date, store_id, customer_id, product_id, qty, price, discount (percent)."""
    r = random.Random(6400 + int(s)); P = products(s); S = stores(s); C = customers(s); out = []; oid = 50000
    pop = [p for p in P for _ in range(1 + (int(p["product_id"][1:]) * int(s)) % 4)]          # some products sell more
    for mi, m in enumerate(MONTHS):
        active = [c for c in C if MONTHS.index(c["joined"]) <= mi]
        for day in range(1, 29):
            for _ in range(r.randint(2, 5)):
                oid += 1; st = r.choice(S); cu = r.choice(active)
                if r.random() < 0.35 and mi > MONTHS.index(cu["joined"]) + 2:
                    continue                                       # customers drift away after a while (cohorts show it)
                items = r.sample(pop, r.randint(1, 3)); seen = set()
                for ln, p in enumerate(items, 1):
                    if p["product_id"] in seen:
                        continue
                    seen.add(p["product_id"])
                    out.append({"order_id": oid, "line": ln, "date": f"{m}-{day:02d}", "store_id": st["store_id"], "customer_id": cu["customer_id"],
                                "product_id": p["product_id"], "qty": r.randint(1, 4), "price": p["price"], "discount": r.choice([0, 0, 0, 5, 10])})
    return out


def returns(s):
    """Returned order lines: order_id, line, reason. About 4 percent."""
    r = random.Random(6500 + int(s))
    return [{"order_id": o["order_id"], "line": o["line"], "reason": r.choice(["damaged", "wrong size", "changed mind", "late"])}
            for o in orders(s) if r.random() < 0.04]


def budget(s):
    """Monthly budget of net sales per store (whole rupees)."""
    r = random.Random(6600 + int(s)); out = []
    for st in stores(s):
        base = r.randint(40, 70) * 1000
        for i, m in enumerate(MONTHS):
            out.append({"month": m, "store_id": st["store_id"], "budget": base + i * r.randint(0, 3) * 500})
    return out


def stock(s):
    """Month-end stock (units) per store and product, for the last 3 months."""
    r = random.Random(6700 + int(s)); out = []
    for m in MONTHS[-3:]:
        for st in stores(s):
            for p in products(s):
                out.append({"month": m, "store_id": st["store_id"], "product_id": p["product_id"], "units": r.choice([0, 0, 2, 5, 8, 12, 20, 35, 60])})
    return out


def gross(o):
    """Sales of one line in whole rupees: qty x price less the discount percent."""
    return round(o["qty"] * o["price"] * (100 - o["discount"]) / 100)


def write_files(s):
    """Writes data/<table>.csv for all 7 tables. Returns {table: row count}."""
    os.makedirs("data", exist_ok=True); counts = {}
    for name, rows in [("orders", orders(s)), ("returns", returns(s)), ("customers", customers(s)), ("products", products(s)),
                       ("stores", stores(s)), ("budget", budget(s)), ("stock", stock(s))]:
        with open(f"data/{name}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
        counts[name] = len(rows)
    return counts


def compare(day, expected):
    """Print what your report must show. If answers/day-NN.txt exists (lines like  Net sales = 813909 ), say which match."""
    path = f"answers/day-{int(day):02d}.txt"; mine = {}
    if os.path.isfile(path):
        for line in open(path, encoding="utf-8"):
            if "=" in line:
                k, v = line.split("=", 1); mine[k.strip().lower()] = v.strip().replace(",", "").replace("Rs", "").strip()
    print("Your report must show:")
    for k, v in expected.items():
        got = mine.get(k.lower())
        tag = "" if got is None else ("  MATCH" if got == str(v) else f"  DIFFERENT (you wrote {got})")
        print(f"  {k} = {v}{tag}")
    if not mine:
        print(f"(Optional: write your numbers in {path}, one 'name = number' per line, and run again to compare.)")
