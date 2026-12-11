import re

import altair as alt
import numpy as np
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
from supabase import create_client

st.set_page_config(page_title="F1 Data Lab", page_icon="🏎️", layout="wide")

# ---------- palette (from the mood board) ----------
LIME, ORANGE, RASPBERRY, VIOLET, AMBER, ROSE, PLUM = (
    "#B8D62E", "#FF6B1A", "#E0368F", "#9B4DCA", "#F5B301", "#FF8FB1", "#C77DFF",
)
PALETTE = [LIME, ORANGE, RASPBERRY, VIOLET, AMBER, ROSE, PLUM, "#8FB339"]
TEXT = "#F7EAF3"

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Orbitron:wght@700;900&family=Inter:wght@400;600&display=swap');
.stApp{background:
  radial-gradient(circle at 12% 0%,#4a0f45 0%,transparent 40%),
  radial-gradient(circle at 100% 35%,rgba(255,107,26,.16),transparent 35%),
  linear-gradient(160deg,#1b0620,#2a0a2e 60%,#14061a);}
[data-testid="stSidebar"]{background:linear-gradient(180deg,#66023C,#2a0a2e);border-right:1px solid rgba(255,255,255,.08)}
h1,h2,h3{font-family:'Orbitron',sans-serif!important;letter-spacing:.02em}
h1{background:linear-gradient(90deg,#FF6B1A,#E0368F 60%,#B8D62E);-webkit-background-clip:text;-webkit-text-fill-color:transparent}
[data-testid="stMetric"]{background:linear-gradient(145deg,rgba(255,255,255,.09),rgba(255,255,255,.02));
  border:1px solid rgba(255,255,255,.1);border-left:4px solid #B8D62E;border-radius:16px;padding:14px 18px;
  box-shadow:0 10px 30px rgba(0,0,0,.35);transition:transform .2s,border-color .2s}
[data-testid="stMetric"]:hover{transform:translateY(-4px);border-left-color:#FF6B1A}
[data-testid="stMetricValue"]{font-family:'Orbitron',sans-serif;color:#B8D62E}
.stTabs [aria-selected="true"]{color:#B8D62E!important}
div[data-testid="stDataFrame"]{border-radius:14px;overflow:hidden;box-shadow:0 10px 30px rgba(0,0,0,.35)}
.podium{display:flex;align-items:flex-end;justify-content:center;gap:12px;margin:8px 0 18px}
.pod{flex:1;text-align:center;max-width:220px}
.pname{font-weight:600;margin-bottom:2px}
.ppts{opacity:.75;font-size:.85rem;margin-bottom:6px}
.pbar{border-radius:14px 14px 0 0;display:flex;align-items:center;justify-content:center;
  font:900 2.4rem Orbitron,sans-serif;color:#1b0620;box-shadow:0 12px 28px rgba(0,0,0,.4)}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)

HERO = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Orbitron:wght@900&family=Inter:wght@400;600&display=swap');
html,body{margin:0;background:transparent;font-family:Inter,sans-serif}
.hero{position:relative;overflow:hidden;height:290px;border-radius:24px;
 background:radial-gradient(circle at 82% 25%,rgba(255,107,26,.55),transparent 45%),
 radial-gradient(circle at 8% 95%,rgba(184,214,46,.25),transparent 40%),linear-gradient(120deg,#66023C,#2A0A2E 70%);
 box-shadow:0 20px 50px rgba(0,0,0,.45),inset 0 0 0 1px rgba(255,255,255,.08)}
.txt{position:absolute;left:36px;top:48px;z-index:3}
h1{margin:0 0 10px;font:900 50px/1.05 Orbitron,sans-serif;color:transparent;
 background:linear-gradient(90deg,#fff,#FFB38A 55%,#FF8FB1);-webkit-background-clip:text;background-clip:text}
p{color:#ecd9f0;margin:0;max-width:330px;line-height:1.5}
.road{position:absolute;left:0;right:0;bottom:0;height:46px;background:#14061a;border-top:3px solid #B8D62E;overflow:hidden}
.road::after{content:"";position:absolute;left:0;right:-120px;top:20px;height:4px;
 background:repeating-linear-gradient(90deg,#f5e9f2 0 50px,transparent 50px 120px);opacity:.7;animation:road .45s linear infinite}
@keyframes road{to{transform:translateX(-120px)}}
.speed{position:absolute;height:2px;left:42%;background:linear-gradient(90deg,transparent,#fff);opacity:.45;animation:zip .8s linear infinite}
@keyframes zip{from{transform:translateX(60px);opacity:0}30%{opacity:.5}to{transform:translateX(-160px);opacity:0}}
.car{position:absolute;right:16px;bottom:22px;width:560px;z-index:2;animation:bob .3s ease-in-out infinite alternate;
 filter:drop-shadow(0 8px 14px rgba(0,0,0,.45))}
@keyframes bob{to{transform:translateY(-2px)}}
.spin{transform-box:fill-box;transform-origin:center;animation:spin .35s linear infinite}
@keyframes spin{to{transform:rotate(360deg)}}
@media(max-width:760px){.car{opacity:.3}.txt h1{font-size:34px}}
@media(prefers-reduced-motion:reduce){*{animation:none!important}}
</style>
<div class="hero">
 <div class="txt"><h1>Every stint.<br>Every lap.</h1><p>How tyre choice, stint length and pit timing decide a race.</p></div>
 <div class="speed" style="top:110px;width:140px"></div>
 <div class="speed" style="top:150px;width:90px;animation-delay:.3s"></div>
 <div class="speed" style="top:185px;width:170px;animation-delay:.55s"></div>
 <svg class="car" viewBox="0 0 640 200" xmlns="http://www.w3.org/2000/svg">
  <defs><linearGradient id="red" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FF2A1F"/><stop offset="1" stop-color="#9E0A0A"/></linearGradient></defs>
  <ellipse cx="320" cy="177" rx="290" ry="8" fill="#000" opacity=".4"/>
  <rect x="36" y="44" width="8" height="46" rx="2" fill="#1b1b1b"/>
  <rect x="40" y="52" width="72" height="8" rx="3" fill="#E0368F"/>
  <rect x="44" y="64" width="64" height="7" rx="3" fill="#1b1b1b"/>
  <rect x="74" y="70" width="6" height="40" fill="#222"/>
  <path d="M70 140 L80 106 Q122 96 172 86 L206 70 Q234 66 252 82 L270 92 L336 92 Q372 94 406 104 L592 128 L598 140 Z" fill="url(#red)"/>
  <path d="M120 124 L430 124 L452 132 L120 134Z" fill="#B8D62E"/>
  <path d="M150 108 Q190 100 214 96" stroke="#fff" opacity=".35" fill="none" stroke-width="3"/>
  <path d="M262 92 Q300 60 346 90" fill="none" stroke="#1b1b1b" stroke-width="5" stroke-linecap="round"/>
  <circle cx="302" cy="82" r="11" fill="#FF6B1A"/><rect x="304" y="78" width="12" height="6" rx="2" fill="#111"/>
  <text x="128" y="106" font-family="Orbitron,sans-serif" font-weight="900" font-size="16" fill="#fff">F1</text>
  <rect x="540" y="142" width="84" height="7" rx="3" fill="#1b1b1b"/>
  <rect x="612" y="130" width="7" height="22" rx="2" fill="#E0368F"/>
  <rect x="560" y="132" width="6" height="12" fill="#222"/>
  <g transform="translate(150,142)"><circle r="33" fill="#121212"/>
   <g class="spin"><circle r="28" fill="none" stroke="#FF6B1A" stroke-width="2" stroke-dasharray="8 6"/><circle r="19" fill="#2c2c2c"/>
   <path d="M-19 0H19M0-19V19M-13-13L13 13M13-13L-13 13" stroke="#B8D62E" stroke-width="2.5"/></g><circle r="5" fill="#B8D62E"/></g>
  <g transform="translate(480,147)"><circle r="28" fill="#121212"/>
   <g class="spin"><circle r="24" fill="none" stroke="#FF6B1A" stroke-width="2" stroke-dasharray="7 5"/><circle r="16" fill="#2c2c2c"/>
   <path d="M-16 0H16M0-16V16M-11-11L11 11M11-11L-11 11" stroke="#B8D62E" stroke-width="2.5"/></g><circle r="4" fill="#B8D62E"/></g>
 </svg>
 <div class="road"></div>
</div>
"""

PAGE_SIZE = 1000
TABLES = {
    "drivers": ("F1 Drivers", "f1_drivers", "drivers"),
    "races": ("F1 Races", "f1_races", "races"),
    "results": ("F1 Results", "f1_results", "results"),
    "laps": ("F1 Laps", "f1_laps", "laps"),
}
CANON = [
    "driverId", "driverRef", "forename", "surname", "raceId", "year", "round", "name",
    "positionOrder", "grid", "points", "laps", "rank", "time", "fastestLapTime",
    "milliseconds", "lap", "position",
]


def norm(s) -> str:
    return re.sub(r"[^a-z0-9]", "", str(s).lower())


CANON_MAP = {norm(c): c for c in CANON}


def normalize_columns(df):
    return df.rename(columns={c: CANON_MAP.get(norm(c), c) for c in df.columns})


# ---------- data layer ----------
@st.cache_resource
def get_client():
    return create_client(st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_KEY"])


@st.cache_data(ttl=600, show_spinner="Loading data...")
def fetch_table(candidates: tuple, filters: tuple = (), order: tuple = ()):
    sb, notes = get_client(), []
    for name in candidates:
        try:
            probe = sb.table(name).select("*").limit(1).execute().data
            if not probe:
                notes.append(f"'{name}': 0 rows (empty table, or no RLS select policy for anon)")
                continue
            real = {norm(c): c for c in probe[0]}
            rows, start = [], 0
            while True:
                q = sb.table(name).select("*")
                for col, val in filters:
                    q = q.eq(real.get(norm(col), col), val)
                for col in order:
                    q = q.order(col)
                data = q.range(start, start + PAGE_SIZE - 1).execute().data
                rows.extend(data)
                if len(data) < PAGE_SIZE:
                    break
                start += PAGE_SIZE
            return normalize_columns(pd.DataFrame(rows).replace(r"\N", pd.NA)), name, notes
        except Exception as e:  # noqa: BLE001
            notes.append(f"'{name}': {e}")
    return pd.DataFrame(), None, notes


def to_num(df, cols):
    for c in cols:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    return df


REQUIRED = {
    "drivers": ["driverId"],
    "races": ["raceId", "year", "round", "name"],
    "results": ["raceId", "driverId", "positionOrder", "points"],
}


def load_core():
    info = {k: fetch_table(TABLES[k]) for k in ("drivers", "races", "results")}
    problems = []
    for key, cols in REQUIRED.items():
        df, used, notes = info[key]
        missing = [c for c in cols if c not in df.columns]
        if missing:
            problems.append((key, used, df, notes, missing))
    return info, problems


info, problems = load_core()
if problems:
    st.error("The app couldn't load the data it needs.")
    for key, used, df, notes, missing in problems:
        st.subheader(key)
        if df.empty:
            st.write("No rows came back. Usual cause: Row Level Security with no read policy.")
        else:
            st.write(f"Loaded `{used}` but missing columns {missing}. Found: {list(df.columns)}")
        for n in notes:
            st.caption(n)
    st.stop()

drivers = to_num(info["drivers"][0].copy(), ["driverId"])
if {"forename", "surname"} <= set(drivers.columns):
    drivers["driver"] = drivers["forename"].astype(str) + " " + drivers["surname"].astype(str)
else:
    drivers["driver"] = drivers.get("driverRef", drivers["driverId"]).astype(str)

races = to_num(info["races"][0].copy(), ["raceId", "year", "round"]).rename(columns={"name": "race"})

results = info["results"][0].copy()
for c in ("grid", "rank", "laps"):
    if c not in results.columns:
        results[c] = pd.NA
results = to_num(results, ["raceId", "driverId", "grid", "positionOrder", "points", "laps", "rank"])
results = results.merge(drivers[["driverId", "driver"]], on="driverId", how="left").merge(
    races[["raceId", "year", "round", "race"]], on="raceId", how="left"
)


# ---------- helpers ----------
def style(chart, height=380):
    return (
        chart.properties(height=height)
        .configure(background="transparent")
        .configure_view(strokeOpacity=0)
        .configure_axis(labelColor=TEXT, titleColor=TEXT, gridColor="rgba(255,255,255,.08)", domainColor="rgba(255,255,255,.25)")
        .configure_legend(labelColor=TEXT, titleColor=TEXT)
        .configure_header(labelColor=TEXT, titleColor=TEXT)
        .configure_range(category=PALETTE)
    )


def show(chart, height=380):
    st.altair_chart(style(chart, height), use_container_width=True, theme=None)


def career(d):
    return {
        "Races": int(d["raceId"].nunique()),
        "Wins": int((d["positionOrder"] == 1).sum()),
        "Podiums": int((d["positionOrder"] <= 3).sum()),
        "Poles": int((d["grid"] == 1).sum()),
        "Fastest laps": int((d["rank"] == 1).sum()),
        "Points": float(d["points"].sum()),
    }


def podium(rows):
    heights, colors = [150, 115, 90], [LIME, ORANGE, RASPBERRY]
    order = [i for i in (1, 0, 2) if i < len(rows)]
    parts = "".join(
        f'<div class="pod"><div class="pname">{rows[i][0]}</div><div class="ppts">{rows[i][1]:,.0f} pts</div>'
        f'<div class="pbar" style="height:{heights[i]}px;background:linear-gradient(180deg,{colors[i]},rgba(0,0,0,.3))">{i + 1}</div></div>'
        for i in order
    )
    st.markdown(f'<div class="podium">{parts}</div>', unsafe_allow_html=True)


# ---------- pages ----------
def home_page():
    components.html(HERO, height=310)
    m = st.columns(4)
    m[0].metric("Seasons", int(results["year"].nunique()))
    m[1].metric("Races", int(races["raceId"].nunique()))
    m[2].metric("Drivers", int(results["driver"].nunique()))
    m[3].metric("Race wins", int((results["positionOrder"] == 1).sum()))

    st.subheader("All-time leaders")
    tabs = st.tabs(["Wins", "Podiums", "Poles"])
    for tab, (label, mask) in zip(tabs, [
        ("Wins", results["positionOrder"] == 1),
        ("Podiums", results["positionOrder"] <= 3),
        ("Poles", results["grid"] == 1),
    ]):
        with tab:
            top = results[mask].groupby("driver").size().nlargest(10).reset_index(name=label)
            show(
                alt.Chart(top).mark_bar(cornerRadiusEnd=6).encode(
                    y=alt.Y("driver:N", sort="-x", title=None),
                    x=alt.X(f"{label}:Q", title=label),
                    color=alt.Color(f"{label}:Q", legend=None, scale=alt.Scale(range=[VIOLET, RASPBERRY, ORANGE, LIME])),
                    tooltip=["driver", label],
                ),
                380,
            )

    st.subheader("Races per season")
    per = races.groupby("year").size().reset_index(name="races")
    show(
        alt.Chart(per).mark_area(line={"color": ORANGE}, color=alt.Gradient(
            gradient="linear", stops=[alt.GradientStop(color=ORANGE, offset=0), alt.GradientStop(color="rgba(224,54,143,0.05)", offset=1)],
            x1=1, x2=1, y1=0, y2=1)).encode(
            x=alt.X("year:Q", title="Season", axis=alt.Axis(format="d")), y=alt.Y("races:Q", title="Races"), tooltip=["year", "races"]),
        260,
    )


def season_page():
    st.title("Season standings")
    years = sorted(results["year"].dropna().astype(int).unique(), reverse=True)
    year = st.selectbox("Season", years)
    s = results[results["year"] == year]
    table = (
        s.groupby("driver")
        .agg(points=("points", "sum"), wins=("positionOrder", lambda x: int((x == 1).sum())),
             podiums=("positionOrder", lambda x: int((x <= 3).sum())), races=("raceId", "nunique"))
        .sort_values(["points", "wins"], ascending=False).reset_index()
    )
    table.insert(0, "pos", range(1, len(table) + 1))
    podium([(r.driver, r.points) for r in table.head(3).itertuples()])

    c1, c2 = st.columns([1, 1.4])
    with c1:
        st.subheader("Championship")
        st.dataframe(table, hide_index=True, use_container_width=True, height=560)
    with c2:
        st.subheader("Points progression")
        top = table["driver"].head(10).tolist()
        prog = s[s["driver"].isin(top)].sort_values("round").copy()
        prog["cumulative"] = prog.groupby("driver")["points"].cumsum()
        prog = prog[["driver", "race", "round", "cumulative"]]
        show(
            alt.Chart(prog).mark_line(point=True, strokeWidth=3).encode(
                x=alt.X("round:Q", title="Round"), y=alt.Y("cumulative:Q", title="Points"),
                color=alt.Color("driver:N", sort=top), tooltip=["driver", "race", "round", "cumulative"]),
            520,
        )


def driver_page():
    st.title("Driver profile")
    names = sorted(results["driver"].dropna().unique())
    name = st.selectbox("Driver", names, index=names.index("Lewis Hamilton") if "Lewis Hamilton" in names else 0)
    d = results[results["driver"] == name]
    c = career(d)
    m = st.columns(6)
    for col, (k, v) in zip(m, c.items()):
        col.metric(k, f"{v:,.0f}")

    by_year = d.groupby("year").agg(points=("points", "sum"), wins=("positionOrder", lambda x: int((x == 1).sum()))).reset_index()
    st.subheader("Points per season")
    show(
        alt.Chart(by_year).mark_bar(cornerRadiusTopLeft=6, cornerRadiusTopRight=6).encode(
            x=alt.X("year:O", title="Season"), y=alt.Y("points:Q", title="Points"),
            color=alt.Color("wins:Q", title="Wins", scale=alt.Scale(range=[VIOLET, RASPBERRY, ORANGE, LIME])),
            tooltip=["year", "points", "wins"]),
        300,
    )
    st.subheader("Recent results")
    cols = [c for c in ["year", "round", "race", "grid", "positionOrder", "points"] if c in d.columns]
    st.dataframe(d.sort_values(["year", "round"], ascending=False)[cols].head(30), hide_index=True, use_container_width=True)


def h2h_page():
    st.title("Head to head")
    names = sorted(results["driver"].dropna().unique())
    c1, c2 = st.columns(2)
    a = c1.selectbox("Driver A", names, index=names.index("Lewis Hamilton") if "Lewis Hamilton" in names else 0)
    b = c2.selectbox("Driver B", names, index=names.index("Max Verstappen") if "Max Verstappen" in names else min(1, len(names) - 1))
    da, db = results[results["driver"] == a], results[results["driver"] == b]
    ca, cb = career(da), career(db)

    for col, name, c in ((c1, a, ca), (c2, b, cb)):
        with col:
            mm = st.columns(3)
            mm[0].metric("Wins", c["Wins"])
            mm[1].metric("Podiums", c["Podiums"])
            mm[2].metric("Points", f"{c['Points']:,.0f}")

    rows = [{"driver": n, "stat": k, "value": c[k]} for n, c in ((a, ca), (b, cb)) for k in ("Wins", "Podiums", "Poles", "Fastest laps")]
    st.subheader("Career comparison")
    show(
        alt.Chart(pd.DataFrame(rows)).mark_bar(cornerRadiusEnd=6).encode(
            x=alt.X("driver:N", title=None, axis=None), y=alt.Y("value:Q", title=None),
            color=alt.Color("driver:N", scale=alt.Scale(domain=[a, b], range=[LIME, RASPBERRY])),
            column=alt.Column("stat:N", title=None), tooltip=["driver", "stat", "value"]).properties(width=140),
        300,
    )
    st.subheader("Points by season")
    both = pd.concat([da, db]).groupby(["driver", "year"])["points"].sum().reset_index()
    show(
        alt.Chart(both).mark_line(point=True, strokeWidth=3).encode(
            x=alt.X("year:Q", title="Season", axis=alt.Axis(format="d")), y=alt.Y("points:Q", title="Points"),
            color=alt.Color("driver:N", scale=alt.Scale(domain=[a, b], range=[LIME, RASPBERRY])), tooltip=["driver", "year", "points"]),
        340,
    )


def race_page():
    st.title("Race explorer")
    c1, c2 = st.columns(2)
    years = sorted(races["year"].dropna().astype(int).unique(), reverse=True)
    year = c1.selectbox("Season", years)
    season_races = races[races["year"] == year].sort_values("round")
    label = c2.selectbox("Race", season_races["race"].tolist())
    race_id = int(season_races.loc[season_races["race"] == label, "raceId"].iloc[0])

    r = results[results["raceId"] == race_id].sort_values("positionOrder")
    podium([(x.driver, x.points) for x in r.head(3).itertuples()])
    cols = [c for c in ["positionOrder", "driver", "grid", "laps", "points", "time", "fastestLapTime"] if c in r.columns]
    st.dataframe(r[cols], hide_index=True, use_container_width=True)

    st.subheader("Places gained and lost")
    g = r[r["grid"] > 0][["driver", "grid", "positionOrder"]].dropna().copy()
    if not g.empty:
        g["change"] = (g["grid"] - g["positionOrder"]).astype(int)
        g["result"] = g["change"].apply(lambda v: "Gained" if v > 0 else ("Lost" if v < 0 else "Held"))
        order = g.sort_values("positionOrder")["driver"].tolist()
        show(
            alt.Chart(g).mark_bar(cornerRadiusEnd=5).encode(
                y=alt.Y("driver:N", sort=order, title=None),
                x=alt.X("change:Q", title="Places gained (right) or lost (left)"),
                color=alt.Color("result:N", legend=None,
                                scale=alt.Scale(domain=["Gained", "Held", "Lost"], range=[LIME, "#D9C7E3", RASPBERRY])),
                tooltip=["driver", "grid", "positionOrder", "change"]),
            max(300, 24 * len(g)),
        )
        st.caption("Drivers are listed in finishing order. Green bars gained places on the grid, pink bars lost them.")


# ---------- strategy pages ----------
COMPOUND_ORDER = ["SOFT", "MEDIUM", "HARD"]
COMPOUND_COLORS = [RASPBERRY, AMBER, "#F7EAF3"]


def compound_scale():
    return alt.Scale(domain=COMPOUND_ORDER, range=COMPOUND_COLORS)


def short_gp(name):
    return str(name).replace(" Grand Prix", " GP")


def strategy_frames_raw():
    """Join OpenF1 stints/laps to the Ergast results, race by race. Returns a dict or stops with a message."""
    stints, s_used, s_notes = fetch_table(("F1 Stint", "f1_stint", "stints"))
    laps, l_used, l_notes = fetch_table(("F1 Laps", "f1_laps", "laps"))
    need_s = {"driver_number", "compound", "lap_start", "lap_end", "stint_number"}
    if stints.empty or not need_s <= set(stints.columns):
        st.error(f"The stint table needs columns {sorted(need_s)}. Found: {list(stints.columns)}. {s_notes}")
        st.stop()
    if laps.empty or not {"driver_number", "date_start"} <= set(laps.columns):
        st.error(f"The laps table needs driver_number and date_start. Found: {list(laps.columns)}. {l_notes}")
        st.stop()
    if "date" not in races.columns:
        st.error("The races table needs a 'date' column so laps can be matched to races.")
        st.stop()

    # --- stints ---
    stints = to_num(stints.copy(), ["driver_number", "lap_start", "lap_end", "stint_number", "tyre_age_at_start", "session_key"])
    if "session_key" not in stints.columns:
        stints["session_key"] = 0
    if "tyre_age_at_start" not in stints.columns:
        stints["tyre_age_at_start"] = 0
    stints["tyre_age_at_start"] = stints["tyre_age_at_start"].fillna(0)
    stints["compound"] = stints["compound"].astype(str).str.upper()
    stints = stints[stints["compound"].isin(COMPOUND_ORDER)].copy()
    stints["stint_len"] = stints["lap_end"] - stints["lap_start"] + 1
    stints["is_last"] = stints["stint_number"] == stints.groupby(["session_key", "driver_number"])["stint_number"].transform("max")

    # --- laps ---
    sec = ["duration_sector_1", "duration_sector_2", "duration_sector_3"]
    laps = to_num(laps.copy(), ["driver_number", "lap_number", "lap_duration", "session_key"] + sec)
    if "session_key" not in laps.columns:
        laps["session_key"] = 0
    if "lap_duration" not in laps.columns:
        laps["lap_duration"] = float("nan")
    if all(c in laps.columns for c in sec):
        laps["lap_duration"] = laps["lap_duration"].fillna(laps[sec].sum(axis=1, min_count=3))
    if "lap_number" not in laps.columns:
        laps = laps.sort_values(["session_key", "driver_number", "date_start"])
        laps["lap_number"] = laps.groupby(["session_key", "driver_number"]).cumcount() + 1
    laps = laps[laps["session_key"].isin(stints["session_key"].dropna().unique())]
    if "is_pit_out_lap" in laps.columns:
        laps["pit_out"] = laps["is_pit_out_lap"].astype(str).str.lower().isin(["true", "t", "1"])
    else:
        laps["pit_out"] = False

    # --- match each OpenF1 session to an Ergast race by date (within one day) ---
    laps["d0"] = pd.to_datetime(laps["date_start"], utc=True, errors="coerce")
    first = laps.groupby("session_key")["d0"].min().dropna().reset_index()
    rd = races.copy()
    rd["rdate"] = pd.to_datetime(rd["date"], errors="coerce").dt.tz_localize("UTC")
    pairs = []
    for r in first.itertuples():
        diff = (rd["rdate"] - r.d0.normalize()).abs()
        if diff.notna().any() and diff.min() <= pd.Timedelta(days=1):
            pairs.append({"session_key": r.session_key, "raceId": rd.loc[diff.idxmin(), "raceId"]})
    if not pairs:
        st.error("Couldn't match any laps to a race by date. Check the races table's date column.")
        st.stop()
    smap = pd.DataFrame(pairs).merge(races[["raceId", "year", "round", "race"]], on="raceId")
    smap["race_label"] = smap["year"].astype(int).astype(str) + " " + smap["race"].map(short_gp)

    # --- reconcile identifiers: OpenF1 car number -> Ergast driver, via each race's results ---
    rr = results[results["raceId"].isin(smap["raceId"])].copy()
    rr["driver_number"] = pd.to_numeric(rr["number"], errors="coerce") if "number" in rr.columns else float("nan")
    rr = rr.dropna(subset=["driver_number", "grid", "positionOrder"]).drop_duplicates(["raceId", "driver_number"])
    info = rr[["raceId", "driver_number", "driver", "grid", "positionOrder", "points"]].merge(
        smap[["raceId", "session_key", "race_label", "year", "round"]], on="raceId")
    n0 = len(stints)
    stints = stints.merge(info[["session_key", "driver_number", "driver", "raceId", "race_label"]],
                          on=["session_key", "driver_number"], how="inner")
    if len(stints) < n0:
        st.caption(f"{n0 - len(stints)} stints skipped: no matching driver in the results table.")

    # --- attach each lap to its stint, keep clean racing laps ---
    m = laps.merge(
        stints[["session_key", "driver_number", "driver", "race_label", "stint_number", "compound", "lap_start",
                "lap_end", "tyre_age_at_start", "stint_len", "is_last"]],
        on=["session_key", "driver_number"],
    )
    m = m[(m["lap_number"] >= m["lap_start"]) & (m["lap_number"] <= m["lap_end"])].copy()
    m["tyre_age"] = m["tyre_age_at_start"] + (m["lap_number"] - m["lap_start"])
    is_out = ((m["lap_number"] == m["lap_start"]) & (m["stint_number"] > 1)) | m["pit_out"]
    is_in = (m["lap_number"] == m["lap_end"]) & (~m["is_last"])
    m = m[(m["lap_number"] > 1) & ~is_out & ~is_in & m["lap_duration"].notna()].copy()
    m = m[m["lap_duration"] <= m.groupby(["session_key", "driver"])["lap_duration"].transform("median") * 1.07]
    return {"smap": smap, "stints": stints, "laps": m, "info": info}


def strategy_frames_sql():
    """Preferred path: the SQL views created by model.sql do the joins, cleaning and reconciliation."""
    orders = {"v_app_races": ("session_key",), "v_app_results": ("session_key", "driver_number"),
              "v_app_stints": ("session_key", "driver_number", "stint_number"),
              "v_app_laps": ("session_key", "driver_number", "lap_number")}
    S = {}
    for key, view in (("smap", "v_app_races"), ("info", "v_app_results"), ("stints", "v_app_stints"), ("laps", "v_app_laps")):
        df, _, _ = fetch_table((view,), (), orders[view])
        if df.empty:
            return None
        S[key] = df.copy()
    return S


def strategy_frames():
    return strategy_frames_sql() or strategy_frames_raw()


def pick_race(S, key):
    labels = S["smap"].sort_values(["year", "round"])["race_label"].tolist()
    return st.selectbox("Race", ["All races"] + labels, key=key)


def sel(df, choice):
    return df if choice == "All races" else df[df["race_label"] == choice]


def gantt(df, order, ycol="label"):
    d = df.copy()
    d["start"] = d["lap_start"] - 1
    return alt.Chart(d).mark_bar(stroke="#1b0620", strokeWidth=2, cornerRadius=4).encode(
        x=alt.X("start:Q", title="Lap", scale=alt.Scale(domain=[0, int(d["lap_end"].max())])),
        x2="lap_end:Q",
        y=alt.Y(f"{ycol}:N", sort=order, title=None),
        color=alt.Color("compound:N", scale=compound_scale(), title="Compound"),
        tooltip=[ycol, "compound", "lap_start", "lap_end", "tyre_age_at_start"],
    )


def tyre_page():
    st.title("Tyre degradation")
    S = strategy_frames()
    choice = pick_race(S, "tyre_race")
    m = sel(S["laps"], choice).copy()
    st.caption(f"{m['race_label'].nunique()} race(s) · {len(m):,} clean racing laps "
               "(lap 1, in-laps, out-laps and outliers removed)")
    fuel = st.slider("Fuel-burn correction (seconds per lap)", 0.0, 0.08, 0.03, 0.005,
                     help="Cars get lighter and faster as fuel burns. This adds that gain back so the trend reflects tyre wear.")
    m["adj"] = m["lap_duration"] + fuel * m["lap_number"]
    m["delta"] = m["adj"] - m.groupby(["session_key", "driver"])["adj"].transform("median")

    rows = []
    for (sk, drv, stn, comp), g in m.groupby(["session_key", "driver", "stint_number", "compound"]):
        if len(g) >= 6 and g["tyre_age"].nunique() >= 6:
            rows.append({"race_label": g["race_label"].iloc[0], "driver": drv, "stint": int(stn), "compound": comp,
                         "laps": len(g), "slope": float(np.polyfit(g["tyre_age"], g["adj"], 1)[0])})
    if not rows:
        st.info("Not enough clean laps per stint to estimate degradation.")
        return
    sl = pd.DataFrame(rows)
    summ = (sl.groupby("compound")
              .agg(stints=("slope", "size"), avg=("slope", "mean"), med=("slope", "median"), laps=("laps", "mean"))
              .reindex(COMPOUND_ORDER).dropna(how="all").reset_index())

    for col, row in zip(st.columns(len(summ)), summ.itertuples()):
        col.metric(f"{row.compound.title()} wear", f"{row.avg:+.3f} s/lap",
                   f"{row.avg * 20:+.2f} s over 20 laps", delta_color="off")
    st.caption("Wear = seconds of lap time lost per extra lap of tyre age, fitted within each stint "
               "and averaged. Positive means the tyre is getting slower.")

    st.subheader("Lap time vs tyre age")
    d = m[["driver", "compound", "tyre_age", "delta"]]
    if len(d) > 4000:
        d = d.sample(4000, random_state=1)
    base = alt.Chart(d).encode(
        x=alt.X("tyre_age:Q", title="Tyre age (laps)"),
        y=alt.Y("delta:Q", title="Lap time vs driver's median (s)"),
        color=alt.Color("compound:N", scale=compound_scale(), title="Compound"),
    )
    pts = base.mark_circle(size=45, opacity=0.4).encode(tooltip=["driver", "compound", "tyre_age", "delta"])
    fit = base.transform_regression("tyre_age", "delta", groupby=["compound"]).mark_line(size=4)
    show(pts + fit, 420)

    by_race = sl.groupby(["race_label", "compound"])["slope"].mean().reset_index()
    if by_race["race_label"].nunique() > 1:
        st.subheader("Wear by circuit")
        show(
            alt.Chart(by_race).mark_bar(cornerRadiusEnd=4).encode(
                x=alt.X("race_label:N", title=None, axis=alt.Axis(labelAngle=-40)),
                xOffset="compound:N",
                y=alt.Y("slope:Q", title="Seconds lost per lap of tyre age"),
                color=alt.Color("compound:N", scale=compound_scale(), title="Compound"),
                tooltip=["race_label", "compound", "slope"]),
            380,
        )
    else:
        st.subheader("Average wear per compound")
        show(
            alt.Chart(summ).mark_bar(cornerRadiusEnd=6).encode(
                x=alt.X("compound:N", sort=COMPOUND_ORDER, title=None),
                y=alt.Y("avg:Q", title="Seconds lost per lap of tyre age"),
                color=alt.Color("compound:N", scale=compound_scale(), legend=None),
                tooltip=["compound", "stints", "avg", "med"]),
            300,
        )
    with st.expander("Per-stint numbers"):
        st.dataframe(sl.round({"slope": 4}), hide_index=True, use_container_width=True)


    sqlw, _, _ = fetch_table(("v_compound_wear",), (), ("race_id", "compound"))
    if not sqlw.empty:
        with st.expander("Same measure computed in SQL (view v_compound_wear)"):
            st.caption("Uses regr_slope() in the database with a fixed 0.03 s/lap fuel correction.")
            st.dataframe(sqlw, hide_index=True, use_container_width=True)


def comeback_page():
    st.title("Comeback drives")
    S = strategy_frames()
    choice = pick_race(S, "cb_race")
    info, m = sel(S["info"], choice), sel(S["laps"], choice)
    stints = sel(S["stints"], choice).sort_values(["session_key", "driver_number", "stint_number"])
    thr = st.slider("Started outside the top...", 4, 19, 10,
                    help="A 'poor grid slot' is any start position worse than this.")
    keys = ["session_key", "driver_number"]

    cb, _, _ = fetch_table(("v_comeback",), (), ("session_key", "driver_number"))
    if not cb.empty:
        t = sel(cb, choice).copy()  # derived in SQL: see v_comeback in model.sql
    else:
        strat = stints.groupby(keys).agg(
            stops=("stint_number", lambda x: len(x) - 1),
            pit_laps=("lap_end", lambda x: ", ".join(str(int(v)) for v in list(x)[:-1])),
            last_tyre=("compound", "last"),
            last_stint_laps=("stint_len", "last"),
        ).reset_index()
        fm = m.groupby(["session_key", "lap_number"])["lap_duration"].median().rename("field_median").reset_index()
        mm = m.merge(fm, on=["session_key", "lap_number"])
        mm["vs_field"] = mm["lap_duration"] - mm["field_median"]
        late = mm[mm["is_last"]].groupby(keys)["vs_field"].mean().rename("late_pace").reset_index()

        t = info.merge(strat, on=keys, how="left").merge(late, on=keys, how="left")
        t["places_gained"] = (t["grid"] - t["positionOrder"]).astype(int)
    t["label"] = t["driver"] if choice != "All races" else t["driver"] + " · " + t["race_label"]
    conv = t[(t["grid"] > thr) & (t["points"] > 0)].sort_values("places_gained", ascending=False)
    if conv.empty:
        st.info("Nobody started that far back and still scored. Try lowering the slider.")
        return

    c = st.columns(3)
    c[0].metric("Comeback drives", len(conv))
    best = conv.iloc[0]
    c[1].metric("Biggest climb", f"+{int(best['places_gained'])}", best["label"], delta_color="off")
    c[2].metric("Avg pit stops", f"{conv['stops'].mean():.1f}")

    top = conv.head(15)
    st.subheader("Places gained")
    show(
        alt.Chart(top[["label", "places_gained", "last_tyre", "grid", "positionOrder"]]).mark_bar(cornerRadiusEnd=6).encode(
            y=alt.Y("label:N", sort="-x", title=None),
            x=alt.X("places_gained:Q", title="Places gained vs grid"),
            color=alt.Color("last_tyre:N", scale=compound_scale(), title="Final-stint tyre"),
            tooltip=["label", "grid", "positionOrder", "places_gained", "last_tyre"]),
        max(220, 36 * len(top)),
    )

    st.subheader("How they did it")
    order = top["label"].tolist() if choice == "All races" else top.sort_values("positionOrder")["label"].tolist()
    gs = stints.merge(top[keys + ["label"]], on=keys)
    show(gantt(gs, order), max(220, 36 * len(order)))

    cols = (["race_label"] if choice == "All races" else []) + [
        "driver", "grid", "positionOrder", "places_gained", "points", "stops", "pit_laps",
        "last_tyre", "last_stint_laps", "late_pace"]
    out = conv[cols].rename(columns={
        "race_label": "race", "positionOrder": "finish", "places_gained": "gained", "pit_laps": "pit laps",
        "last_tyre": "final tyre", "last_stint_laps": "final stint (laps)", "late_pace": "late pace vs field (s)"})
    st.dataframe(out.round({"late pace vs field (s)": 3}), hide_index=True, use_container_width=True)
    st.caption("Late pace = average lap time on the final stint minus the field's median lap time on the same laps. "
               "Negative means faster than the field.")


nav = st.navigation(
    [
        st.Page(home_page, title="Home", icon="🏁", default=True),
        st.Page(tyre_page, title="Tyre degradation", icon="🛞"),
        st.Page(comeback_page, title="Comeback drives", icon="📈"),
        st.Page(season_page, title="Season standings", icon="🏆"),
        st.Page(driver_page, title="Driver profile", icon="👤"),
        st.Page(h2h_page, title="Head to head", icon="⚔️"),
        st.Page(race_page, title="Race explorer", icon="🏎️"),
    ],
    position="top",
)
nav.run()

st.divider()
f1, f2 = st.columns([5, 1])
f1.caption(f"{len(drivers):,} drivers · {len(races):,} races · {len(results):,} results")
if f2.button("Refresh data"):
    st.cache_data.clear()
    st.rerun()
