"""Sandboxed SQL execution and result comparison.

Every run gets a fresh in-memory copy of the practice database, so nothing a learner
types (DROP, DELETE, UPDATE ...) can damage the file on disk.
"""
import itertools
import math
import os
import pathlib
import re
import sqlite3
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT, "data")
DB_PATH = os.path.join(DATA_DIR, "practice.db")

TIME_LIMIT_S = 8.0
MAX_ROWS = 100_000
SAFE_PRAGMAS = {"table_info", "table_xinfo", "table_list", "index_list", "index_info", "index_xinfo",
                "foreign_key_list", "foreign_keys", "reverse_unordered_selects", "case_sensitive_like"}


class SqlError(Exception):
    pass


# ----------------------------------------------------------------------------- sandbox
_image_lock = threading.Lock()
_images = {}  # path -> (mtime, bytes)


def _image(path):
    mtime = os.path.getmtime(path)
    with _image_lock:
        hit = _images.get(path)
        if hit and hit[0] == mtime:
            return hit[1]
        src = sqlite3.connect(pathlib.Path(path).as_uri() + "?mode=ro", uri=True)
        try:
            data = src.serialize()
        finally:
            src.close()
        _images[path] = (mtime, data)
        return data


def _authorizer(action, arg1, arg2, dbname, source):
    if action in (sqlite3.SQLITE_ATTACH, sqlite3.SQLITE_DETACH):
        return sqlite3.SQLITE_DENY
    if action == sqlite3.SQLITE_PRAGMA and (arg1 or "").lower() not in SAFE_PRAGMAS:
        return sqlite3.SQLITE_DENY
    if action == sqlite3.SQLITE_FUNCTION and (arg2 or "").lower() == "load_extension":
        return sqlite3.SQLITE_DENY
    return sqlite3.SQLITE_OK


def open_sandbox(path=None, reverse_unordered=False):
    """A private in-memory copy of the database with a time limit and no file access."""
    con = sqlite3.connect(":memory:", check_same_thread=False)
    con.deserialize(_image(path or DB_PATH))
    if reverse_unordered:
        con.execute("PRAGMA reverse_unordered_selects = ON")
    deadline = time.monotonic() + TIME_LIMIT_S
    con.set_progress_handler(lambda: 1 if time.monotonic() > deadline else 0, 20000)
    con.set_authorizer(_authorizer)
    return con


def list_databases():
    names = []
    if os.path.isdir(DATA_DIR):
        for f in sorted(os.listdir(DATA_DIR)):
            if f.lower().endswith(".db"):
                names.append(f)
    return names


def db_path_for(name):
    if not name or name not in list_databases():
        return DB_PATH
    return os.path.join(DATA_DIR, name)


# ----------------------------------------------------------------------------- running SQL
_COMMENTS = re.compile(r"--[^\n]*|/\*.*?\*/", re.S)


def split_statements(sql):
    out, buf = [], ""
    for ch in sql:
        buf += ch
        if ch == ";" and sqlite3.complete_statement(buf):
            out.append(buf)
            buf = ""
    if _COMMENTS.sub("", buf).strip():
        out.append(buf)
    return [s for s in out if _COMMENTS.sub("", s).strip(" \t\r\n;")]


def run_sql(con, sql):
    """Run one or more statements. Returns the last result set (if any)."""
    stmts = split_statements(sql)
    if not stmts:
        raise SqlError("Nothing to run. Type a query first.")
    result = None
    start = time.monotonic()
    before = con.total_changes
    try:
        for stmt in stmts:
            cur = con.execute(stmt)
            if cur.description is not None:
                rows = cur.fetchmany(MAX_ROWS + 1)
                if len(rows) > MAX_ROWS:
                    raise SqlError(f"The result has more than {MAX_ROWS:,} rows. A join condition is probably missing.")
                result = dict(columns=[d[0] for d in cur.description], rows=rows)
    except sqlite3.OperationalError as e:
        if "interrupted" in str(e):
            raise SqlError(f"Stopped after {TIME_LIMIT_S:.0f} seconds. The query is doing far too much work; "
                           "check for a missing join condition.") from None
        raise SqlError(str(e)) from None
    except sqlite3.DatabaseError as e:
        msg = str(e)
        if "not authorized" in msg or "authorization denied" in msg:
            msg = "That statement is not allowed in the sandbox (ATTACH, DETACH and most PRAGMAs are blocked)."
        raise SqlError(msg) from None
    except sqlite3.Warning as e:
        raise SqlError(str(e)) from None
    ms = int((time.monotonic() - start) * 1000)
    if result is None:
        changed = con.total_changes - before
        return dict(columns=[], rows=[], ms=ms, statements=len(stmts),
                    message=f"Done. {len(stmts)} statement(s) ran, {changed} row(s) changed. "
                            "The sandbox is reset on every run, so nothing is saved.")
    result.update(ms=ms, statements=len(stmts), message=None)
    return result


# ----------------------------------------------------------------------------- comparing results
_NUM = re.compile(r"^\s*[-+]?(\d+\.?\d*|\.\d+)([eE][-+]?\d+)?\s*$")


def _norm(v):
    if v is None:
        return None
    if isinstance(v, bool):
        return float(v)
    if isinstance(v, (int, float)):
        return float(v)
    if isinstance(v, bytes):
        return v.hex()
    s = str(v)
    if _NUM.match(s):
        try:
            return float(s)
        except ValueError:
            return s
    return s


