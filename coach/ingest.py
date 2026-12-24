"""Format-neutral GPS normalization; source adapters are separate."""
from datetime import datetime, timezone
from math import isfinite, radians, sin, cos, asin, sqrt

def normalize(rows, source_id, gap_seconds=30):
    """Rows: utc ISO string, lat_deg, lon_deg. Return normalized fixes, supported/gap edges, and rejected rows."""
    if not source_id or not isfinite(gap_seconds) or gap_seconds <= 0:
        raise ValueError("invalid source or gap threshold")
    fixes, rejected = [], []
    for ordinal, row in enumerate(rows):
        try:
            t = datetime.fromisoformat(row["utc"].replace("Z", "+00:00"))
            if t.tzinfo is None:
                raise ValueError("timezone required")
            lat, lon = float(row["lat_deg"]), float(row["lon_deg"])
            if not (isfinite(lat) and isfinite(lon) and -90 <= lat <= 90 and -180 <= lon <= 180):
                raise ValueError("invalid coordinates")
            fixes.append(dict(source_id=source_id, ordinal=ordinal,
                              utc=t.astimezone(timezone.utc), lat_deg=lat, lon_deg=lon,
                              quality="valid"))
        except (ValueError, TypeError, KeyError, AttributeError, OverflowError) as exc:
            rejected.append(dict(ordinal=ordinal, reason=str(exc)))
    fixes.sort(key=lambda f: (f["utc"], f["ordinal"]))
    clean = []
    for f in fixes:
        if clean and f["utc"] == clean[-1]["utc"]:
            conflict = (f["lat_deg"], f["lon_deg"]) != (clean[-1]["lat_deg"], clean[-1]["lon_deg"])
            if conflict:
                clean[-1]["quality"] = "ambiguous_duplicate"
            rejected.append(dict(ordinal=f["ordinal"], reason=(
                "conflicting duplicate timestamp; earliest source ordinal retained as ambiguous"
                if conflict else "duplicate timestamp; earliest source ordinal retained"
            )))
        else:
            clean.append(f)
    edges = []
    for a, b in zip(clean, clean[1:]):
        dt = (b["utc"] - a["utc"]).total_seconds()
        p, q = radians(a["lat_deg"]), radians(b["lat_deg"])
        dlon = radians(b["lon_deg"] - a["lon_deg"])
        h = sin((q-p)/2)**2 + cos(p)*cos(q)*sin(dlon/2)**2
        metres = 2*6371008.8*asin(sqrt(max(0,min(1,h))))
        if a["quality"] != "valid" or b["quality"] != "valid":
            gap_reason = "conflicting duplicate timestamp"
        elif dt > gap_seconds:
            gap_reason = "time threshold"
        elif abs(b["ordinal"] - a["ordinal"]) != 1:
            gap_reason = "nonadjacent source records"
        else:
            gap_reason = None
        gap = gap_reason is not None
        edges.append(dict(source_id=source_id, from_ordinal=a["ordinal"],
                          to_ordinal=b["ordinal"], seconds=dt, gap=gap,
                          gap_reason=gap_reason,
                          metres=None if gap else metres,
                          speed_mps=None if gap else metres/dt))
    return clean, edges, rejected
