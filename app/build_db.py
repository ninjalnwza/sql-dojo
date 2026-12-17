"""Build data/practice.db - a SYNTHETIC semiconductor back-end dataset (test -> FVI -> tape&reel -> pack -> OQA).

Everything here is made up: company names, people, part numbers, yields. No real data.
The dataset's "today" is frozen at 2026-06-30 so every drill has one stable answer.

Run:  python app/build_db.py          (rebuilds data/practice.db from scratch)
Note: project checkpoint numbers in projects/*.md were computed from the shipped DB.
"""
import os
import random
import sqlite3
import sys
from datetime import datetime, timedelta

sys.dont_write_bytecode = True
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(ROOT, "data", "practice.db")

R = random.Random(20260630)
T0 = datetime(2025, 7, 1)
NOW = datetime(2026, 6, 30, 23, 59, 59)
DAYS = 364


def ts(d):
    return d.strftime("%Y-%m-%d %H:%M:%S")


def ds(d):
    return d.strftime("%Y-%m-%d")


def growth_day():
    """Day offset with volume ramping up over the year."""
    return int((DAYS - 1) * (R.random() ** 0.75))


def wchoice(pairs):
    items, weights = zip(*pairs)
    return R.choices(items, weights=weights, k=1)[0]


# ----------------------------------------------------------------------------- products
FAMILIES = [  # name, prefix, price range, base TEST fail rate
    ("Amplifier", "AMP", (0.8, 3.5), 0.020),
    ("Data Converter", "ADC", (2.5, 12.0), 0.040),
    ("Power Management", "PWR", (0.6, 4.0), 0.025),
    ("RF", "RFX", (4.0, 18.0), 0.060),
    ("Sensor", "SNS", (1.5, 8.0), 0.035),
]
FAM_RATE = {f[0]: f[3] for f in FAMILIES}
PACKAGES = {"QFN": [16, 24, 32, 48], "SOIC": [8, 14, 16], "TSSOP": [14, 20, 28],
            "BGA": [64, 100, 144], "LFCSP": [16, 32, 40]}

products = []
used_numbers = set()
pkg_cycle = list(PACKAGES)
pid = 0
for fam, prefix, (lo, hi), _ in FAMILIES:
    for i in range(8):
        pid += 1
        num = R.randint(1000, 9899)
        while num in used_numbers:
            num = R.randint(1000, 9899)
        used_numbers.add(num)
        pkg = pkg_cycle[(pid + i) % 5] if i < 5 else R.choice(pkg_cycle)
        launch = datetime(2019, 1, 1) + timedelta(days=R.randint(0, 2300))
        products.append(dict(product_id=pid, part_number=f"{prefix}-{num}", family=fam, package=pkg,
                             pin_count=R.choice(PACKAGES[pkg]), unit_price=round(R.uniform(lo, hi), 2),
                             launch_date=ds(launch)))
# two brand-new parts with no orders and no lots yet (anti-join material)
products.append(dict(product_id=41, part_number="SNS-9907", family="Sensor", package="LFCSP", pin_count=32,
                     unit_price=6.40, launch_date="2026-06-10"))
products.append(dict(product_id=42, part_number="RFX-9912", family="RF", package="BGA", pin_count=100,
                     unit_price=16.75, launch_date="2026-06-22"))
PROD = {p["product_id"]: p for p in products}
ACTIVE_PIDS = list(range(1, 41))

