"""
generate_data.py
================
Generates a SYNTHETIC dataset for the "Fabrication Workflow Bottleneck Analysis"
portfolio project. Nothing here is real company data.

How it works (short version)
----------------------------
1. Create a list of pipe spools (what the shop has to build), with realistic
   attributes: pipe size (NPS), schedule, material, number of shop welds,
   service class (which decides how much NDT is required), PWHT, weight.
2. Run a small discrete-event simulation of a pipe shop:
       CUT -> FITUP -> WELD -> NDT -> (PWHT if required) -> PAINT -> QC_RELEASE
   Every station has a limited number of crews/machines. When all of them are
   busy, a spool waits in a queue. Waiting is NOT programmed in directly:
   it emerges from limited capacity, exactly like in a real shop.
   If NDT finds a defect, the weld goes back to WELD for repair and is
   re-examined (this is "rework").
3. The simulation runs on a "working-hours" clock. At the end, every
   working-hour value is converted to a real calendar timestamp
   (Mon-Fri, 08:00-12:00 and 13:00-17:00, Indonesian 2026 public holidays
   and cuti bersama are non-working days).
4. A small, controlled amount of dirty data is injected (duplicates, missing
   end times, inconsistent IDs, swapped timestamps, missing weights) so that
   the cleaning step in the analysis is meaningful. The clean "truth" is
   also saved so the cleaning can be checked.

Run:
    python src/generate_data.py            # default seed 42
    python src/generate_data.py --seed 7   # another reproducible variant
    python src/generate_data.py --weld-capacity 7 --out data/whatif_7_welders   # what-if scenario

All parameters and the reasoning behind them are documented in
research_notes.md (section "Parameter sources").
"""

from __future__ import annotations

import argparse
import heapq
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

# ---------------------------------------------------------------------------
# 1. CONFIGURATION (all assumptions live here so they are easy to explain)
# ---------------------------------------------------------------------------

START_DATE = date(2026, 1, 5)       # first Monday of 2026
RELEASE_WEEKS = 26                  # spools are released to the shop for ~6 months
HOURS_PER_DAY = 8                   # 08:00-12:00 and 13:00-17:00 (40 h/week, UU 13/2003 Art. 77)

# Indonesian 2026 public holidays + cuti bersama (SKB 3 Menteri 2026).
# The yard is assumed to close on all of them (assumption, many yards work some of these days).
HOLIDAYS_2026 = {
    "2026-01-01", "2026-01-16", "2026-02-16", "2026-02-17", "2026-03-18", "2026-03-19",
    "2026-03-20", "2026-03-23", "2026-03-24", "2026-04-03", "2026-05-01", "2026-05-14",
    "2026-05-15", "2026-05-27", "2026-05-28", "2026-06-01", "2026-06-16", "2026-08-17",
    "2026-08-25", "2026-12-24", "2026-12-25",
}

# Station capacity = number of crews / machines that can work in parallel.
CAPACITY = {
    "CUT": 2,         # 2 cutting/bevelling machines (band saw + CNC bevel)
    "FITUP": 5,       # 5 fitter crews (fitter + helper)
    "WELD": 6,        # 6 qualified welders (the deliberate constraint)
    "NDT": 2,         # 2 NDT technicians/crews (RT/UT/MT/PT), subcontracted
    "PWHT": 1,        # 1 local-heating PWHT set
    "PAINT": 2,       # 2 blast/paint booths
    "QC_RELEASE": 2,  # 2 QC inspectors closing documents (weld map, NDT reports)
}
STAGE_ORDER = ["CUT", "FITUP", "WELD", "NDT", "PWHT", "PAINT", "QC_RELEASE"]

# Pipe size mix (NPS, inches). Small/medium bore dominates in process piping.
NPS_VALUES = np.array([2, 3, 4, 6, 8, 10, 12, 16, 20, 24])
NPS_PROBS = np.array([0.16, 0.14, 0.17, 0.17, 0.12, 0.08, 0.07, 0.04, 0.03, 0.02])

