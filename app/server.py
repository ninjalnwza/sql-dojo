"""SQL Dojo - local practice server (Python standard library only).

Start:  python app/server.py            (or double-click "Start SQL Dojo.bat")
It serves http://127.0.0.1:8765 on this machine only and opens your browser.
Your progress is kept in data/progress.json.
"""
import sys

sys.dont_write_bytecode = True

import json
import math
import os
import re
import threading
import time
import webbrowser
from datetime import date, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

APP_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, APP_DIR)

import engine
from content_cards import CARDS
from content_drills import DRILLS, LEVELS

ROOT = engine.ROOT
PROGRESS_PATH = os.path.join(engine.DATA_DIR, "progress.json")
LESSON_DIR = os.path.join(ROOT, "lessons")
PROJECT_DIR = os.path.join(ROOT, "projects")
DRILL = {d["id"]: d for d in DRILLS}
CARD = {c["id"]: c for c in CARDS}
MASTERED_DAYS = 21
DEFAULT_SETTINGS = dict(new_drills_per_day=4, max_drill_reviews=6, new_cards_per_day=8)
FIRST_INTERVAL = {"drill": {1: 1, 2: 3, 3: 8}, "card": {1: 1, 2: 2, 3: 5}}
DISPLAY_ROWS = 200

lock = threading.RLock()


def today():
    return os.environ.get("SQLDOJO_TODAY") or date.today().isoformat()


def plus_days(day, n):
    return (date.fromisoformat(day) + timedelta(days=n)).isoformat()


# ----------------------------------------------------------------------------- progress file
def load_progress():
    try:
        with open(PROGRESS_PATH, encoding="utf-8") as f:
            p = json.load(f)
    except (OSError, ValueError):
        p = {}
    p.setdefault("version", 1)
    p.setdefault("settings", {})
    for k, v in DEFAULT_SETTINGS.items():
        p["settings"].setdefault(k, v)
    for k in ("drills", "cards", "log"):
        p.setdefault(k, {})
    for k in ("skipped", "lessons_read"):
        p.setdefault(k, [])
    return p


def save_progress(p):
    os.makedirs(engine.DATA_DIR, exist_ok=True)
    tmp = PROGRESS_PATH + ".tmp"
    data = json.dumps(p, indent=1, sort_keys=True)
    for attempt in range(6):
        try:
            with open(tmp, "w", encoding="utf-8") as f:
                f.write(data)
            os.replace(tmp, PROGRESS_PATH)
            return
        except OSError:  # OneDrive sometimes holds the file for a moment
            time.sleep(0.25)
    raise OSError("Could not write data/progress.json (is it locked by another program?)")


PROGRESS = load_progress()


def day_log(p):
    return p["log"].setdefault(today(), dict(drill_reviews=0, new_drills=0, card_reviews=0, new_cards=0,
                                             bonus_new=0, wrong=0))


def day_state(rec):
    """Per-day attempt info for one drill (reset when the date changes)."""
    d = rec.get("day")
    if not d or d.get("date") != today():
        d = dict(date=today(), wrong=0, hint=False, revealed=False, solved=False)
        rec["day"] = d
    return d


# ----------------------------------------------------------------------------- spaced repetition
def schedule(rec, rating, kind):
    """rating: 0 again, 1 hard, 2 good, 3 easy. Mutates rec."""
    ease = rec.get("ease", 2.5)
    reps = rec.get("reps", 0)
    interval = rec.get("interval", 0)
    if rating == 0:
        reps = 0
        interval = 1 if kind == "drill" else 0
        ease = max(1.3, ease - 0.2)
        rec["lapses"] = rec.get("lapses", 0) + (1 if rec.get("seen") else 0)
    elif reps == 0:
        interval = FIRST_INTERVAL[kind][rating]
        reps = 1
        ease = max(1.3, ease - 0.15) if rating == 1 else (min(3.0, ease + 0.1) if rating == 3 else ease)
    else:
        if rating == 1:
            interval = max(interval + 1, round(interval * 1.2))
            ease = max(1.3, ease - 0.15)
        elif rating == 2:
            interval = max(interval + 1, round(interval * ease))
        else:
            interval = max(interval + 2, round(interval * ease * 1.3))
            ease = min(3.0, ease + 0.1)
        reps += 1
    rec.update(ease=round(ease, 2), reps=reps, interval=int(interval), due=plus_days(today(), int(interval)),
               last=today(), seen=True)