# ----------------------------------------------------------------------------- customers
CUSTOMERS = [
    ("Kansai Motion Works", "APAC", "Japan", "Automotive"),
    ("Hanbit Mobile", "APAC", "South Korea", "Consumer"),
    ("Lotus Automation", "APAC", "Thailand", "Industrial"),
    ("Formosa Netcom", "APAC", "Taiwan", "Communications"),
    ("Merlion Medical Devices", "APAC", "Singapore", "Healthcare"),
    ("Shenzhou Smart Home", "APAC", "China", "Consumer"),
    ("Bharat Power Controls", "APAC", "India", "Industrial"),
    ("Southern Cross Avionics", "APAC", "Australia", "Industrial"),
    ("Sakura Auto Electric", "APAC", "Japan", "Automotive"),
    ("Penang Precision Instruments", "APAC", "Malaysia", "Industrial"),
    ("Saigon Wearables", "APAC", "Vietnam", "Consumer"),
    ("Pearl River Telecom", "APAC", "China", "Communications"),
    ("Nordlicht Antriebstechnik", "EMEA", "Germany", "Automotive"),
    ("Alpenglow Sensorik", "EMEA", "Austria", "Industrial"),
    ("Helvetia MedTech", "EMEA", "Switzerland", "Healthcare"),
    ("Norrsken Wireless", "EMEA", "Sweden", "Communications"),
    ("Lumiere Mobilite", "EMEA", "France", "Automotive"),
    ("Tiber Robotics", "EMEA", "Italy", "Industrial"),
    ("Albion Audio Labs", "EMEA", "United Kingdom", "Consumer"),
    ("Iberia Grid Systems", "EMEA", "Spain", "Industrial"),
    ("Polder Health Instruments", "EMEA", "Netherlands", "Healthcare"),
    ("Bosphorus Appliance", "EMEA", "Turkiye", "Consumer"),
    ("Great Lakes Motors", "Americas", "USA", "Automotive"),
    ("Cascade Networks", "Americas", "USA", "Communications"),
    ("Lone Star Instruments", "Americas", "USA", "Industrial"),
    ("Bay Circuit Health", "Americas", "USA", "Healthcare"),
    ("Maple Leaf Robotics", "Americas", "Canada", "Industrial"),
    ("Sierra Madre Automotriz", "Americas", "Mexico", "Automotive"),
    ("Pampas Agro Sensors", "Americas", "Argentina", "Industrial"),
    # new accounts - no orders yet
    ("Andes Telecom", "Americas", "Chile", "Communications"),
    ("Mekong EV Systems", "APAC", "Vietnam", "Automotive"),
    ("Fjord Marine Electronics", "EMEA", "Norway", "Industrial"),
]
AFFINITY = {
    "Automotive": {"Sensor": 4, "Power Management": 3, "Amplifier": 2, "Data Converter": 1, "RF": 0.5},
    "Communications": {"RF": 5, "Data Converter": 3, "Amplifier": 1, "Power Management": 1, "Sensor": 0.3},
    "Healthcare": {"Data Converter": 4, "Amplifier": 3, "Sensor": 2, "Power Management": 1, "RF": 0.3},
    "Consumer": {"Power Management": 4, "Amplifier": 3, "Sensor": 1.5, "Data Converter": 1, "RF": 1},
    "Industrial": {"Sensor": 2, "Power Management": 2, "Amplifier": 2, "Data Converter": 2, "RF": 1},
}
CHRONIC_LATE = {7, 19, 28}
customers = []
cust_weight = {}
for i, (name, region, country, seg) in enumerate(CUSTOMERS, start=1):
    if i <= 29:
        since = datetime(2014, 1, 1) + timedelta(days=R.randint(0, 4000))
        cust_weight[i] = R.choice([0.4, 0.6, 0.8, 1.0, 1.0, 1.3, 1.7, 2.4])
    else:
        since = datetime(2026, 6, 1) + timedelta(days=R.randint(0, 25))
    customers.append(dict(customer_id=i, customer_name=name, region=region, country=country, segment=seg,
                          since_date=ds(since)))
CUST = {c["customer_id"]: c for c in customers}

# ----------------------------------------------------------------------------- orders + shipments
QTY_DISC = {1000: 0.0, 2500: 0.02, 5000: 0.05, 10000: 0.08, 20000: 0.12}
raw_orders = []
for _ in range(1800):
    cid = wchoice(list(cust_weight.items()))
    aff = AFFINITY[CUST[cid]["segment"]]
    pid = wchoice([(p, aff[PROD[p]["family"]]) for p in ACTIVE_PIDS])
    od = T0 + timedelta(days=growth_day())
    qty = wchoice([(1000, 20), (2500, 25), (5000, 30), (10000, 18), (20000, 7)])
    raw_orders.append(dict(customer_id=cid, product_id=pid, order_dt=od,
                           due_dt=od + timedelta(days=R.randint(21, 60)), qty_ordered=qty,
                           unit_price=round(PROD[pid]["unit_price"] * (1 - QTY_DISC[qty]), 2),
                           cancelled=R.random() < 0.04))