# Material mix: (code, description, share, welding time factor, base repair prob per weld)
# Repair probabilities follow TWI industry survey averages for piping systems
# (mild steel 1.7 %, stainless 3.5 %, low-alloy 4.2 %), see research_notes.md.
MATERIALS = [
    ("CS",  "ASTM A106 Gr.B (carbon steel)",       0.70, 1.00, 0.017),
    ("SS",  "ASTM A312 TP316L (stainless steel)",  0.20, 1.35, 0.035),
    ("LAS", "ASTM A335 P11 (low-alloy, Cr-Mo)",    0.10, 1.55, 0.042),
]

# Service class decides NDT extent (ASME B31.3 table 341.3.1 style + project spec).
# (class, share, fraction of welds radiographed / UT)
SERVICE_CLASSES = [
    ("NORMAL",      0.65, 0.10),  # B31.3 minimum is 5 % random; many project specs use 10 %
    ("CATEGORY_M",  0.10, 0.20),  # toxic fluid service: 20 % random
    ("SEVERE",      0.25, 1.00),  # high pressure / severe cyclic: 100 %
]

SCHEDULE_FACTOR = {"STD": 1.00, "SCH40": 1.00, "SCH80": 1.25, "SCH160": 1.60}

DEFECT_TYPES = ["Porosity", "Lack of fusion", "Incomplete penetration",
                "Slag inclusion", "Undercut", "Crack"]
DEFECT_PROBS = [0.30, 0.22, 0.20, 0.15, 0.10, 0.03]

N_WELDERS = 8          # 8 welders on the roster, only 6 booths/positions active at once
DIRTY_SHARE = 0.012    # ~1.2 % of event rows get some kind of data problem


# ---------------------------------------------------------------------------
# 2. WORKING CALENDAR
# ---------------------------------------------------------------------------

def build_workdays(start: date, n_days_needed: int) -> list[date]:
    """List of working days (Mon-Fri, not a holiday) starting from `start`."""
    days, d = [], start
    while len(days) < n_days_needed:
        if d.weekday() < 5 and d.isoformat() not in HOLIDAYS_2026:
            days.append(d)
        d += timedelta(days=1)
    return days