def snapshot(rec):
    return {k: rec.get(k) for k in ("ease", "reps", "interval", "due", "last", "lapses", "seen")}


def restore(rec, snap):
    for k, v in snap.items():
        if v is None:
            rec.pop(k, None)
        else:
            rec[k] = v


# ----------------------------------------------------------------------------- state for the UI
def drill_status(rec, level, p):
    if not rec or not rec.get("seen"):
        return "skipped" if level in p["skipped"] else "new"
    if rec.get("due", "9999") <= today():
        return "due"
    if rec.get("interval", 0) >= MASTERED_DAYS:
        return "mastered"
    return "learning"


def unlocked_levels(p):
    out = set(p["skipped"])
    for d in DRILLS:
        if p["drills"].get(d["id"], {}).get("solved_ever"):
            out.add(d["level"])
    return out


def streak(p):
    days = {d for d, l in p["log"].items()
            if l.get("drill_reviews", 0) + l.get("new_drills", 0) + l.get("card_reviews", 0) + l.get("new_cards", 0) > 0}
    cur = today()
    if cur not in days:
        cur = plus_days(cur, -1)
    n = 0
    while cur in days:
        n += 1
        cur = plus_days(cur, -1)
    return n


def build_state():
    p = PROGRESS
    t = today()
    log = day_log(p)
    s = p["settings"]
    drills = []
    for d in DRILLS:
        rec = p["drills"].get(d["id"], {})
        drills.append(dict(id=d["id"], level=d["level"], title=d["title"], kind=d["kind"],
                           status=drill_status(rec, d["level"], p), due=rec.get("due"),
                           interval=rec.get("interval", 0), solved_ever=bool(rec.get("solved_ever"))))
    due_drills = sorted((d for d in drills if d["status"] == "due"), key=lambda d: (d["due"], d["id"]))
    review_room = max(0, s["max_drill_reviews"] - log["drill_reviews"])
    new_room = max(0, s["new_drills_per_day"] + log["bonus_new"] - log["new_drills"])
    new_drills = [d["id"] for d in drills if d["status"] == "new"]
    unlocked = unlocked_levels(p)
    cards_due, cards_new = [], []
    for c in CARDS:
        rec = p["cards"].get(c["id"])
        if rec and rec.get("seen"):
            if rec["due"] <= t:
                cards_due.append(c["id"])
        elif c["level"] in unlocked:
            cards_new.append(c["id"])
    card_new_room = max(0, s["new_cards_per_day"] - log["new_cards"])
    levels = []
    for lv in LEVELS:
        mine = [d for d in drills if d["level"] == lv["id"]]
        levels.append(dict(id=lv["id"], name=lv["name"], focus=lv["focus"], total=len(mine),
                           solved=sum(1 for d in mine if d["solved_ever"]),
                           mastered=sum(1 for d in mine if d["status"] == "mastered"),
                           skipped=lv["id"] in p["skipped"], lesson_read=lv["id"] in p["lessons_read"],
                           cards=sum(1 for c in CARDS if c["level"] == lv["id"])))
    card_recs = [r for r in p["cards"].values() if r.get("seen")]
    return dict(
        today=t, settings=s, levels=levels, drills=drills,
        queue=dict(cards=(cards_due[:60] + cards_new[:card_new_room]),
                   drills_due=[d["id"] for d in due_drills[:review_room]],
                   drills_new=new_drills[:new_room]),
        stats=dict(streak=streak(p), drills_total=len(DRILLS),
                   drills_solved=sum(1 for d in drills if d["solved_ever"]),
                   drills_mastered=sum(1 for d in drills if d["status"] == "mastered"),
                   drills_due_total=len(due_drills), new_left=len(new_drills),
                   cards_total=len(CARDS), cards_seen=len(card_recs),
                   cards_mature=sum(1 for r in card_recs if r.get("interval", 0) >= MASTERED_DAYS),
                   cards_due=len(cards_due), cards_new_available=len(cards_new),
                   done_today=dict(log)),
        databases=engine.list_databases())