raw_orders.sort(key=lambda o: o["order_dt"])
orders, raw_ships = [], []
for oid, o in enumerate(raw_orders, start=1):
    o["order_id"] = oid
    status = "Cancelled"
    if not o["cancelled"]:
        mean = -7.0
        if o["customer_id"] in CHRONIC_LATE:
            mean += 9
        if PROD[o["product_id"]]["family"] == "RF":
            mean += 4
        if CUST[o["customer_id"]]["region"] == "Americas":
            mean += 2
        delta = round(R.gauss(mean, 4))
        if R.random() < 0.06:
            delta += R.randint(10, 30)
        parts = wchoice([(1, 60), (2, 30), (3, 10)])
        final = max(o["due_dt"] + timedelta(days=delta), o["order_dt"] + timedelta(days=7 * parts))
        ship_dates = [final]
        for _ in range(parts - 1):  # earlier partial shipments lead up to the final one
            ship_dates.insert(0, ship_dates[0] - timedelta(days=R.randint(3, 6)))
        if parts == 1:
            qtys = [o["qty_ordered"]]
        elif parts == 2:
            a = int(o["qty_ordered"] * R.choice([0.4, 0.5, 0.6]))
            qtys = [a, o["qty_ordered"] - a]
        else:
            a = int(o["qty_ordered"] * 0.4)
            b = int(o["qty_ordered"] * 0.3)
            qtys = [a, b, o["qty_ordered"] - a - b]
        shipped = 0
        for ship, q in zip(ship_dates, qtys):
            if ship <= NOW:
                raw_ships.append(dict(order_id=oid, ship_dt=ship, qty_shipped=q))
                shipped += q
        status = "Shipped" if shipped == o["qty_ordered"] else "Open"
    orders.append(dict(order_id=oid, customer_id=o["customer_id"], product_id=o["product_id"],
                       order_date=ds(o["order_dt"]), due_date=ds(o["due_dt"]), qty_ordered=o["qty_ordered"],
                       unit_price=o["unit_price"], status=status))
# deliberate data-quality issue: a dozen fully shipped orders never got their status updated
stale = R.sample([o for o in orders if o["status"] == "Shipped"], 12)
for o in stale:
    o["status"] = "Open"
raw_ships.sort(key=lambda s: (s["ship_dt"], s["order_id"]))
shipments = [dict(shipment_id=i, order_id=s["order_id"], ship_date=ds(s["ship_dt"]), qty_shipped=s["qty_shipped"])
             for i, s in enumerate(raw_ships, start=1)]

# ----------------------------------------------------------------------------- steps, equipment, people
steps = [
    dict(step_id=1, step_name="TEST", description="Final electrical test", std_uph=1800),
    dict(step_id=2, step_name="FVI", description="Final visual inspection", std_uph=900),
    dict(step_id=3, step_name="TNR", description="Tape and reel", std_uph=2500),
    dict(step_id=4, step_name="PACK", description="Dry pack and label", std_uph=3000),
    dict(step_id=5, step_name="OQA", description="Outgoing quality assurance", std_uph=1500),
]
UPH = {s["step_id"]: s["std_uph"] for s in steps}
equipment = []
eid = 0


def add_eq(name, step_id, model, install=None):
    global eid
    eid += 1
    inst = install or ds(datetime(2015, 1, 1) + timedelta(days=R.randint(0, 3600)))
    equipment.append(dict(equip_id=eid, equip_name=name, step_id=step_id, model=model,
                          line=f"L{(eid % 3) + 1}", install_date=inst))


for i in range(1, 11):
    add_eq(f"TST-{i:02d}", 1, "HT-3000" if i <= 6 else "HT-5000")
for i in range(1, 9):
    add_eq(f"FVI-{i:02d}", 2, "Scope-M" if i <= 5 else "AOI-X2")
add_eq("FVI-09", 2, "AOI-X2", "2026-06-20")  # installed, not yet used
for i in range(1, 6):
    add_eq(f"TNR-{i:02d}", 3, "TR-200")
for i in range(1, 5):
    add_eq(f"PCK-{i:02d}", 4, "VacSeal-8")
for i in range(1, 4):
    add_eq(f"OQA-{i:02d}", 5, "QA-Bench")
EQ = {e["equip_id"]: e for e in equipment}
EQ_BY_STEP = {}
for e in equipment:
    if e["equip_name"] != "FVI-09":
        EQ_BY_STEP.setdefault(e["step_id"], []).append((e["equip_id"], R.choice([0.7, 1.0, 1.0, 1.3])))

