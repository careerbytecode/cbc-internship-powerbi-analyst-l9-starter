"""The core of the target check: each store's monthly budget and its real daily pattern of net sales, from the year of
orders and returns of your Level 2 chain (plain Python, no Power BI needed on the server). No web code here."""
import random
from collections import Counter

import retail2_data as DD

from app.my_set import SET   # Day 1 writes app/my_set.py with your set number;      # your set number: the chain
TITLE = "Target check"
STORES = [s["store_id"] for s in DD.stores(SET)]
FIELDS = {"store": {"type": "choice", "choices": STORES}, "month": {"type": "choice", "choices": DD.MONTHS},
          "day": {"type": "int", "min": 1, "max": 28}, "net_so_far": {"type": "int", "min": 0, "max": 10000000}}
_M = {}            # what was learned, made once per run


def model():
    """Budget per store and month, and the real net sales per store, month and day (returned lines taken out)."""
    if _M:
        return _M
    back = {(r["order_id"], r["line"]) for r in DD.returns(SET)}; net = Counter()
    for o in DD.orders(SET):
        if (o["order_id"], o["line"]) not in back:
            net[(o["store_id"], o["date"][:7])] += DD.gross(o)
    _M.update(budget={(b["store_id"], b["month"]): b["budget"] for b in DD.budget(SET)}, net=dict(net))
    return _M


def predict(x):
    """x = store, month, day and net_so_far. Returns label, score (forecast as percent of budget, max 100) and the why."""
    m = model(); bud = m["budget"][(x["store"], x["month"])]
    forecast = x["net_so_far"] * 28 / x["day"]; pct = 100 * forecast / bud
    label = "on track" if pct >= 100 else "at risk" if pct >= 90 else "behind"
    why = [f"forecast Rs {forecast:,.0f} for 28 selling days", f"budget Rs {bud:,} ({pct:.0f} percent)"]
    if label != "on track":
        why.append(f"needs about Rs {max(0, bud - x['net_so_far']) / max(1, 28 - x['day']):,.0f} a day from now")
    return {"label": label, "score": int(min(100, pct)), "why": why}


def sample(s, k):
    """A real-looking question for set s: a store and month of the chain, a day, and what it really sold by that day."""
    r = random.Random(5500 + 31 * s + k); st = r.choice(STORES); mo = r.choice(DD.MONTHS); d = r.randint(5, 25)
    full = model()["net"].get((st, mo), 0) if s == SET else 50000
    return {"store": st, "month": mo, "day": d, "net_so_far": int(full * d / 28 * r.choice([0.8, 0.95, 1.0, 1.1]))}


CASES = [   # 8 cases the finance lead checked: nothing sold by day 20 is behind, a huge first week is on track
    ({"store": "S1", "month": "2026-01", "day": 20, "net_so_far": 0}, "behind"),
    ({"store": "S2", "month": "2026-05", "day": 14, "net_so_far": 100}, "behind"),
    ({"store": "S3", "month": "2026-08", "day": 25, "net_so_far": 1000}, "behind"),
    ({"store": "S4", "month": "2026-11", "day": 10, "net_so_far": 500}, "behind"),
    ({"store": "S1", "month": "2026-03", "day": 7, "net_so_far": 500000}, "on track"),
    ({"store": "S2", "month": "2025-12", "day": 10, "net_so_far": 900000}, "on track"),
    ({"store": "S3", "month": "2026-06", "day": 20, "net_so_far": 2000000}, "on track"),
    ({"store": "S4", "month": "2026-09", "day": 28, "net_so_far": 5000000}, "on track"),
]