# ----------------------------------------------------------------------------- helpers
def clean(v):
    if isinstance(v, float) and not math.isfinite(v):
        return str(v)
    if isinstance(v, bytes):
        return "x'" + v.hex() + "'"
    return v


def pack(res, limit=DISPLAY_ROWS):
    return dict(columns=res["columns"], rows=[[clean(v) for v in r] for r in res["rows"][:limit]],
                total=len(res["rows"]), ms=res.get("ms", 0), message=res.get("message"))


def read_md(folder, name):
    files = sorted(f for f in os.listdir(folder) if f.lower().endswith(".md")) if os.path.isdir(folder) else []
    if name not in files:
        raise KeyError(name)
    with open(os.path.join(folder, name), encoding="utf-8") as f:
        return f.read()


def md_title(folder, name):
    try:
        for line in read_md(folder, name).splitlines():
            if line.startswith("# "):
                return line[2:].strip()
    except KeyError:
        pass
    return name


def schema_for(dbname):
    con = engine.open_sandbox(engine.db_path_for(dbname))
    try:
        tables = []
        for name, kind in con.execute("SELECT name, type FROM sqlite_master WHERE type IN ('table','view') "
                                      "AND name NOT LIKE 'sqlite_%' ORDER BY type, name").fetchall():
            q = '"' + name.replace('"', '""') + '"'
            fks = {r[3]: f"{r[2]}.{r[4]}" for r in con.execute(f"PRAGMA foreign_key_list({q})").fetchall()}
            cols = [dict(name=r[1], type=r[2] or "", pk=bool(r[5]), fk=fks.get(r[1]))
                    for r in con.execute(f"PRAGMA table_info({q})").fetchall()]
            n = con.execute(f"SELECT COUNT(*) FROM {q}").fetchone()[0]
            tables.append(dict(name=name, kind=kind, rows=n, columns=cols))
        return tables
    finally:
        con.close()


def drill_payload(d):
    rec = PROGRESS["drills"].get(d["id"], {})
    out = dict(id=d["id"], level=d["level"], title=d["title"], prompt=d["prompt"], kind=d["kind"],
               ordered=d["ordered"], status=drill_status(rec, d["level"], PROGRESS), due=rec.get("due"),
               interval=rec.get("interval", 0), is_new=not rec.get("seen"))
    if d["kind"] == "plan":
        out["plan_query"] = d["plan_query"]
    else:
        exp = engine.expected_for(d)
        out["expected"] = pack(exp, 8)
        if d["kind"] == "script":
            out["verify"] = d["verify"]
    return out


# ----------------------------------------------------------------------------- actions
def act_check(body):
    d = DRILL[body["id"]]
    sql = str(body.get("sql", ""))
    p = PROGRESS
    rec = p["drills"].setdefault(d["id"], {})
    day = day_state(rec)
    log = day_log(p)
    try:
        res = engine.check(d, sql)
    except engine.SqlError as e:
        day["wrong"] += 1
        log["wrong"] += 1
        save_progress(p)
        return dict(correct=False, error=str(e), feedback=[], attempts=day["wrong"])
    out = dict(correct=res["correct"], feedback=res["feedback"], result=pack(res["result"]))
    if not res["correct"]:
        day["wrong"] += 1
        log["wrong"] += 1
        out["attempts"] = day["wrong"]
        save_progress(p)
        return out
    out.update(solution=d["solution"], explain=d["explain"])
    if day["revealed"]:
        out["note"] = ("Correct, but you had already seen the solution, so this does not count as recall. "
                       "The drill comes back tomorrow for a clean attempt.")
    elif day["solved"]:
        out["note"] = "Correct again. Already counted today; the schedule is unchanged."
    else:
        was_new = not rec.get("seen")
        rating = 1 if (day["hint"] or day["wrong"] >= 2) else 2
        rec["prev"] = snapshot(rec)
        schedule(rec, rating, "drill")
        rec["solved_ever"] = True
        day["solved"] = True
        log["new_drills" if was_new else "drill_reviews"] += 1
        out.update(rating=rating, can_rate=True)
    out.update(interval=rec.get("interval", 0), due=rec.get("due"))
    save_progress(p)
    return out