GIVEN = ["Anan", "Boonsri", "Chai", "Darunee", "Ekachai", "Fon", "Kanya", "Lamai", "Malee", "Niran", "Orn", "Pim",
         "Ratana", "Somchai", "Suda", "Thana", "Udom", "Wanida", "Yada", "Arthit", "Busaba", "Chanida", "Decha",
         "Kamon", "Krit", "Mali", "Nattapong", "Pakorn", "Preecha", "Siriporn", "Somsak", "Sunisa", "Tawan",
         "Wichai", "Wipa", "Kittisak", "Narong", "Pranee", "Saowanee", "Thawatchai"]
SUR = ["Srisuk", "Wongsa", "Chaiyaporn", "Thongdee", "Boonmee", "Saetang", "Phromma", "Kaewmanee", "Suwannarat",
       "Inthong", "Rattanakul", "Pongsiri", "Jantarat", "Meesuk", "Ngamdee", "Sombat", "Charoen", "Panya",
       "Kongkaew", "Namwong"]
names = set()


def new_name():
    while True:
        n = f"{R.choice(GIVEN)} {R.choice(SUR)}"
        if n not in names:
            names.add(n)
            return n


operators = [dict(operator_id=1, full_name=new_name(), role="Manager", shift="A", step_id=None,
                  hire_date="2011-03-14", supervisor_id=None)]
SUP = {}
oid = 1
for shift in "ABC":
    for k in range(2):
        oid += 1
        SUP[(shift, k)] = oid
        operators.append(dict(operator_id=oid, full_name=new_name(), role="Supervisor", shift=shift, step_id=None,
                              hire_date=ds(datetime(2012, 1, 1) + timedelta(days=R.randint(0, 2500))),
                              supervisor_id=1))
HEADCOUNT = {1: 4, 2: 5, 3: 2, 4: 2, 5: 3}
POOL = {}
for shift in "ABC":
    for step_id, n in HEADCOUNT.items():
        for _ in range(n):
            oid += 1
            operators.append(dict(operator_id=oid, full_name=new_name(), role="Operator", shift=shift,
                                  step_id=step_id,
                                  hire_date=ds(datetime(2015, 1, 1) + timedelta(days=R.randint(0, 4100))),
                                  supervisor_id=SUP[(shift, 0 if step_id <= 2 else 1)]))
            POOL.setdefault((step_id, shift), []).append(oid)


def shift_of(d):
    return "A" if 7 <= d.hour < 15 else ("B" if 15 <= d.hour < 23 else "C")


# ----------------------------------------------------------------------------- defect codes
defect_codes = [
    ("E01", "Open / short", "Electrical"), ("E02", "Leakage", "Electrical"),
    ("E03", "Functional fail", "Electrical"), ("E04", "Parametric out of spec", "Electrical"),
    ("E05", "Contact fail", "Electrical"),
    ("V01", "Scratch", "Visual"), ("V02", "Bent lead", "Visual"), ("V03", "Mark defect", "Visual"),
    ("V04", "Contamination", "Visual"), ("V05", "Package crack", "Visual"), ("V06", "Coplanarity", "Visual"),
    ("V07", "Foreign material", "Visual"),  # defined but never recorded
    ("M01", "Pocket misplacement", "Mechanical"), ("M02", "Cover tape seal", "Mechanical"),
    ("M03", "Lead damage", "Mechanical"),
    ("P01", "Label mismatch", "Packaging"), ("P02", "Quantity mismatch", "Packaging"),
    ("P03", "Bag seal fail", "Packaging"), ("P04", "Wrong orientation", "Packaging"),
]
CODE_W = {
    1: [("E03", .40), ("E04", .28), ("E01", .15), ("E02", .10), ("E05", .07)],
    2: [("V01", .34), ("V02", .22), ("V03", .18), ("V04", .12), ("V05", .08), ("V06", .06)],
    3: [("M01", .5), ("M02", .3), ("M03", .2)],
    4: [("P01", .45), ("P02", .25), ("P03", .2), ("P04", .1)],
    5: [("P01", .35), ("P02", .2), ("V03", .25), ("V01", .2)],
}


