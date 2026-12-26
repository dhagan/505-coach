"""One way to turn time into boat lengths, for every debrief answer.

The owner's rule is that gains and losses are given in boat lengths. A time is worth the
ground we made good along the leg in that time, at our own average rate on that leg:
straight up or down the wind on beats and runs, along the leg elsewhere. Tack, gybe and
rounding losses are already measured that way, so the figures can be set side by side.
"""
BL = 5.05
BASIS = "Lengths are ground made good at our own rate on that leg."


def rate(places, sail, leg):
    """Metres made good a second on one leg, or None where the leg or our time on it is not measured."""
    places = places or {}
    info = next((x for x in places.get("legs", []) if x.get("leg") == leg), None)
    mine = next((x for x in places.get("boat_legs", []) if x.get("sail") == sail and x.get("leg") == leg), None)
    if not info or not info.get("length_m"):
        return None
    if mine and mine.get("ladder_us"):
        seconds = (mine["ladder_us"][-1] - mine["ladder_us"][0]) / 1e6
    else:                                                 # a GPS gap inside the leg does not move its two ends
        at = {x["control"]: x["utc_us"] for x in places.get("mark_places", []) if x.get("sail") == sail}
        if leg - 1 not in at or leg not in at:
            return None
        seconds = (at[leg] - at[leg - 1]) / 1e6
    return info["length_m"] / seconds if seconds > 0 else None


def metres(places, sail, leg, seconds):
    pace = rate(places, sail, leg)
    return None if pace is None else seconds * pace


def lengths(places, sail, leg, seconds):
    m = metres(places, sail, leg, seconds)
    return None if m is None else m / BL


def spot(places, sail, us):
    """Where a boat was, as "leg 5, 45% in, 640 m to the mark", made good along the leg. None if not known.

    Read between the boat's own times at each even step of the leg, so it needs no track.
    """
    legs = {x["leg"]: x.get("length_m") for x in (places or {}).get("legs", [])}
    for row in (places or {}).get("boat_legs", []):
        steps = row.get("ladder_us")
        if row.get("sail") != sail or not steps or not steps[0] <= us <= steps[-1] or not legs.get(row["leg"]):
            continue
        i = next(n for n in range(len(steps) - 1) if us <= steps[n + 1])
        share = (i + (us - steps[i]) / (steps[i + 1] - steps[i])) / (len(steps) - 1)
        return f"leg {row['leg']}, {share:.0%} in, {(1 - share) * legs[row['leg']]:.0f} m to the mark"
    return None