def workhours_to_datetime(wh: float, workdays: list[date]) -> datetime:
    """Convert a working-hour clock value (0 = Monday 5 Jan 08:00) to a real timestamp."""
    day_idx = int(wh // HOURS_PER_DAY)
    h = wh - day_idx * HOURS_PER_DAY            # hours into this working day (0..8)
    clock = 8 + h if h < 4 else 9 + h            # skip the 12:00-13:00 lunch break
    base = datetime.combine(workdays[day_idx], time(0, 0))
    return base + timedelta(hours=clock)


# ---------------------------------------------------------------------------
# 3. SPOOL MASTER DATA
# ---------------------------------------------------------------------------

def make_spools(rng: np.random.Generator, workdays: list[date]) -> pd.DataFrame:
    """Create spools and their release time to the shop (in working hours)."""
    rows = []
    # Weekly release volume follows a project S-curve: ramp-up, peak, taper.
    weeks = np.arange(RELEASE_WEEKS)
    weekly_mean = 22 + 15 * np.exp(-((weeks - 13) / 7.0) ** 2)   # 22 -> ~37 -> 22 spools/week
    spool_counter = 0
    line_seq = 1100
    for w in weeks:
        n_week = rng.poisson(weekly_mean[w])
        # Spools arrive in batches (one isometric / test package at a time).
        while n_week > 0:
            batch = min(n_week, int(rng.integers(2, 7)))
            n_week -= batch
            day_in_week = int(rng.integers(0, 5))
            release_wh = (w * 5 + day_in_week) * HOURS_PER_DAY + rng.uniform(0, 2)
            line_seq += 1
            mat_idx = rng.choice(len(MATERIALS), p=[m[2] for m in MATERIALS])
            svc_idx = rng.choice(len(SERVICE_CLASSES), p=[s[1] for s in SERVICE_CLASSES])
            nps_line = int(rng.choice(NPS_VALUES, p=NPS_PROBS))
            mat = MATERIALS[mat_idx]
            spec = {"CS": "A1A", "SS": "B2S", "LAS": "C3L"}[mat[0]]
            service = rng.choice(["P", "HC", "FG", "CW"])  # process, hydrocarbon, fuel gas, cooling water
            line_number = f'{nps_line}"-{service}-{line_seq}-{spec}'
            for k in range(batch):
                spool_counter += 1
                nps = nps_line
                # Number of shop welds per spool: 2-8, most around 3-4.
                n_welds = int(np.clip(rng.poisson(3.2) + 1, 2, 8))
                schedule = rng.choice(["STD", "SCH40", "SCH80", "SCH160"],
                                      p=[0.30, 0.35, 0.28, 0.07] if nps <= 8 else [0.55, 0.25, 0.18, 0.02])
                # Weight grows with diameter^~1.6 and number of pieces; lognormal noise.
                weight = 6.5 * nps ** 1.6 * (0.6 + 0.25 * n_welds) * SCHEDULE_FACTOR[schedule]
                weight *= rng.lognormal(0, 0.18)
                # One pipe line belongs to one project: the first spool decides.
                # (A number is still drawn for every spool so the other data stays put.)
                project_draw = rng.random()
                if k == 0:
                    project = "PRJ-A" if project_draw < 0.7 else "PRJ-B"
                rows.append({
                    "spool_id": f"{line_number.split('-', 1)[1].replace('-', '')}-SP{k + 1:02d}",
                    "project_code": project,
                    "line_number": line_number,
                    "iso_drawing_no": f"ISO-{line_seq}-{(k // 3) + 1:02d}",
                    "nps_in": nps,
                    "schedule": schedule,
                    "material_code": mat[0],
                    "material_grade": mat[1],
                    "service_class": SERVICE_CLASSES[svc_idx][0],
                    "pwht_required": mat[0] == "LAS" or (schedule == "SCH160" and nps >= 8),
                    "shop_weld_count": n_welds,
                    "diameter_inches": nps * n_welds,  # DI = NPS x number of welds
                    "weight_kg": round(float(weight), 1),
                    "release_wh": release_wh,
                })
    df = pd.DataFrame(rows)
    # Required-on-site date: release + 15 working days (+ noise), project planning assumption.
    df["required_wh"] = df["release_wh"] + HOURS_PER_DAY * rng.integers(12, 19, len(df))
    df["priority"] = np.where(rng.random(len(df)) < 0.12, "HIGH", "NORMAL")
    return df.sort_values("release_wh").reset_index(drop=True)


# ---------------------------------------------------------------------------
# 4. PROCESS TIME MODELS (hours of hands-on work, lognormal noise)
# ---------------------------------------------------------------------------

def lognoise(rng, sigma=0.25):
    """Multiplicative noise with mean ~1 (right-skewed, like real task times)."""
    return rng.lognormal(-sigma ** 2 / 2, sigma)


MAT_FACTOR = {m[0]: m[3] for m in MATERIALS}


def t_cut(s, rng):
    # ~ one pipe piece per weld + 1; locate + cut + bevel 8-25 min per piece depending on size.
    pieces = s.shop_weld_count + 1
    per_piece_min = 8 + 0.9 * s.nps_in
    return pieces * per_piece_min / 60 * SCHEDULE_FACTOR[s.schedule] ** 0.5 * lognoise(rng)


def t_fitup(s, rng):
    # Per joint: move/set-up/tack/check ~ 40 min + grinding/alignment 2 min per inch.
    per_joint_min = 40 + 2.0 * s.nps_in
    return s.shop_weld_count * per_joint_min / 60 * lognoise(rng)


def t_weld_joint(nps, schedule, material, welder_speed, rng):
    # Base shop productivity ~ 35 diameter-inches per welder per 8 h day (0.29 h per DI)
    # for carbon steel STD wall; slower for thick wall and alloy materials.
    hours_per_di = HOURS_PER_DAY / 35
    t = nps * hours_per_di * SCHEDULE_FACTOR[schedule] * MAT_FACTOR[material]
    t = max(t, 0.6)  # even a 2" weld needs set-up, preheat, root/hot/cap passes
    return t / welder_speed * lognoise(rng, 0.30)


def t_ndt(n_examined, rng):
    # VT on every spool (~15 min) + ~35 min per RT/UT shot incl. set-up and film/scan review.
    return (0.25 + 0.6 * n_examined) * lognoise(rng)


def t_pwht(s, rng):
    # Local heat treatment: heat-up, soak (1 h per inch of wall, min 1 h), controlled cool-down.
    return (5.0 + 0.15 * s.nps_in) * lognoise(rng, 0.15)


def t_paint(s, rng):
    # Blast + primer + topcoat application. Surface area ~ proportional to weight^0.7.
    return (0.6 + 0.025 * s.weight_kg ** 0.7) * lognoise(rng)


def t_qc(rng):
    return 0.5 * lognoise(rng, 0.35)


# Non-resource delays (waiting that is NOT caused by a busy crew):
def delay_ndt_booking(rng):
    # RT must be booked with the NDT subcontractor; radiography is often shot after hours
    # or in a cleared zone. Modelled as 2-16 working hours of extra waiting.
    return rng.gamma(2.0, 3.0)


def delay_paint_cure(rng):
    # Coating cure / recoat interval before the spool can be moved (4-12 h).
    return rng.uniform(4, 12)


# ---------------------------------------------------------------------------
# 5. DISCRETE-EVENT SIMULATION
# ---------------------------------------------------------------------------

@dataclass(order=True)
class Event:
    time: float
    seq: int
    kind: str = field(compare=False)        # "ARRIVE" or "FINISH"
    spool: int = field(compare=False)
    stage: str = field(compare=False)
    server: int = field(compare=False, default=-1)
    queue_in: float = field(compare=False, default=-1.0)   # when the spool physically joined the queue


# Why this exists: the 6-welder and 7-welder runs must do exactly the same work.
# If all jobs shared one random generator, changing the ORDER of jobs (which more
# welders does) would give every job a different duration and different defects.
# So each random event gets its own "dice", identified by WHAT it is
# (spool, kind of event, attempt, weld number), not by WHEN it happens.
DICE = {"CUT": 1, "FITUP": 2, "WELD": 3, "NDT": 4, "PWHT": 5, "PAINT": 6,
        "QC_RELEASE": 7, "NDT_BOOKING": 8, "PAINT_CURE": 9, "REJECT": 10, "WELDER": 11}


def job_rng(seed: int, spool: int, kind: str, attempt: int = 1, weld: int = 0):
    """Random generator for one specific event. Same inputs -> same numbers."""
    return np.random.default_rng([seed, spool, DICE[kind], attempt, weld])


def simulate(spools: pd.DataFrame, rng: np.random.Generator, seed: int):
    """Run the shop simulation. Returns (stage_log rows, weld rows).

    `rng` is only used for things fixed before the shop starts (welder speed, weld
    properties). Everything that happens during the simulation uses job_rng().
    """
    # Welders: each has a personal speed and quality multiplier (real crews differ).
    welders = []
    for i in range(N_WELDERS):
        welders.append({
            "welder_id": f"W-{101 + i}",
            "speed": float(np.clip(rng.normal(1.0, 0.10), 0.8, 1.2)),
            "quality": 1.0,
        })
    welders[2]["quality"] = 2.8   # one newer welder with a clearly higher repair rate
    welders[6]["quality"] = 1.6

    # Pre-build weld records per spool.
    welds = {}
    for idx, s in spools.iterrows():
        svc_extent = dict((c[0], c[2]) for c in SERVICE_CLASSES)[s.service_class]
        lst = []
        for j in range(s.shop_weld_count):
            # Socket welds only exist on small-bore pipe (NPS 2 and below), and they
            # cannot be checked by RT/UT, only visually.
            socket = rng.random() >= 0.85 and s.nps_in <= 2
            picked_for_rt_ut = rng.random() < svc_extent
            lst.append({
                "weld_id": f"{s.spool_id}-W{j + 1:02d}",
                "no": j + 1,          # position in the spool (not saved to CSV)
                "spool_id": s.spool_id,
                "nps_in": s.nps_in,
                "joint_type": "SW" if socket else "BW",              # socket weld / butt weld
                "examined": bool(picked_for_rt_ut and not socket),   # examined = RT/UT
                "welder_id": None, "repairs": 0, "defect_type": None,
            })
        welds[idx] = lst

    queues = {st: [] for st in STAGE_ORDER}
    free = {st: list(range(CAPACITY[st])) for st in STAGE_ORDER}
    busy_welders: set[int] = set()
    events, seq = [], 0
    log = []                 # stage log rows
    state = {}               # per spool: current attempt counters, arrival times
    pending = {}             # (spool, stage) -> arrival time

    def push(t, kind, sp, st, server=-1, queue_in=None):
        nonlocal seq
        seq += 1
        heapq.heappush(events, Event(t, seq, kind, sp, st, server, t if queue_in is None else queue_in))

    for idx, s in spools.iterrows():
        state[idx] = {"weld_attempt": 0, "ndt_attempt": 0, "to_repair": []}
        push(s.release_wh, "ARRIVE", idx, "CUT")

    def next_stage(idx, st):
        s = spools.loc[idx]
        i = STAGE_ORDER.index(st)
        nxt = STAGE_ORDER[i + 1] if i + 1 < len(STAGE_ORDER) else None
        if nxt == "PWHT" and not s.pwht_required:
            nxt = "PAINT"
        return nxt

    def priority_key(idx, arrival):
        # HIGH priority spools jump the queue; otherwise first-in-first-out.
        return (0 if spools.at[idx, "priority"] == "HIGH" else 1, arrival)

    def start(idx, st, server, now, queue_in):
        s = spools.loc[idx]
        stt = state[idx]
        resource = f"{st}-{server + 1:02d}"
        attempt = 1
        if st == "CUT":
            dur = t_cut(s, job_rng(seed, idx, st))
        elif st == "FITUP":
            dur = t_fitup(s, job_rng(seed, idx, st))
        elif st == "WELD":
            stt["weld_attempt"] += 1
            attempt = stt["weld_attempt"]
            # Welder id is recorded on every weld for traceability (weld map / welder log).
            w = welders[server]
            resource = w["welder_id"]
            if attempt == 1:
                targets = welds[idx]
                for wd in targets:
                    wd["welder_id"] = w["welder_id"]
            else:
                targets = stt["to_repair"]
            dur = sum(t_weld_joint(s.nps_in, s.schedule, s.material_code, w["speed"],
                                   job_rng(seed, idx, st, attempt, wd["no"]))
                      * (0.55 if attempt > 1 else 1.0)       # repair = excavate + partial re-weld
                      for wd in targets)
        elif st == "NDT":
            stt["ndt_attempt"] += 1
            attempt = stt["ndt_attempt"]
            # VT covers every weld, so every weld can be rejected. RT/UT time is only
            # spent on the welds picked for examination.
            to_check = welds[idx] if attempt == 1 else stt["to_repair"]
            n_rt_ut = sum(wd["examined"] for wd in to_check)
            dur = t_ndt(n_rt_ut, job_rng(seed, idx, st, attempt))
            # Decide outcome now (result becomes known at FINISH).
            rejected = []
            for wd in to_check:
                mat_p = {m[0]: m[4] for m in MATERIALS}[s.material_code]
                q = next(w["quality"] for w in welders if w["welder_id"] == wd["welder_id"])
                p = mat_p * q * (0.6 if attempt > 1 else 1.0)
                if s.nps_in <= 3:
                    p *= 1.3       # small-bore root passes are harder to access
                dice = job_rng(seed, idx, "REJECT", attempt, wd["no"])
                if dice.random() < p:
                    wd["repairs"] += 1
                    wd["defect_type"] = dice.choice(DEFECT_TYPES, p=DEFECT_PROBS)
                    rejected.append(wd)
            stt["to_repair"] = rejected
        elif st == "PWHT":
            dur = t_pwht(s, job_rng(seed, idx, st))
        elif st == "PAINT":
            dur = t_paint(s, job_rng(seed, idx, st))
        else:
            dur = t_qc(job_rng(seed, idx, st))
        log.append({"spool_idx": idx, "stage": st, "attempt": attempt, "queue_in_wh": queue_in,
                    "start_wh": now, "end_wh": now + dur, "resource_id": resource})
        push(now + dur, "FINISH", idx, st, server)

    def try_start(st, now):
        while queues[st] and free[st]:
            _, idx, queue_in = heapq.heappop(queues[st])
            if st == "WELD":
                # A welding position is free; pick one of the idle welders on the roster
                # (8 welders, max 6 welding at once because of booths / supervision).
                pos = free[st].pop(0)
                # Each job has a fixed random ranking of welders; take the best-ranked
                # idle one. Both scenarios then pick the same welder whenever possible.
                attempt = state[idx]["weld_attempt"] + 1
                ranking = job_rng(seed, idx, "WELDER", attempt).permutation(N_WELDERS)
                server = next(int(w) for w in ranking if int(w) not in busy_welders)
                busy_welders.add(server)
                state[idx]["weld_pos"] = pos
                start(idx, st, server, now, queue_in)
            else:
                server = free[st].pop(0)
                start(idx, st, server, now, queue_in)

    while events:
        ev = heapq.heappop(events)
        now = ev.time
        if ev.kind == "ARRIVE":
            # The spool becomes workable at `now`, but it has been waiting since ev.queue_in
            # (e.g. waiting for NDT booking or paint cure counts as waiting time).
            heapq.heappush(queues[ev.stage], (priority_key(ev.spool, ev.queue_in), ev.spool, ev.queue_in))
            try_start(ev.stage, now)
        else:  # FINISH
            st = ev.stage
            if st == "WELD":
                free[st].append(state[ev.spool].pop("weld_pos"))
                busy_welders.discard(ev.server)
            else:
                free[st].append(ev.server)
            free[st].sort()
            # Routing
            if st == "NDT":
                nxt = "WELD" if state[ev.spool]["to_repair"] else next_stage(ev.spool, "NDT")
                delay = 0.0
            elif st == "WELD":
                nxt = "NDT"
                attempt = state[ev.spool]["weld_attempt"]
                # Waiting for an RT/UT crew booking. Spools that only need visual
                # testing (VT) can go to NDT straight away.
                to_check = welds[ev.spool] if attempt == 1 else state[ev.spool]["to_repair"]
                delay = 0.0
                if any(wd["examined"] for wd in to_check):
                    delay = delay_ndt_booking(job_rng(seed, ev.spool, "NDT_BOOKING", attempt))
            elif st == "PAINT":
                nxt = next_stage(ev.spool, st)
                delay = delay_paint_cure(job_rng(seed, ev.spool, "PAINT_CURE"))
            else:
                nxt = next_stage(ev.spool, st)
                delay = 0.0
            if nxt:
                push(now + delay, "ARRIVE", ev.spool, nxt, queue_in=now)
            try_start(st, now)

    weld_rows = [wd for lst in welds.values() for wd in lst]
    return log, weld_rows, welders


# ---------------------------------------------------------------------------
# 6. DIRTY DATA INJECTION
# ---------------------------------------------------------------------------

def make_dirty(stage_log: pd.DataFrame, spools: pd.DataFrame, rng) -> tuple[pd.DataFrame, pd.DataFrame]:
    log = stage_log.copy()
    n = len(log)
    k = max(1, int(n * DIRTY_SHARE / 4))
    # a) exact duplicate rows (double scan of a traveller barcode)
    dup = log.sample(k, random_state=int(rng.integers(1e9)))
    log = pd.concat([log, dup], ignore_index=True)
    # b) missing end time (operator forgot to close the job)
    idx = log.sample(k, random_state=int(rng.integers(1e9))).index
    log.loc[idx, "end_ts"] = pd.NaT
    # c) start/end swapped (manual entry error)
    idx = log.dropna(subset=["end_ts"]).sample(k, random_state=int(rng.integers(1e9))).index
    log.loc[idx, ["start_ts", "end_ts"]] = log.loc[idx, ["end_ts", "start_ts"]].values
    # d) inconsistent ID formatting (lower case, trailing space)
    idx = log.sample(k, random_state=int(rng.integers(1e9))).index
    log.loc[idx, "spool_id"] = log.loc[idx, "spool_id"].str.lower() + " "
    log = log.sample(frac=1, random_state=int(rng.integers(1e9))).reset_index(drop=True)

    sp = spools.copy()
    idx = sp.sample(max(1, len(sp) // 100), random_state=int(rng.integers(1e9))).index
    sp.loc[idx, "weight_kg"] = np.nan
    return log, sp


# ---------------------------------------------------------------------------
# 7. MAIN
# ---------------------------------------------------------------------------

def main(seed: int, out_dir: Path) -> None:
    rng = np.random.default_rng(seed)
    workdays = build_workdays(START_DATE, 400)

    spools = make_spools(rng, workdays)
    log_rows, weld_rows, welders = simulate(spools, rng, seed)

    # --- stage log with real timestamps
    log = pd.DataFrame(log_rows)
    log["spool_id"] = spools.loc[log["spool_idx"], "spool_id"].values
    for col in ["queue_in", "start", "end"]:
        log[f"{col}_ts"] = [workhours_to_datetime(v, workdays) for v in log[f"{col}_wh"]]
    log = log.sort_values(["spool_id", "start_wh"]).reset_index(drop=True)
    log.insert(0, "event_id", [f"EV{i + 1:06d}" for i in range(len(log))])
    stage_log = log[["event_id", "spool_id", "stage", "attempt", "queue_in_ts",
                     "start_ts", "end_ts", "resource_id"]].copy()
    for c in ["queue_in_ts", "start_ts", "end_ts"]:
        stage_log[c] = stage_log[c].dt.floor("min")

    # --- spool master with calendar dates
    spools_out = spools.copy()
    spools_out["release_date"] = [workhours_to_datetime(v, workdays).date() for v in spools_out["release_wh"]]
    spools_out["required_date"] = [workhours_to_datetime(v, workdays).date() for v in spools_out["required_wh"]]
    spools_out = spools_out.drop(columns=["release_wh", "required_wh"])

    welds_out = pd.DataFrame(weld_rows)
    welds_out["examined_method"] = np.where(
        ~welds_out["examined"], "VT only",
        np.where(welds_out["nps_in"] <= 2, "RT", np.where(welds_out["nps_in"] >= 12, "UT", "RT")))
    welds_out["final_result"] = "ACCEPTED"
    welds_out = welds_out.rename(columns={"repairs": "repair_count"})
    welds_out = welds_out[["weld_id", "spool_id", "nps_in", "joint_type", "welder_id",
                           "examined", "examined_method", "repair_count", "defect_type", "final_result"]]

    welders_out = pd.DataFrame(welders)[["welder_id"]]
    welders_out["qualified_process"] = ["GTAW/SMAW"] * N_WELDERS
    # Simplification: every welder is qualified on all three shop WPSs (CS, SS, LAS).
    welders_out["qualified_wps"] = "WPS-CS-01, WPS-SS-02, WPS-LAS-03"
    welders_out["years_experience"] = [9, 6, 1, 12, 4, 7, 3, 5]   # W-103 is the newest welder

    # Clean truth + dirty "as exported from the shop system" version
    out_dir.mkdir(parents=True, exist_ok=True)
    truth_dir = out_dir / "clean_reference"
    truth_dir.mkdir(exist_ok=True)
    stage_log.to_csv(truth_dir / "stage_log_clean.csv", index=False)
    spools_out.to_csv(truth_dir / "spools_clean.csv", index=False)

    dirty_log, dirty_spools = make_dirty(stage_log, spools_out, rng)
    dirty_log.to_csv(out_dir / "stage_log.csv", index=False)
    dirty_spools.to_csv(out_dir / "spools.csv", index=False)
    welds_out.to_csv(out_dir / "welds.csv", index=False)
    welders_out.to_csv(out_dir / "welders.csv", index=False)

    summarize(spools, log, welds_out, workdays)


# ---------------------------------------------------------------------------
# 8. SANITY SUMMARY (printed so you can check the scenario is realistic)
# ---------------------------------------------------------------------------

def summarize(spools, log, welds, workdays):
    print(f"Spools: {len(spools):,} | welds: {len(welds):,} | stage events: {len(log):,}")
    first_end = log["end_wh"].max()
    print(f"Release period: {workhours_to_datetime(spools.release_wh.min(), workdays):%d %b %Y}"
          f" -> {workhours_to_datetime(spools.release_wh.max(), workdays):%d %b %Y}; "
          f"last job finished {workhours_to_datetime(first_end, workdays):%d %b %Y}")

    log = log.copy()
    log["wait_h"] = log["start_wh"] - log["queue_in_wh"]
    log["proc_h"] = log["end_wh"] - log["start_wh"]
    horizon = log["end_wh"].max() - spools.release_wh.min()
    rows = []
    for st in STAGE_ORDER:
        g = log[log.stage == st]
        util = g["proc_h"].sum() / (CAPACITY[st] * horizon)
        rows.append({"stage": st, "events": len(g), "capacity": CAPACITY[st],
                     "mean_proc_h": g.proc_h.mean(), "mean_wait_h": g.wait_h.mean(),
                     "p90_wait_h": g.wait_h.quantile(0.9), "total_wait_h": g.wait_h.sum(),
                     "utilization": util})
    t = pd.DataFrame(rows)
    t["share_of_wait"] = t.total_wait_h / t.total_wait_h.sum()
    print("\nPer-stage summary (working hours; wait includes non-resource delays):")
    print(t.round(2).to_string(index=False))

    per_spool = log.groupby("spool_idx").agg(first=("queue_in_wh", "min"), last=("end_wh", "max"),
                                            proc=("proc_h", "sum"))
    per_spool["lead_h"] = per_spool["last"] - spools.loc[per_spool.index, "release_wh"].values
    # Late = finished on a later DATE than required_date (the CSV only stores dates).
    per_spool["late"] = [
        workhours_to_datetime(end, workdays).date()
        > workhours_to_datetime(spools.at[i, "required_wh"], workdays).date()
        for i, end in per_spool["last"].items()
    ]
    print(f"\nLead time (working days): mean {per_spool.lead_h.mean() / 8:.1f}, "
          f"median {per_spool.lead_h.median() / 8:.1f}, p90 {per_spool.lead_h.quantile(.9) / 8:.1f}")
    print(f"Value-added ratio (processing / lead time): {(per_spool.proc / per_spool.lead_h).mean():.1%}")
    print(f"Late vs required date: {per_spool.late.mean():.1%}")

    # Repair rate = welds repaired at least once / ALL welds (same definition as TWI).
    w = welds.assign(repaired=welds.repair_count > 0,
                     material=welds.spool_id.map(spools.set_index("spool_id").material_code))
    print(f"\nWelds picked for RT/UT: {w.examined.sum():,} ({w.examined.mean():.1%} of all welds)")
    print(f"Weld repair rate (repaired welds / all welds): {w.repaired.mean():.2%} "
          f"({w.repaired.sum()} of {len(w):,})")
    for key in ["material", "welder_id"]:
        table = w.groupby(key).repaired.agg(welds="size", repaired="sum", rate="mean")
        print(f"\nRepair rate by {key}:")
        print(table.round(3).to_string())
    fpy = 1 - (log[(log.stage == 'WELD') & (log.attempt > 1)].spool_idx.nunique() / len(spools))
    print(f"First-pass yield (spools with no weld repair): {fpy:.1%}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--out", type=Path, default=Path(__file__).resolve().parent.parent / "data")
    ap.add_argument("--weld-capacity", type=int, default=CAPACITY["WELD"],
                    help="what-if: number of welders allowed to weld at the same time (max 8)")
    args = ap.parse_args()
    CAPACITY["WELD"] = min(args.weld_capacity, N_WELDERS)
    main(args.seed, args.out)