def split_defects(step_id, package, rejects):
    if rejects <= 0:
        return []
    w = dict(CODE_W[step_id])
    if step_id == 2 and package == "BGA":
        w["V06"] = 0.30
    if step_id == 2 and package in ("SOIC", "TSSOP"):
        w["V02"] = 0.40
    codes = list(w)
    k = min(len(codes), rejects, R.choice([1, 2, 2, 3, 3, 4]))
    chosen = []
    pool = dict(w)
    for _ in range(k):
        c = wchoice(list(pool.items()))
        chosen.append(c)
        del pool[c]
    raw = [w[c] * R.uniform(0.6, 1.4) for c in chosen]
    tot = sum(raw)
    qtys = [max(1, int(rejects * r / tot)) for r in raw]
    qtys[0] += rejects - sum(qtys)
    if qtys[0] < 1:  # rounding pushed the first share below 1: collapse to one code
        return [(chosen[0], rejects)]
    return list(zip(chosen, qtys))


# ----------------------------------------------------------------------------- lots and their route
live_orders = [o for o in raw_orders if not o["cancelled"]]
raw_lots = []
while len(raw_lots) < 4200:
    if R.random() < 0.8:
        o = R.choice(live_orders)
        created = o["order_dt"] + timedelta(days=R.uniform(0.5, 10))
        if created > NOW - timedelta(hours=2):
            continue
        raw_lots.append(dict(product_id=o["product_id"], order_id=o["order_id"], created=created))
    else:
        created = T0 + timedelta(days=growth_day(), seconds=R.randint(0, 86399))
        raw_lots.append(dict(product_id=R.choice(ACTIVE_PIDS), order_id=None, created=created))
raw_lots.sort(key=lambda l: l["created"])

WAIT_MEAN = {1: 8.0, 2: 30.0, 3: 4.0, 4: 3.0, 5: 10.0}
TST07_BAD = (datetime(2026, 3, 1), datetime(2026, 4, 16))
lots, lot_steps, defects = [], [], []
month_seq = {}
ls_id = 0
for lot_id, l in enumerate(raw_lots, start=1):
    created = l["created"].replace(microsecond=0)
    ym = created.strftime("%y%m")
    month_seq[ym] = month_seq.get(ym, 0) + 1
    p = PROD[l["product_id"]]
    start_qty = wchoice([(500, 8), (1000, 16), (1500, 12), (2000, 18), (2500, 14), (3000, 14), (4000, 10), (5000, 8)])
    priority = "Hot" if R.random() < 0.12 else "Normal"
    fate = R.random()
    scrap_lot = fate < 0.006
    hold_after = R.randint(1, 4) if 0.006 <= fate < 0.016 else None
    progress = (created - T0).days / 365.0
    status = "WIP"
    t = created
    qty = start_qty
    for step_id in range(1, 6):
        mean = WAIT_MEAN[step_id] * (0.3 if priority == "Hot" else 1.0)
        if step_id == 2:
            mean *= 1 + 0.6 * progress  # the FVI queue gets worse as volume ramps
        start = (t + timedelta(hours=R.expovariate(1 / mean) + 0.1)).replace(microsecond=0)
        if start > NOW:
            break
        equip_id = wchoice(EQ_BY_STEP[step_id])
        eq = EQ[equip_id]
        hours = qty / UPH[step_id] * R.lognormvariate(0, 0.15) + 0.25
        if eq["model"] == "AOI-X2":
            hours *= 0.6
        end = (start + timedelta(hours=hours)).replace(microsecond=0)
        shift = shift_of(start)
        operator_id = R.choice(POOL[(step_id, shift)])
        ls_id += 1
        if end > NOW:
            lot_steps.append(dict(lot_step_id=ls_id, lot_id=lot_id, step_id=step_id, equip_id=equip_id,
                                  operator_id=operator_id, start_time=ts(start), end_time=None,
                                  qty_in=qty, qty_out=None))
            break
        if step_id == 1:
            rate = FAM_RATE[p["family"]] * {"BGA": 1.5, "QFN": 1.1}.get(p["package"], 1.0)
            if eq["equip_name"] == "TST-07" and TST07_BAD[0] <= start < TST07_BAD[1]:
                rate *= 2.4
            if eq["equip_name"] == "TST-03":
                rate *= 1.15
            rate *= R.lognormvariate(0, 0.35)
            if scrap_lot:
                rate = R.uniform(0.25, 0.5)
        elif step_id == 2:
            rate = 0.012 * {"BGA": 1.6, "QFN": 1.3, "TSSOP": 1.1}.get(p["package"], 1.0)
            rate *= {"C": 1.35, "B": 1.05}.get(shift, 1.0)
            if eq["model"] == "AOI-X2":
                rate *= 1.15
            rate *= R.lognormvariate(0, 0.4)
        else:
            rate = {3: 0.003, 4: 0.001, 5: 0.002}[step_id] * R.lognormvariate(0, 0.5)
        exact = qty * rate
        rejects = min(qty, int(exact) + (1 if R.random() < exact - int(exact) else 0))
        for code, q in split_defects(step_id, p["package"], rejects):
            defects.append(dict(lot_step_id=ls_id, defect_code=code, qty=q))
        lot_steps.append(dict(lot_step_id=ls_id, lot_id=lot_id, step_id=step_id, equip_id=equip_id,
                              operator_id=operator_id, start_time=ts(start), end_time=ts(end),
                              qty_in=qty, qty_out=qty - rejects))
        qty -= rejects
        t = end
        if scrap_lot and step_id == 1:
            status = "Scrapped"
            break
        if hold_after == step_id:
            status = "On Hold"
            break
        if step_id == 5:
            status = "Completed"
    lots.append(dict(lot_id=lot_id, lot_number=f"LT-{ym}-{month_seq[ym]:04d}", product_id=l["product_id"],
                     order_id=l["order_id"], start_qty=start_qty, created_at=ts(created), priority=priority,
                     status=status))
