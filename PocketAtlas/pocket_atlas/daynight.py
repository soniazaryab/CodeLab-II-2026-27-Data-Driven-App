"""
Decides whether the app uses its Day or Night colours.

Auto mode follows the computer's clock: Day from 06:00 to 17:59 and Night
from 18:00 to 05:59 (datetime.datetime.now().hour).
"""

import datetime

MODES = ("auto", "day", "night")
DAY_STARTS, NIGHT_STARTS = 6, 18


def mode_for_hour(hour):
    """6-17 -> 'day', anything else -> 'night'."""
    return "day" if DAY_STARTS <= hour < NIGHT_STARTS else "night"


def resolve(setting, now=None):
    """The colours to use for a setting of 'auto', 'day' or 'night'."""
    if setting in ("day", "night"):
        return setting
    now = now or datetime.datetime.now()
    return mode_for_hour(now.hour)
