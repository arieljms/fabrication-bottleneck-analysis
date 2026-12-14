"""
whatif_seeds.py
===============
What happens with 6 welders vs 7 welders, repeated over 30 random seeds?

Why: the shop runs close to full, so a slightly bigger workload or slightly slower
welders changes the queue a lot. One dataset (one seed) is just one possible half
year. Running many seeds shows the typical result (median) and how far it can vary.

For every seed the script simulates the same spools twice (6 and 7 welders), so
each pair is a fair comparison. ALL DATA IS SYNTHETIC.

Run:
    python src/whatif_seeds.py
Writes data/whatif_30_seeds.csv (one row per seed and welder count).
"""

from pathlib import Path

import numpy as np
import pandas as pd

import generate_data as g

SEEDS = range(1, 31)          # fixed in advance, not picked by their results
MAIN_SEED = 42                # the seed of the main dataset, shown for comparison
CAPACITIES = [6, 7]

METRICS = {
    "late_pct": "Late spools (%)",
    "lead_days": "Mean lead time (working days)",
    "weld_util_pct": "Welder utilization (%)",
    "weld_wait_share_pct": "Welding share of all waiting (%)",
}


def run_once(seed: int, welders: int) -> dict:
    """Simulate one half year in memory and return its key numbers."""
    g.CAPACITY["WELD"] = welders
    rng = np.random.default_rng(seed)
    workdays = g.build_workdays(g.START_DATE, 400)
    spools = g.make_spools(rng, workdays)
    log_rows, _, _ = g.simulate(spools, rng, seed)
    log = pd.DataFrame(log_rows)

    finish = log.groupby("spool_idx").end_wh.max()      # sorted by spool index
    wait = log.start_wh - log.queue_in_wh
    weld = log[log.stage == "WELD"]
    horizon = log.end_wh.max() - spools.release_wh.min()

    def to_date(working_hour):
        return g.workhours_to_datetime(working_hour, workdays).date()

    late = [to_date(end) > to_date(due) for end, due in zip(finish, spools.required_wh)]

    return {
        "seed": seed,
        "welders": welders,
        "spools": len(spools),
        "late_pct": 100 * np.mean(late),
        "lead_days": (finish - spools.release_wh).mean() / g.HOURS_PER_DAY,
        "weld_util_pct": 100 * (weld.end_wh - weld.start_wh).sum() / (welders * horizon),
        "weld_wait_share_pct": 100 * wait[log.stage == "WELD"].sum() / wait.sum(),
    }


def describe(values: pd.Series) -> str:
    return f"{values.median():6.1f}  ({values.min():5.1f} to {values.max():5.1f})"


def main():
    results = pd.DataFrame([run_once(s, c) for s in SEEDS for c in CAPACITIES])
    out = Path(__file__).resolve().parent.parent / "data" / "whatif_30_seeds.csv"
    results.round(2).to_csv(out, index=False)

    main_runs = pd.DataFrame([run_once(MAIN_SEED, c) for c in CAPACITIES]).set_index("welders")

    print(f"{len(SEEDS)} seeds. Each cell: median (lowest to highest)\n")
    for column, label in METRICS.items():
        table = results.pivot(index="seed", columns="welders", values=column)
        print(label)
        for welders in CAPACITIES:
            below = (table[welders] < main_runs.at[welders, column]).sum()
            print(f"  {welders} welders   {describe(table[welders])}   "
                  f"seed {MAIN_SEED}: {main_runs.at[welders, column]:.1f} "
                  f"(above {below} of {len(SEEDS)} seeds)")
        # paired difference: same seed, so same spools, with and without the 7th welder
        print(f"  7 minus 6   {describe(table[7] - table[6])}\n")

    late = results.pivot(index="seed", columns="welders", values="late_pct")
    print(f"Spools per half year: {results.spools.min()} to {results.spools.max()}")
    print(f"Seeds with at least 25% late, 6 welders: {(late[6] >= 25).sum()} of {len(SEEDS)}")
    print(f"Seeds with less than 10% late, 6 welders: {(late[6] < 10).sum()} of {len(SEEDS)}")
    print(f"Saved per-seed results to {out}")


if __name__ == "__main__":
    main()
