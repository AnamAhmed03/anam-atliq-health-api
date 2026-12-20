"""Generate the appointments table for the AtliQ Health API.

The project ships 1,000 appointments. Run this to make a bigger table,
for example to test how fast the reports are with a million rows:

    python scripts/make_data.py --rows 1000000

All data is synthetic. Company names are fictional.
"""
import argparse
import csv
import datetime as dt
import pathlib
import random
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from config import DATA, PEOPLE, RECORDS, THINGS


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rows", type=int, default=1000)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--start", default="2026-10-01")
    ap.add_argument("--end", default="2026-12-10")
    args = ap.parse_args()

    people = list(csv.DictReader(open(DATA / PEOPLE["csv"], encoding="utf-8")))
    things = list(csv.DictReader(open(DATA / THINGS["csv"], encoding="utf-8")))

    rnd = random.Random(args.seed)
    popularity = [1 / (i + 1) ** 0.8 for i in range(len(things))]
    rnd.shuffle(popularity)
    start = dt.date.fromisoformat(args.start)
    days = (dt.date.fromisoformat(args.end) - start).days + 1

    rows = []
    for _ in range(args.rows):
        person = rnd.choice(people)
        thing = rnd.choices(things, popularity)[0]
        date = start + dt.timedelta(days=rnd.randrange(days))
        status = rnd.choices(RECORDS["statuses"], RECORDS["status_weights"])[0]
        rows.append({
            RECORDS["key"]: None,
            RECORDS["person"]: person[PEOPLE["key"]],
            RECORDS["thing"]: thing[THINGS["key"]],
            RECORDS["date"]: date.isoformat(),
            RECORDS["amount"]: int(thing["fee"]),
            RECORDS["status"]: status,
        })
    rows.sort(key=lambda r: r[RECORDS["date"]])
    for i, row in enumerate(rows):
        row[RECORDS["key"]] = f'{RECORDS["id_prefix"]}{10001 + i}'

    out = DATA / RECORDS["csv"]
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"Wrote {len(rows):,} rows to {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
