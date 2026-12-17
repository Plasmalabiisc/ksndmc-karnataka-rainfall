# KSNDMC Karnataka rainfall (district-wise, daily)

A GitHub Actions job runs every day at 09:30 IST. It downloads KSNDMC's 24-hour rain-gauge rainfall for all Karnataka districts and commits it here.

Output: one CSV per district per month

    data/<district>/ksndmc_<district>_<YYYY>_<MM>.csv

Columns: `date, gauge_id, station, taluk, district, rain_mm`. The same columns as the Bengaluru collector, without `ward_no`.

Run locally: `python collect_ksndmc_karnataka.py`. Check the filing logic: `python collect_ksndmc_karnataka.py --selftest`.
