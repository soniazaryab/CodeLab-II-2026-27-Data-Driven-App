"""
facts.py
--------
Builds the explorer's bite-sized notes from the real numbers, e.g.
"Germany has about 233 people per km² – about 4× the world average".

Every fact is calculated from the data REST Countries returned; nothing is
made up. Pure functions, so they are unit-tested.
"""

from pocket_atlas import formatting


def _ordinal(n):
    """1 -> '1st', 2 -> '2nd', 11 -> '11th', 23 -> '23rd'."""
    if 10 <= n % 100 <= 20:
        suffix = "th"
    else:
        suffix = {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suffix}"


def country_facts(country, index=None):
    """A list of short facts about one country, most interesting first."""
    facts = []
    density = country.density
    if density is not None:
        line = f"{country.name} has about {formatting.density_text(density).replace(' / ', ' per ')}"
        world = index.world_density() if index else None
        if world:
            ratio = density / world
            if ratio >= 1.5:
                line += f" – {formatting.times_text(ratio)} the world average!"
            elif ratio <= 0.67:
                line += f" – the world average is {formatting.times_text(1 / ratio)} more crowded."
            else:
                line += " – close to the world average."
        facts.append(line)

    if index:
        position, total = index.rank(country, "population")
        if position:
            facts.append(f"By population it's the {_ordinal(position)} biggest of {total} places in the atlas.")
        position, total = index.rank(country, "area")
        if position and position <= 30:
            facts.append(f"By land area it's the {_ordinal(position)} largest in the world.")

    if country.borders:
        count = len(country.borders)
        facts.append(f"{country.name} shares a border with {count} {'country' if count == 1 else 'countries'}. "
                     "Click one below to travel there!")
    elif country.complete:
        facts.append(f"{country.name} has no land borders – you'd need a boat or a plane to leave!")

    if country.landlocked:
        facts.append(f"{country.name} is landlocked: no coastline at all.")
    if country.drives_on == "left":
        facts.append(f"Look the other way! In {country.name} people drive on the left.")
    if len(country.timezones) >= 3:
        facts.append(f"{country.name} stretches across {len(country.timezones)} time zones.")
    if len(country.languages) >= 3:
        facts.append(f"{len(country.languages)} official languages, including {country.languages[0]}.")
    if len(country.capitals) > 1:
        facts.append(f"{country.name} has {len(country.capitals)} capitals: {', '.join(country.capitals)}.")
    if not facts:
        facts.append(f"{country.name} is in {country.region_text}.")
    return facts


def compare_facts(a, b):
    """A short note comparing two countries, using population and area."""
    if not a.population or not b.population:
        return f"Here's {a.name} next to {b.name}."
    bigger, smaller = (a, b) if a.population >= b.population else (b, a)
    difference = bigger.population - smaller.population
    people = formatting.easy_number(difference).replace("≈ ", "")
    if a.area and b.area:
        size_ratio = max(a.area, b.area) / min(a.area, b.area)
        if size_ratio < 1.25:
            return f"Almost the same size – but {bigger.name} fits in about {people} more people!"
        larger = a if a.area > b.area else b
        return (f"{larger.name} is {formatting.times_text(size_ratio)} bigger, "
                f"and {bigger.name} has about {people} more people.")
    return f"{bigger.name} has about {people} more people."


def bar_widths(value_a, value_b):
    """Bar lengths as fractions (0-1) of the larger value. Missing values give 0."""
    a, b = value_a or 0, value_b or 0
    largest = max(a, b)
    if largest <= 0:
        return 0.0, 0.0
    return a / largest, b / largest
