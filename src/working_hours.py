"""
working_hours.py
Counts WORKING hours between two moments.

Working time is Monday-Friday 08:00-12:00 and 13:00-17:00, except Indonesian 2026
public holidays and cuti bersama.

Idea: give every moment a number, "working hours since 1 January 2026".
A duration is then simply  number(end) - number(start).
"""

import numpy as np
import pandas as pd

from generate_data import HOLIDAYS_2026      # one holiday list for the whole project

HOURS_PER_DAY = 8
FIRST_DAY = np.datetime64("2026-01-01")
HOLIDAYS = np.array(sorted(HOLIDAYS_2026), dtype="datetime64[D]")


def work_clock(times: pd.Series) -> pd.Series:
    """Working hours from 1 Jan 2026 up to each moment. Empty times stay empty."""
    times = pd.to_datetime(times)
    result = pd.Series(np.nan, index=times.index)
    known = times.dropna()
    if (known.dt.year != 2026).any():
        raise ValueError("The holiday list only covers 2026.")

    days = known.to_numpy().astype("datetime64[D]")
    # whole working days before this date (weekends and holidays are not counted)
    full_days = np.busday_count(FIRST_DAY, days, holidays=HOLIDAYS)
    # hours already worked on the date itself: morning (max 4) + afternoon (max 4)
    hour = (known.dt.hour + known.dt.minute / 60 + known.dt.second / 3600).to_numpy()
    today = np.clip(hour - 8, 0, 4) + np.clip(hour - 13, 0, 4)
    today = np.where(np.is_busday(days, holidays=HOLIDAYS), today, 0)

    result.loc[known.index] = full_days * HOURS_PER_DAY + today
    return result


def working_hours(start: pd.Series, end: pd.Series) -> pd.Series:
    """Working hours between two columns of timestamps."""
    return work_clock(end) - work_clock(start)
