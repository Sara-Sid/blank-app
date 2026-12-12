"""
load_openf1.py - ETL from the OpenF1 API into your Supabase tables.

  Extract    race sessions, tyre stints and laps from https://api.openf1.org
  Transform  drop unusable rows, standardize compound names, de-duplicate on the
             table keys, and keep only the columns your tables actually have
  Load       upsert (insert or update) on the keys, so re-running never duplicates rows

Usage, in the Codespace terminal (the secret key stays in your terminal, never in the repo):

  export SUPABASE_SERVICE_KEY="sb_secret_..."     # Project Settings > API Keys > secret key
  python load_openf1.py 2023 --limit 2            # quick test: first 2 races of 2023
  python load_openf1.py 2023                      # every 2023 race
  python load_openf1.py 2023 2024 2025            # several seasons (OpenF1 starts in 2023)
"""
import argparse
import os
import pathlib
import sys
import time
import tomllib

import requests
from supabase import create_client

API = "https://api.openf1.org/v1"
STINT_TABLE, LAP_TABLE = "F1 Stint", "F1 Laps"
STINT_KEY = "session_key,driver_number,stint_number"
LAP_KEY = "session_key,driver_number,lap_number"
COMPOUNDS = {"SOFT", "MEDIUM", "HARD", "INTERMEDIATE", "WET"}
DEFAULT_STINT_COLS = {"meeting_key", "session_key", "driver_number", "stint_number", "compound", "lap_start",
                      "lap_end", "tyre_age_at_start"}
DEFAULT_LAP_COLS = {"meeting_key", "session_key", "driver_number", "lap_number", "date_start", "lap_duration",
                    "is_pit_out_lap", "duration_sector_1", "duration_sector_2", "duration_sector_3",
                    "i1_speed", "i2_speed", "st_speed"}


# ---------- extract ----------
def get(endpoint, **params):
    for attempt in range(6):
        r = requests.get(f"{API}/{endpoint}", params=params, timeout=90)
        if r.status_code == 404:  # OpenF1 answers 404 when a query has no rows
            return []
        if r.status_code in (429, 500, 502, 503):
            time.sleep(2 * (attempt + 1))
            continue
        r.raise_for_status()
        time.sleep(0.4)  # stay well under the API rate limit
        return r.json()
    raise RuntimeError(f"OpenF1 kept failing for {endpoint} {params}")


# ---------- transform ----------
def clean_stints(rows, allowed):
    out = {}
    for r in rows:
        if any(r.get(k) is None for k in ("session_key", "driver_number", "stint_number", "lap_start", "lap_end")):
            continue  # a stint with no key or no lap range can't be used
        comp = str(r.get("compound") or "").upper()
        if comp not in COMPOUNDS:
            continue  # drops UNKNOWN / missing compounds
        rec = {k: v for k, v in r.items() if k in allowed}
        rec["compound"] = comp
        rec["tyre_age_at_start"] = r.get("tyre_age_at_start") or 0
        out[(r["session_key"], r["driver_number"], r["stint_number"])] = rec
    return list(out.values())


def clean_laps(rows, allowed):
    out = {}
    for r in rows:
        if any(r.get(k) is None for k in ("session_key", "driver_number", "lap_number")):
            continue
        rec = {k: v for k, v in r.items() if k in allowed}
        sectors = [r.get(f"duration_sector_{i}") for i in (1, 2, 3)]
        if "lap_duration" in allowed and rec.get("lap_duration") is None and all(s is not None for s in sectors):
            rec["lap_duration"] = round(sum(sectors), 3)  # derive a missing lap time from its sectors
        out[(r["session_key"], r["driver_number"], r["lap_number"])] = rec
    return list(out.values())


# ---------- load ----------
def table_columns(sb, table, fallback):
    try:
        rows = sb.table(table).select("*").limit(1).execute().data
        return set(rows[0]) if rows else fallback
    except Exception as e:  # noqa: BLE001
        sys.exit(f"Can't read table '{table}': {e}")


def upsert(sb, table, rows, key, batch=500):
    for i in range(0, len(rows), batch):
        try:
            sb.table(table).upsert(rows[i:i + batch], on_conflict=key).execute()
        except Exception as e:  # noqa: BLE001
            cols = key.replace(",", ", ")
            sys.exit(
                f"Upsert into '{table}' failed: {e}\n"
                f"If this mentions a missing unique constraint, run this once in the Supabase SQL Editor:\n"
                f'  alter table "{table}" add constraint {table.lower().replace(" ", "_")}_uq unique ({cols});'
            )


def supabase_url():
    if os.environ.get("SUPABASE_URL"):
        return os.environ["SUPABASE_URL"]
    p = pathlib.Path(".streamlit/secrets.toml")
    if p.exists():
        return tomllib.loads(p.read_text()).get("SUPABASE_URL")
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("years", nargs="+", type=int)
    ap.add_argument("--limit", type=int, help="only load the first N races of each year (for testing)")
    args = ap.parse_args()

    url, key = supabase_url(), os.environ.get("SUPABASE_SERVICE_KEY")
    if not url or not key:
        sys.exit("Set SUPABASE_SERVICE_KEY (and SUPABASE_URL, or keep it in .streamlit/secrets.toml).")
    sb = create_client(url, key)
    stint_cols = table_columns(sb, STINT_TABLE, DEFAULT_STINT_COLS)
    lap_cols = table_columns(sb, LAP_TABLE, DEFAULT_LAP_COLS)

    total_stints = total_laps = 0
    for year in args.years:
        sessions = get("sessions", year=year, session_name="Race")
        sessions.sort(key=lambda s: s["date_start"])
        if args.limit:
            sessions = sessions[:args.limit]
        print(f"{year}: {len(sessions)} race sessions")
        for s in sessions:
            sk = s["session_key"]
            stints = clean_stints(get("stints", session_key=sk), stint_cols)
            laps = clean_laps(get("laps", session_key=sk), lap_cols)
            upsert(sb, STINT_TABLE, stints, STINT_KEY)
            upsert(sb, LAP_TABLE, laps, LAP_KEY)
            total_stints += len(stints)
            total_laps += len(laps)
            print(f"  {s.get('country_name', '?')} {s.get('circuit_short_name', '')} "
                  f"(session {sk}): {len(stints)} stints, {len(laps)} laps")
    print(f"Done. Upserted {total_stints} stints and {total_laps} laps.")


if __name__ == "__main__":
    main()