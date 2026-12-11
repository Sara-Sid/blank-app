import altair as alt
import pandas as pd
import streamlit as st
from supabase import create_client

st.set_page_config(page_title="F1 Dashboard", page_icon="🏁", layout="wide")

PAGE_SIZE = 1000


# ---------- data layer ----------
@st.cache_resource
def get_client():
    return create_client(st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_KEY"])


@st.cache_data(ttl=600, show_spinner="Loading data...")
def fetch(table: str, filters: tuple = ()) -> pd.DataFrame:
    """Fetch a whole table (paginated), optionally filtered by ((col, val), ...)."""
    sb, rows, start = get_client(), [], 0
    while True:
        q = sb.table(table).select("*")
        for col, val in filters:
            q = q.eq(col, val)
        res = q.range(start, start + PAGE_SIZE - 1).execute()
        rows.extend(res.data)
        if len(res.data) < PAGE_SIZE:
            break
        start += PAGE_SIZE
    df = pd.DataFrame(rows)
    return df.replace(r"\N", pd.NA)  # CSV null markers -> real nulls


def to_num(df: pd.DataFrame, cols) -> pd.DataFrame:
    for c in cols:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    return df


@st.cache_data(ttl=600)
def load_core():
    drivers = to_num(fetch("F1 Drivers"), ["driverId"])
    drivers["driver"] = drivers["forename"] + " " + drivers["surname"]

    races = to_num(fetch("F1 Races"), ["raceId", "year", "round"])
    races = races.rename(columns={"name": "race"})

    results = to_num(
        fetch("F1 Results"),
        ["raceId", "driverId", "grid", "positionOrder", "points", "laps", "rank"],
    )
    results = (
        results.merge(drivers[["driverId", "driver"]], on="driverId", how="left")
        .merge(races[["raceId", "year", "round", "race"]], on="raceId", how="left")
    )
    return drivers, races, results


drivers, races, results = load_core()

# ---------- navigation ----------
page = st.sidebar.radio("Page", ["Season standings", "Driver profile", "Race explorer"])
st.sidebar.caption(f"{len(drivers):,} drivers · {len(races):,} races · {len(results):,} results")
if st.sidebar.button("Refresh data"):
    st.cache_data.clear()
    st.rerun()


# ---------- pages ----------
def season_page():
    st.title("Season standings")
    years = sorted(results["year"].dropna().astype(int).unique(), reverse=True)
    year = st.selectbox("Season", years)

    s = results[results["year"] == year]
    table = (
        s.groupby("driver")
        .agg(
            points=("points", "sum"),
            wins=("positionOrder", lambda x: (x == 1).sum()),
            podiums=("positionOrder", lambda x: (x <= 3).sum()),
            races=("raceId", "nunique"),
        )
        .sort_values(["points", "wins"], ascending=False)
        .reset_index()
    )
    table.insert(0, "pos", range(1, len(table) + 1))

    c1, c2 = st.columns([1, 1.4])
    with c1:
        st.subheader("Drivers' championship")
        st.dataframe(table, hide_index=True, use_container_width=True, height=600)
    with c2:
        st.subheader("Points progression (top 10)")
        top = table["driver"].head(10).tolist()
        prog = s[s["driver"].isin(top)].sort_values("round")
        prog["cumulative"] = prog.groupby("driver")["points"].cumsum()
        chart = (
            alt.Chart(prog)
            .mark_line(point=True)
            .encode(
                x=alt.X("round:Q", title="Round"),
                y=alt.Y("cumulative:Q", title="Points"),
                color="driver:N",
                tooltip=["driver", "race", "round", "cumulative"],
            )
            .properties(height=560)
        )
        st.altair_chart(chart, use_container_width=True)


def driver_page():
    st.title("Driver profile")
    names = sorted(results["driver"].dropna().unique())
    default = names.index("Lewis Hamilton") if "Lewis Hamilton" in names else 0
    name = st.selectbox("Driver", names, index=default)
    d = results[results["driver"] == name]

    m = st.columns(6)
    m[0].metric("Races", d["raceId"].nunique())
    m[1].metric("Wins", int((d["positionOrder"] == 1).sum()))
    m[2].metric("Podiums", int((d["positionOrder"] <= 3).sum()))
    m[3].metric("Poles", int((d["grid"] == 1).sum()))
    m[4].metric("Fastest laps", int((d["rank"] == 1).sum()))
    m[5].metric("Career points", f"{d['points'].sum():,.0f}")

    by_year = d.groupby("year").agg(points=("points", "sum"), wins=("positionOrder", lambda x: (x == 1).sum())).reset_index()
    st.subheader("Points per season")
    st.altair_chart(
        alt.Chart(by_year)
        .mark_bar()
        .encode(x=alt.X("year:O", title="Season"), y="points:Q", tooltip=["year", "points", "wins"])
        .properties(height=300),
        use_container_width=True,
    )

    st.subheader("Recent results")
    cols = [c for c in ["year", "round", "race", "grid", "positionOrder", "points"] if c in d.columns]
    st.dataframe(d.sort_values(["year", "round"], ascending=False)[cols].head(30), hide_index=True, use_container_width=True)


def race_page():
    st.title("Race explorer")
    c1, c2 = st.columns(2)
    years = sorted(races["year"].dropna().astype(int).unique(), reverse=True)
    year = c1.selectbox("Season", years)
    season_races = races[races["year"] == year].sort_values("round")
    label = c2.selectbox("Race", season_races["race"].tolist())
    race_id = int(season_races.loc[season_races["race"] == label, "raceId"].iloc[0])

    r = results[results["raceId"] == race_id].sort_values("positionOrder")
    st.subheader("Classification")
    cols = [c for c in ["positionOrder", "driver", "grid", "laps", "points", "time", "fastestLapTime"] if c in r.columns]
    st.dataframe(r[cols], hide_index=True, use_container_width=True)

    st.subheader("Lap analysis")
    laps = to_num(fetch("F1 Laps", (("raceId", race_id),)), ["driverId", "lap", "position", "milliseconds"])
    if laps.empty:
        st.info("No lap data for this race.")
        return
    laps = laps.merge(drivers[["driverId", "driver"]], on="driverId", how="left")
    laps["seconds"] = laps["milliseconds"] / 1000

    options = r["driver"].dropna().tolist()
    picked = st.multiselect("Drivers", options, default=options[:5])
    hide_slow = st.checkbox("Hide slow laps (pit stops, safety car)", value=True)

    L = laps[laps["driver"].isin(picked)].copy()
    if hide_slow and not L.empty:
        L = L[L["seconds"] <= L["seconds"].median() * 1.15]

    t1, t2 = st.tabs(["Lap times", "Position by lap"])
    with t1:
        st.altair_chart(
            alt.Chart(L).mark_line().encode(
                x=alt.X("lap:Q", title="Lap"),
                y=alt.Y("seconds:Q", title="Lap time (s)", scale=alt.Scale(zero=False)),
                color="driver:N",
                tooltip=["driver", "lap", "seconds"],
            ).properties(height=420),
            use_container_width=True,
        )
    with t2:
        P = laps[laps["driver"].isin(picked)]
        st.altair_chart(
            alt.Chart(P).mark_line().encode(
                x=alt.X("lap:Q", title="Lap"),
                y=alt.Y("position:Q", title="Position", scale=alt.Scale(reverse=True, zero=False)),
                color="driver:N",
                tooltip=["driver", "lap", "position"],
            ).properties(height=420),
            use_container_width=True,
        )


{"Season standings": season_page, "Driver profile": driver_page, "Race explorer": race_page}[page]()