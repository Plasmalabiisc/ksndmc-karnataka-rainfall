# Daily collector for KSNDMC rain gauges across all Karnataka districts.
# Same source and columns as the Bengaluru collector (Dashboard_IISC_for_BWSSB/backend/collect_ksndmc_daily.py),
# without the BBMP ward mapping. Writes one CSV per district per month:
#   data/<district>/ksndmc_<district>_<YYYY>_<MM>.csv   (de-duplicated on gauge_id + date)
# Run once a day after ~09:30 IST:   python collect_ksndmc_karnataka.py
import csv, json, os, re, sys, urllib.request

URL = "https://ksndmc.org/en/DailyReport/getRainFallReport?drpVal={:02d}"
HEADERS = {"User-Agent": "Mozilla/5.0", "X-Requested-With": "XMLHttpRequest"}
HEADER = ["date", "gauge_id", "station", "taluk", "district", "rain_mm"]
OUT_DIR = "data"

def slug(s):
    return re.sub(r"[^a-z0-9]+", "_", str(s).strip().lower()).strip("_") or "unknown"

def fetch():
    rows = []
    for d in range(1, 41):          # same drpVal range as the Bengaluru collector, a little wider
        try:
            req = urllib.request.Request(URL.format(d), headers=HEADERS)
            data = json.loads(urllib.request.urlopen(req, timeout=60).read())
            if isinstance(data, str): data = json.loads(data)
        except Exception as e:
            print(f"drpVal {d:02d}: skipped ({e})"); continue
        for r in data or []:
            rows.append([str(r.get("RAINDATE", ""))[:10], r.get("RAINGAUGE"), r.get("HOBLINAME"),
                         r.get("TALUKNAME"), r.get("DISTRICT"), r.get("RAIN")])
    return rows

def save(rows, out_dir=OUT_DIR):
    """File each row by its own district and month; skip (gauge_id, date) pairs already in the file."""
    groups = {}
    for r in rows:
        date = r[0]
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date) or r[1] in (None, ""): continue
        d = slug(r[4]); groups.setdefault((d, date[:4], date[5:7]), []).append(r)
    added = 0
    for (d, yy, mm), grp in groups.items():
        path = os.path.join(out_dir, d, f"ksndmc_{d}_{yy}_{mm}.csv")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        seen = set()
        if os.path.exists(path):
            with open(path, newline="") as fh:
                seen = {(row[1], row[0]) for row in csv.reader(fh) if len(row) >= 2}
        fresh, batch = [], set()
        for r in grp:
            k = (str(r[1]), r[0])
            if k in seen or k in batch: continue
            batch.add(k); fresh.append(r)
        new_file = not os.path.exists(path)
        with open(path, "a", newline="") as fh:
            w = csv.writer(fh)
            if new_file: w.writerow(HEADER)
            w.writerows(fresh)
        added += len(fresh)
    return added, sorted({k[0] for k in groups})

def selftest():
    import tempfile
    t = tempfile.mkdtemp()
    rows = [["2026-12-16", "G1", "Hobli A", "Taluk", "BENGALURU URBAN", 2.5],
            ["2026-12-16", "G1", "Hobli A", "Taluk", "BENGALURU URBAN", 2.5],   # duplicate in batch
            ["2026-11-30", "G2", "Hobli B", "Taluk", "Mysuru", 0],
            ["", "G3", "x", "x", "Mysuru", 1]]                                   # no date: dropped
    assert save(rows, t)[0] == 2
    assert save(rows, t)[0] == 0                                                   # rerun adds nothing
    assert os.path.exists(os.path.join(t, "bengaluru_urban", "ksndmc_bengaluru_urban_2026_12.csv"))
    assert os.path.exists(os.path.join(t, "mysuru", "ksndmc_mysuru_2026_11.csv"))
    print("selftest ok")

if __name__ == "__main__":
    if "--selftest" in sys.argv: selftest(); sys.exit()
    rows = fetch()
    added, districts = save(rows)
    print(f"fetched rows: {len(rows)} | districts: {len(districts)} | new rows added: {added}")
    if not rows: sys.exit("no data fetched from KSNDMC")