def act_rate(body):
    p = PROGRESS
    rating = int(body["rating"])
    if body.get("type") == "card":
        c = CARD[body["id"]]
        rec = p["cards"].setdefault(c["id"], {})
        log = day_log(p)
        if rec.get("last") != today():
            log["card_reviews" if rec.get("seen") else "new_cards"] += 1
        schedule(rec, rating, "card")
        save_progress(p)
        return dict(interval=rec["interval"], due=rec["due"])
    d = DRILL[body["id"]]
    rec = p["drills"].setdefault(d["id"], {})
    day = day_state(rec)
    if not day["solved"] or day["revealed"] or "prev" not in rec:
        return dict(interval=rec.get("interval", 0), due=rec.get("due"))
    restore(rec, rec["prev"])
    schedule(rec, max(1, min(3, rating)), "drill")
    save_progress(p)
    return dict(interval=rec["interval"], due=rec["due"], rating=rating)


def act_hint(body):
    d = DRILL[body["id"]]
    rec = PROGRESS["drills"].setdefault(d["id"], {})
    day_state(rec)["hint"] = True
    save_progress(PROGRESS)
    return dict(hint=d["hint"])


def act_reveal(body):
    d = DRILL[body["id"]]
    p = PROGRESS
    rec = p["drills"].setdefault(d["id"], {})
    day = day_state(rec)
    if not day["solved"] and not day["revealed"]:
        was_new = not rec.get("seen")
        schedule(rec, 0, "drill")
        day_log(p)["new_drills" if was_new else "drill_reviews"] += 1
    day["revealed"] = True
    save_progress(p)
    return dict(solution=d["solution"], explain=d["explain"], due=rec.get("due"))


def act_run(body):
    path = engine.db_path_for(body.get("db"))
    con = engine.open_sandbox(path)
    try:
        return pack(engine.run_sql(con, str(body.get("sql", ""))))
    except engine.SqlError as e:
        return dict(error=str(e))
    finally:
        con.close()


def act_skip(body):
    lv = int(body["level"])
    if lv not in {l["id"] for l in LEVELS}:
        raise KeyError(lv)
    s = set(PROGRESS["skipped"])
    (s.add if body.get("skip", True) else s.discard)(lv)
    PROGRESS["skipped"] = sorted(s)
    save_progress(PROGRESS)
    return build_state()


def act_more(body):
    day_log(PROGRESS)["bonus_new"] += max(1, min(10, int(body.get("n", 3))))
    save_progress(PROGRESS)
    return build_state()


def act_settings(body):
    for k in DEFAULT_SETTINGS:
        if k in body:
            PROGRESS["settings"][k] = max(0, min(50, int(body[k])))
    save_progress(PROGRESS)
    return build_state()


def act_lesson_read(body):
    lv = int(body["level"])
    if lv not in PROGRESS["lessons_read"]:
        PROGRESS["lessons_read"] = sorted(set(PROGRESS["lessons_read"]) | {lv})
        save_progress(PROGRESS)
    return dict(ok=True)


POST = {"/api/check": act_check, "/api/rate": act_rate, "/api/hint": act_hint, "/api/reveal": act_reveal,
        "/api/run": act_run, "/api/skip": act_skip, "/api/more": act_more, "/api/settings": act_settings,
        "/api/lesson_read": act_lesson_read}


