"""Developer check: every reference solution must run, return rows, grade itself as correct,
and (for ordered drills) return the same order when SQLite scans tables in reverse.

Run:  python app/selfcheck.py        (add -v to print each expected result)
"""
import sys

sys.dont_write_bytecode = True
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine
from content_cards import CARDS
from content_drills import DRILLS, LEVELS

verbose = "-v" in sys.argv
problems = 0
ids = set()
for d in DRILLS:
    assert d["id"] not in ids, d["id"]
    ids.add(d["id"])
    try:
        exp = engine.expected_for(d)
        res = engine.check(d, d["solution"])
        notes = []
        if not res["correct"]:
            notes.append("SOLUTION DOES NOT GRADE AS CORRECT: " + " ".join(res["feedback"]))
        if d["kind"] != "plan" and not exp["rows"]:
            notes.append("EMPTY RESULT")
        if d["kind"] == "query":
            con = engine.open_sandbox(reverse_unordered=True)
            rev = engine.run_sql(con, d["solution"])
            con.close()
            if d["ordered"] and not engine._rows_equal(
                    [tuple(engine._norm(v) for v in r) for r in exp["rows"]],
                    [tuple(engine._norm(v) for v in r) for r in rev["rows"]]):
                notes.append("ORDER NOT DETERMINISTIC")
            ok, _ = engine.compare(exp, rev, False)
            if not ok:
                notes.append("ROW SET NOT DETERMINISTIC")
        line = f"{d['id']}  {len(exp['rows']):>5} rows x {len(exp['columns'])} cols  {exp['ms']:>4} ms  {d['title']}"
        if notes:
            problems += 1
            line += "   <-- " + "; ".join(notes)
        print(line)
        if verbose:
            print("      ", exp["columns"])
            for r in exp["rows"][:6]:
                print("      ", r)
    except Exception as e:  # noqa
        problems += 1
        print(f"{d['id']}  ERROR {type(e).__name__}: {e}")

card_ids = [c["id"] for c in CARDS]
assert len(card_ids) == len(set(card_ids)), "duplicate card id"
for lv in LEVELS:
    n_d = sum(1 for d in DRILLS if d["level"] == lv["id"])
    n_c = sum(1 for c in CARDS if c["level"] == lv["id"])
    lesson = os.path.join(engine.ROOT, "lessons", lv["lesson"])
    print(f"Level {lv['id']}: {n_d} drills, {n_c} cards, lesson {'ok' if os.path.exists(lesson) else 'MISSING'}")
print(f"\n{len(DRILLS)} drills, {len(CARDS)} cards, {problems} problem(s)")
sys.exit(1 if problems else 0)