def _eq(a, b):
    if a is None or b is None:
        return a is None and b is None
    if isinstance(a, float) and isinstance(b, float):
        return math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-6)
    return a == b


def _key(row):
    out = []
    for v in row:
        if v is None:
            out.append((0, 0.0, ""))
        elif isinstance(v, float):
            out.append((1, round(v, 6), ""))
        else:
            out.append((2, 0.0, v))
    return tuple(out)


def _rows_equal(a, b):
    return len(a) == len(b) and all(len(x) == len(y) and all(_eq(p, q) for p, q in zip(x, y)) for x, y in zip(a, b))


def _fmt(row):
    def one(v):
        if v is None:
            return "NULL"
        if isinstance(v, float) and v.is_integer() and abs(v) < 1e15:
            return str(int(v))
        return str(v)
    return "(" + ", ".join(one(v) for v in row) + ")"


def compare(exp, got, ordered):
    """Returns (correct, [feedback lines])."""
    ecols, gcols = exp["columns"], got["columns"]
    if not gcols:
        return False, ["Your SQL ran but returned no result set. This drill expects a SELECT."]
    if len(ecols) != len(gcols):
        return False, [f"Your result has {len(gcols)} column(s); expected {len(ecols)}: {', '.join(ecols)}."]
    e = [tuple(_norm(v) for v in r) for r in exp["rows"]]
    g = [tuple(_norm(v) for v in r) for r in got["rows"]]
    es, gs = sorted(e, key=_key), sorted(g, key=_key)
    same_set = _rows_equal(es, gs)
    if same_set:
        if not ordered or _rows_equal(e, g):
            return True, []
        return False, ["Right rows, wrong order. Check ORDER BY, including the tie-breaker."]
    fb = []
    if len(e) != len(g):
        fb.append(f"Your result has {len(g):,} row(s); expected {len(e):,}.")
        if len(g) > len(e):
            fb.append("Too many rows usually means a missing filter, or a join that duplicates rows.")
        else:
            fb.append("Too few rows usually means a filter that is too strict, an inner join dropping unmatched rows, "
                      "or NULLs silently failing a comparison.")
        if set(gs) >= set(es) and len(set(gs)) == len(set(es)):
            fb.append("Every expected row is present, but some rows are repeated.")
        return False, fb
    n = len(ecols)
    if 1 < n <= 6:
        for perm in itertools.permutations(range(n)):
            if perm == tuple(range(n)):
                continue
            if _rows_equal(es, sorted([tuple(r[i] for i in perm) for r in g], key=_key)):
                return False, [f"Right data, but the columns are in a different order. Expected: {', '.join(ecols)}."]
    bad = []
    for i in range(n):
        ce = sorted((r[i] for r in e), key=lambda v: _key((v,)))
        cg = sorted((r[i] for r in g), key=lambda v: _key((v,)))
        if not all(_eq(p, q) for p, q in zip(ce, cg)):
            close = all((p is None and q is None) or (isinstance(p, float) and isinstance(q, float) and abs(p - q) < 0.6)
                        for p, q in zip(ce, cg))
            bad.append((i, close))
    if bad:
        for i, close in bad:
            line = f"Column {i + 1} ({ecols[i]}) does not match."
            if close:
                line += " The values are close: check rounding, or integer division."
            fb.append(line)
    else:
        fb.append("Each column has the right values, but they are combined into the wrong rows.")
    for x, y in zip(es, gs):
        if not (len(x) == len(y) and all(_eq(p, q) for p, q in zip(x, y))):
            fb.append(f"First difference after sorting both results: expected {_fmt(x)}, yours {_fmt(y)}.")
            break
    return False, fb


# ----------------------------------------------------------------------------- grading drills
_expected = {}
_expected_lock = threading.Lock()


def expected_for(drill):
    """Reference result for a drill (cached until the database file changes)."""
    stamp = os.path.getmtime(DB_PATH)
    with _expected_lock:
        hit = _expected.get(drill["id"])
        if hit and hit[0] == stamp:
            return hit[1]
    con = open_sandbox()
    try:
        if drill["kind"] == "query":
            res = run_sql(con, drill["solution"])
        elif drill["kind"] == "script":
            run_sql(con, drill["solution"])
            res = run_sql(con, drill["verify"])
        else:
            run_sql(con, drill["solution"])
            res = run_sql(con, "EXPLAIN QUERY PLAN " + drill["plan_query"])
    finally:
        con.close()
    with _expected_lock:
        _expected[drill["id"]] = (stamp, res)
    return res


def check(drill, sql):
    """Grade a learner's SQL. Returns dict(correct, feedback, result)."""
    con = open_sandbox()
    try:
        got = run_sql(con, sql)
        if drill["kind"] == "query":
            ok, fb = compare(expected_for(drill), got, drill["ordered"])
            return dict(correct=ok, feedback=fb, result=got)
        if drill["kind"] == "script":
            got = run_sql(con, drill["verify"])
            ok, fb = compare(expected_for(drill), got, True)
            if not ok:
                fb.insert(0, "After your statements, the check query does not return the expected result.")
            return dict(correct=ok, feedback=fb, result=got)
        plan = run_sql(con, "EXPLAIN QUERY PLAN " + drill["plan_query"])
        details = [str(r[3]) for r in plan["rows"]]
        ok = any(re.search(drill["plan_regex"], d) for d in details)
        fb = [] if ok else ["The plan after your statements is: " + " | ".join(details),
                            "It should SEARCH lot_steps using an index on the filtered column(s)."]
        return dict(correct=ok, feedback=fb, result=plan)
    finally:
        con.close()