for i, d in enumerate(defects, start=1):
    d["defect_id"] = i
LOT = {l["lot_id"]: l for l in lots}

# ----------------------------------------------------------------------------- downtime
BREAK_RATE = {"TST-07": 3.5, "FVI-03": 2.8, "TNR-02": 3.0}
raw_dt = []
for e in equipment:
    if e["equip_name"] == "FVI-09":
        continue
    ev = []
    d = T0 + timedelta(days=R.randint(0, 13), hours=8, minutes=R.randint(0, 59))
    while d < NOW:
        ev.append((d, R.uniform(2, 4), "PM", "Planned"))
        d += timedelta(days=14)

    def poisson_events(per_30d, dur, reason, cat):
        t_ = T0
        while True:
            t_ = t_ + timedelta(days=R.expovariate(per_30d / 30.0))
            if t_ >= NOW:
                break
            ev.append((t_, dur(), reason, cat))

    if e["step_id"] in (1, 3):
        poisson_events(8.0, lambda: R.uniform(0.3, 1.5), "Setup", "Planned")
    poisson_events(BREAK_RATE.get(e["equip_name"], 1.2), lambda: min(36.0, R.lognormvariate(0.7, 0.8)),
                   "Breakdown", "Unplanned")
    poisson_events(0.8, lambda: R.uniform(0.5, 3.0), "No Material", "Unplanned")
    poisson_events(0.4, lambda: R.uniform(1.0, 6.0), "Engineering", "Planned")
    ev.sort(key=lambda x: x[0])
    last_end = T0
    for start, hours, reason, cat in ev:
        start = start.replace(microsecond=0)
        if start < last_end:
            continue  # no overlapping events on one machine
        end = (start + timedelta(hours=hours)).replace(microsecond=0)
        raw_dt.append(dict(equip_id=e["equip_id"], start=start, end=end if end <= NOW else None,
                           reason=reason, category=cat))
        last_end = end
    ongoing = {"TST-04": datetime(2026, 6, 30, 20, 15), "PCK-02": datetime(2026, 6, 30, 22, 40)}.get(e["equip_name"])
    if ongoing and ongoing > last_end:  # two machines are down right "now"
        raw_dt.append(dict(equip_id=e["equip_id"], start=ongoing, end=None, reason="Breakdown", category="Unplanned"))
raw_dt.sort(key=lambda x: (x["start"], x["equip_id"]))
downtime = [dict(downtime_id=i, equip_id=d["equip_id"], start_time=ts(d["start"]),
                 end_time=ts(d["end"]) if d["end"] else None, reason=d["reason"], category=d["category"])
            for i, d in enumerate(raw_dt, start=1)]

# ----------------------------------------------------------------------------- messy staging table
OPN = {o["operator_id"]: o["full_name"] for o in operators}
fvi_recent = [s for s in lot_steps if s["step_id"] == 2 and s["end_time"] and s["end_time"] >= "2026-05-01"]
base = R.sample(fvi_recent, 420)


def mess_code(code):
    r = R.random()
    if r < 0.20:
        code = code.lower()
    elif r < 0.35:
        code = R.choice([" ", "  "]) + code + R.choice(["", " "])
    elif r < 0.40:
        code = " " + code.lower() + " "
    return code


