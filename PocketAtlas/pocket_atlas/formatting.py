"""
formatting.py
-------------
Turns raw numbers into text people can read at a glance.
Pure functions with no GUI code, so they are easy to unit-test.
"""


def with_commas(number):
    """83240525 -> '83,240,525'. Floats are rounded first."""
    if number is None:
        return "Unknown"
    return f"{round(number):,}"


def easy_number(number):
    """A rounded version for the line under a big number.

    83240525 -> '≈ 83.2 million', 1402112000 -> '≈ 1.4 billion',
    357114 -> '≈ 357 thousand', 512 -> '512'.
    """
    if number is None:
        return "Unknown"
    value = float(number)
    for size, word in ((1e9, "billion"), (1e6, "million"), (1e3, "thousand")):
        if abs(value) >= size:
            scaled = value / size
            text = f"{scaled:.1f}" if scaled < 100 else f"{scaled:.0f}"
            return f"≈ {text.rstrip('0').rstrip('.') if '.' in text else text} {word}"
    return f"{value:.0f}"


def area_text(area):
    """357114 -> '357,114 km²'. Very small places keep one decimal."""
    if area is None:
        return "Unknown"
    if area < 10:
        return f"{area:.1f} km²"
    return f"{with_commas(area)} km²"


def density_text(density):
    """233.09 -> '233 people / km²'; 0.03 -> '0.03 people / km²'."""
    if density is None:
        return "Unknown"
    if density < 1:
        return f"{density:.2f} people / km²"
    if density < 10:
        return f"{density:.1f} people / km²"
    return f"{with_commas(density)} people / km²"


def times_text(ratio):
    """How many times bigger, in words a person would say: 70.4 -> 'about 70×'."""
    if ratio >= 10:
        return f"about {round(ratio):,}×"
    return f"about {ratio:.1f}×".replace(".0×", "×")


def coordinates_text(lat, lon):
    """(51, 9) -> '51.0°N 9.0°E'."""
    if lat is None or lon is None:
        return "Unknown"
    ns = "N" if lat >= 0 else "S"
    ew = "E" if lon >= 0 else "W"
    return f"{abs(lat):.1f}°{ns} {abs(lon):.1f}°{ew}"


def join_list(items, limit=3):
    """['A', 'B', 'C', 'D'] -> 'A, B, C +1 more'. Empty -> 'None'."""
    items = [i for i in items if i]
    if not items:
        return "None"
    shown = ", ".join(items[:limit])
    extra = len(items) - limit
    return f"{shown} +{extra} more" if extra > 0 else shown
