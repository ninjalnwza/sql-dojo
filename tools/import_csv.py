"""Load CSV files into data/mydata.db so you can query your own data in the Playground.

Usage:
    python tools/import_csv.py file1.csv [file2.csv ...] [--replace]

Each file becomes one table named after the file. Column types are guessed
(INTEGER, REAL or TEXT). Empty cells become NULL. Pick "mydata.db" in the
Playground's database list afterwards.
"""
import csv
import os
import re
import sqlite3
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "mydata.db")


def ident(name):
    name = re.sub(r"\W+", "_", name.strip()).strip("_").lower()
    if not name:
        name = "col"
    return "c_" + name if name[0].isdigit() else name


def guess(values):
    kind = "INTEGER"
    for v in values:
        if v is None:
            continue
        if kind == "INTEGER":
            try:
                int(v)
                continue
            except ValueError:
                kind = "REAL"
        if kind == "REAL":
            try:
                float(v)
                continue
            except ValueError:
                return "TEXT"
    return kind


def convert(v, kind):
    if v is None:
        return None
    return int(v) if kind == "INTEGER" else float(v) if kind == "REAL" else v


def load(con, path, replace):
    table = ident(os.path.splitext(os.path.basename(path))[0])
    with open(path, newline="", encoding="utf-8-sig") as f:
        sample = f.read(65536)
        f.seek(0)
        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
        except csv.Error:
            dialect = csv.excel
        rows = list(csv.reader(f, dialect))
    if not rows:
        print(f"{path}: empty file, skipped")
        return
    header, seen = [], set()
    for h in rows[0]:
        c = ident(h)
        while c in seen:
            c += "_2"
        seen.add(c)
        header.append(c)
    n = len(header)
    body = [[(c.strip() if c.strip() != "" else None) for c in (r + [""] * n)[:n]] for r in rows[1:] if any(x.strip() for x in r)]
    kinds = [guess([r[i] for r in body]) for i in range(n)]
    exists = con.execute("SELECT 1 FROM sqlite_master WHERE name = ?", (table,)).fetchone()
    if exists and not replace:
        print(f"{table}: already exists. Add --replace to overwrite it.")
        return
    con.execute(f'DROP TABLE IF EXISTS "{table}"')
    con.execute(f'CREATE TABLE "{table}" (' + ", ".join(f'"{c}" {k}' for c, k in zip(header, kinds)) + ")")
    con.executemany(f'INSERT INTO "{table}" VALUES (' + ",".join("?" * n) + ")",
                    [[convert(v, k) for v, k in zip(r, kinds)] for r in body])
    print(f"{table}: {len(body):,} rows, columns: " + ", ".join(f"{c} {k.lower()}" for c, k in zip(header, kinds)))


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        print(__doc__)
        sys.exit(1)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    con = sqlite3.connect(OUT)
    try:
        for path in args:
            if not os.path.isfile(path):
                print(f"{path}: not found")
                continue
            load(con, path, "--replace" in sys.argv)
        con.commit()
    finally:
        con.close()
    print("Database:", OUT)


if __name__ == "__main__":
    main()