def mess_station(name):
    r = R.random()
    if r < 0.15:
        return name.lower()
    if r < 0.27:
        return name.replace("-", "_")
    if r < 0.33:
        return " " + name
    return name


def mess_qty(n):
    r = R.random()
    if r < 0.05:
        return ""
    if r < 0.09:
        return "N/A"
    if r < 0.12:
        return None
    return str(n)


scans = []
for s in base:
    rej = s["qty_in"] - s["qty_out"]
    scans.append(dict(lot_code=mess_code(LOT[s["lot_id"]]["lot_number"]), station=mess_station(EQ[s["equip_id"]]["equip_name"]),
                      inspector=OPN[s["operator_id"]], scanned_at=s["end_time"], reject_qty=mess_qty(rej),
                      remark=R.choice([None, None, "", "ok", "ok", "recheck"])))
for row in R.sample(scans[:420], 40):  # exact double scans
    scans.append(dict(row))
for row in R.sample(scans[:420], 35):  # later re-scan of the same lot
    later = datetime.strptime(row["scanned_at"], "%Y-%m-%d %H:%M:%S") + timedelta(minutes=R.randint(40, 300))
    q = row["reject_qty"]
    newq = str(int(q) + R.randint(0, 3)) if q and q.isdigit() else "2"
    scans.append(dict(lot_code=mess_code(row["lot_code"].strip().upper()), station=row["station"],
                      inspector=row["inspector"], scanned_at=ts(later), reject_qty=newq, remark="rescan"))
for i in range(6):  # lot codes that do not exist in lots
    scans.append(dict(lot_code=f"LT-2606-99{i:02d}", station="FVI-02", inspector=R.choice(list(OPN.values())),
                      scanned_at=ts(datetime(2026, 6, 10 + i, 9, 30)), reject_qty=str(R.randint(0, 9)), remark=None))
R.shuffle(scans)
for i, s in enumerate(scans, start=1):
    s["scan_id"] = i

# ----------------------------------------------------------------------------- write the database
SCHEMA = """
CREATE TABLE products (
  product_id   INTEGER PRIMARY KEY,
  part_number  TEXT NOT NULL UNIQUE,
  family       TEXT NOT NULL,
  package      TEXT NOT NULL,
  pin_count    INTEGER NOT NULL,
  unit_price   REAL NOT NULL,
  launch_date  TEXT NOT NULL
);
CREATE TABLE customers (
  customer_id   INTEGER PRIMARY KEY,
  customer_name TEXT NOT NULL,
  region        TEXT NOT NULL,
  country       TEXT NOT NULL,
  segment       TEXT NOT NULL,
  since_date    TEXT NOT NULL
);
CREATE TABLE orders (
  order_id    INTEGER PRIMARY KEY,
  customer_id INTEGER NOT NULL REFERENCES customers(customer_id),
  product_id  INTEGER NOT NULL REFERENCES products(product_id),
  order_date  TEXT NOT NULL,
  due_date    TEXT NOT NULL,
  qty_ordered INTEGER NOT NULL,
  unit_price  REAL NOT NULL,
  status      TEXT NOT NULL
);
CREATE TABLE shipments (
  shipment_id INTEGER PRIMARY KEY,
  order_id    INTEGER NOT NULL REFERENCES orders(order_id),
  ship_date   TEXT NOT NULL,
  qty_shipped INTEGER NOT NULL
);
CREATE TABLE steps (
  step_id     INTEGER PRIMARY KEY,
  step_name   TEXT NOT NULL,
  description TEXT NOT NULL,
  std_uph     INTEGER NOT NULL
);
CREATE TABLE equipment (
  equip_id     INTEGER PRIMARY KEY,
  equip_name   TEXT NOT NULL,
  step_id      INTEGER NOT NULL REFERENCES steps(step_id),
  model        TEXT NOT NULL,
  line         TEXT NOT NULL,
  install_date TEXT NOT NULL
);
CREATE TABLE operators (
  operator_id   INTEGER PRIMARY KEY,
  full_name     TEXT NOT NULL,
  role          TEXT NOT NULL,
  shift         TEXT NOT NULL,
  step_id       INTEGER REFERENCES steps(step_id),
  hire_date     TEXT NOT NULL,
  supervisor_id INTEGER REFERENCES operators(operator_id)
);
CREATE TABLE lots (
  lot_id     INTEGER PRIMARY KEY,
  lot_number TEXT NOT NULL,
  product_id INTEGER NOT NULL REFERENCES products(product_id),
  order_id   INTEGER REFERENCES orders(order_id),
  start_qty  INTEGER NOT NULL,
  created_at TEXT NOT NULL,
  priority   TEXT NOT NULL,
  status     TEXT NOT NULL
);
CREATE TABLE lot_steps (
  lot_step_id INTEGER PRIMARY KEY,
  lot_id      INTEGER NOT NULL REFERENCES lots(lot_id),
  step_id     INTEGER NOT NULL REFERENCES steps(step_id),
  equip_id    INTEGER NOT NULL REFERENCES equipment(equip_id),
  operator_id INTEGER NOT NULL REFERENCES operators(operator_id),
  start_time  TEXT NOT NULL,
  end_time    TEXT,
  qty_in      INTEGER NOT NULL,
  qty_out     INTEGER
);
CREATE TABLE defect_codes (
  defect_code TEXT PRIMARY KEY,
  description TEXT NOT NULL,
  category    TEXT NOT NULL
);
CREATE TABLE defects (
  defect_id   INTEGER PRIMARY KEY,
  lot_step_id INTEGER NOT NULL REFERENCES lot_steps(lot_step_id),
  defect_code TEXT NOT NULL REFERENCES defect_codes(defect_code),
  qty         INTEGER NOT NULL
);
CREATE TABLE downtime (
  downtime_id INTEGER PRIMARY KEY,
  equip_id    INTEGER NOT NULL REFERENCES equipment(equip_id),
  start_time  TEXT NOT NULL,
  end_time    TEXT,
  reason      TEXT NOT NULL,
  category    TEXT NOT NULL
);
CREATE TABLE stg_fvi_scans (
  scan_id    INTEGER PRIMARY KEY,
  lot_code   TEXT,
  station    TEXT,
  inspector  TEXT,
  scanned_at TEXT,
  reject_qty TEXT,
  remark     TEXT
);
"""