def do_get(path, q):
    if path == "/api/state":
        return build_state()
    if path == "/api/drill":
        return drill_payload(DRILL[q["id"][0]])
    if path == "/api/cards":
        ids = q.get("ids", [""])[0].split(",") if q.get("ids") else [c["id"] for c in CARDS]
        unlocked = unlocked_levels(PROGRESS)
        out = []
        for i in ids:
            c = CARD[i]
            rec = PROGRESS["cards"].get(i, {})
            out.append(dict(c, is_new=not rec.get("seen"), due=rec.get("due"), interval=rec.get("interval", 0),
                            unlocked=c["level"] in unlocked))
        return out
    if path == "/api/schema":
        return schema_for(q.get("db", [None])[0])
    if path == "/api/lesson":
        lv = next(l for l in LEVELS if l["id"] == int(q["level"][0]))
        return dict(level=lv["id"], name=lv["name"], markdown=read_md(LESSON_DIR, lv["lesson"]))
    if path == "/api/projects":
        files = sorted(f for f in os.listdir(PROJECT_DIR) if f.lower().endswith(".md")) if os.path.isdir(PROJECT_DIR) else []
        return [dict(file=f, title=md_title(PROJECT_DIR, f)) for f in files]
    if path == "/api/project":
        return dict(markdown=read_md(PROJECT_DIR, q["file"][0]))
    raise KeyError(path)


# ----------------------------------------------------------------------------- HTTP
class Handler(BaseHTTPRequestHandler):
    server_version = "SQLDojo/1.0"
    allowed_hosts = set()

    def log_message(self, fmt, *args):
        pass

    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        data = body if isinstance(body, bytes) else json.dumps(body).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(data)

    def _local_only(self):
        """Refuse anything that is not this machine's own browser tab talking to this server."""
        if self.headers.get("Host", "") not in self.allowed_hosts:
            return False
        origin = self.headers.get("Origin")
        return origin is None or origin in {"http://" + h for h in self.allowed_hosts}

    def do_GET(self):
        if not self._local_only():
            return self._send(403, dict(error="forbidden"))
        u = urlparse(self.path)
        if u.path in ("/", "/index.html"):
            with open(os.path.join(APP_DIR, "index.html"), "rb") as f:
                return self._send(200, f.read(), "text/html; charset=utf-8")
        if u.path == "/favicon.ico":
            return self._send(204, b"", "image/x-icon")
        try:
            with lock:
                out = do_get(u.path, parse_qs(u.query))
            self._send(200, out)
        except (KeyError, StopIteration, ValueError, IndexError):
            self._send(404, dict(error="not found"))
        except Exception as e:  # noqa
            self._send(500, dict(error=f"{type(e).__name__}: {e}"))

    def do_POST(self):
        if not self._local_only() or "application/json" not in self.headers.get("Content-Type", ""):
            return self._send(403, dict(error="forbidden"))
        u = urlparse(self.path)
        fn = POST.get(u.path)
        if not fn:
            return self._send(404, dict(error="not found"))
        try:
            n = int(self.headers.get("Content-Length", "0"))
            if n > 2_000_000:
                return self._send(413, dict(error="too large"))
            body = json.loads(self.rfile.read(n) or b"{}")
            if u.path == "/api/run":  # long queries must not block the other requests
                out = fn(body)
            else:
                with lock:
                    out = fn(body)
            self._send(200, out)
        except (KeyError, ValueError, TypeError):
            self._send(400, dict(error="bad request"))
        except Exception as e:  # noqa
            self._send(500, dict(error=f"{type(e).__name__}: {e}"))


def main():
    if not os.path.exists(engine.DB_PATH):
        print("Practice database not found - building it ...")
        import build_db
        build_db.main()
    httpd = None
    for port in range(8765, 8785):
        try:
            httpd = ThreadingHTTPServer(("127.0.0.1", port), Handler)
            break
        except OSError:
            continue
    if httpd is None:
        print("No free port between 8765 and 8784.")
        sys.exit(1)
    Handler.allowed_hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
    url = f"http://127.0.0.1:{port}/"
    print(f"SQL Dojo is running at {url}")
    print("Keep this window open while you practise. Press Ctrl+C here to stop.")
    if "--no-browser" not in sys.argv:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped. Your progress is saved in data/progress.json.")


if __name__ == "__main__":
    main()