def insert(con, table, rows, cols):
    con.executemany(f"INSERT INTO {table} ({','.join(cols)}) VALUES ({','.join('?' * len(cols))})",
                    [tuple(r[c] for c in cols) for r in rows])


def main():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    tmp = DB_PATH + ".tmp"
    if os.path.exists(tmp):
        os.remove(tmp)
    con = sqlite3.connect(tmp)
    con.executescript(SCHEMA)
    insert(con, "products", products, ["product_id", "part_number", "family", "package", "pin_count", "unit_price", "launch_date"])
    insert(con, "customers", customers, ["customer_id", "customer_name", "region", "country", "segment", "since_date"])
    insert(con, "orders", orders, ["order_id", "customer_id", "product_id", "order_date", "due_date", "qty_ordered", "unit_price", "status"])
    insert(con, "shipments", shipments, ["shipment_id", "order_id", "ship_date", "qty_shipped"])
    insert(con, "steps", steps, ["step_id", "step_name", "description", "std_uph"])
    insert(con, "equipment", equipment, ["equip_id", "equip_name", "step_id", "model", "line", "install_date"])
    insert(con, "operators", operators, ["operator_id", "full_name", "role", "shift", "step_id", "hire_date", "supervisor_id"])
    insert(con, "lots", lots, ["lot_id", "lot_number", "product_id", "order_id", "start_qty", "created_at", "priority", "status"])
    insert(con, "lot_steps", lot_steps, ["lot_step_id", "lot_id", "step_id", "equip_id", "operator_id", "start_time", "end_time", "qty_in", "qty_out"])
    con.executemany("INSERT INTO defect_codes VALUES (?,?,?)", defect_codes)
    insert(con, "defects", defects, ["defect_id", "lot_step_id", "defect_code", "qty"])
    insert(con, "downtime", downtime, ["downtime_id", "equip_id", "start_time", "end_time", "reason", "category"])
    insert(con, "stg_fvi_scans", scans, ["scan_id", "lot_code", "station", "inspector", "scanned_at", "reject_qty", "remark"])
    con.commit()
    con.execute("VACUUM")
    con.close()
    os.replace(tmp, DB_PATH)
    con = sqlite3.connect(DB_PATH)
    for (name,) in con.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name").fetchall():
        print(f"{name:16s} {con.execute(f'SELECT COUNT(*) FROM {name}').fetchone()[0]:>7,d} rows")
    con.close()
    print("wrote", DB_PATH, f"({os.path.getsize(DB_PATH) / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
