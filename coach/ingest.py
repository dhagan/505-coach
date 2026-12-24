"""Format-neutral GPS normalization; source adapters are separate."""
from datetime import datetime, timezone
from math import isfinite, radians, sin, cos, asin, sqrt

def normalize(rows, source_id, gap_seconds=30):
    """Rows: utc ISO string, lat_deg, lon_deg. Return fixes and rejected rows."""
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
                              utc=t.astimezone(timezone.utc), lat_deg=lat, lon_deg=lon))
        except (ValueError, TypeError, KeyError, AttributeError, OverflowError) as exc:
            rejected.append(dict(ordinal=ordinal, reason=str(exc)))
    fixes.sort(key=lambda f: (f["utc"], f["ordinal"]))
    clean = []
    for f in fixes:
        if clean and f["utc"] == clean[-1]["utc"]:
            rejected.append(dict(ordinal=f["ordinal"], reason="duplicate timestamp; earliest source ordinal retained"))
        else:
            clean.append(f)
    edges = []
    for a, b in zip(clean, clean[1:]):
        dt = (b["utc"] - a["utc"]).total_seconds()
        p, q = radians(a["lat_deg"]), radians(b["lat_deg"])
        dlon = radians(b["lon_deg"] - a["lon_deg"])
        h = sin((q-p)/2)**2 + cos(p)*cos(q)*sin(dlon/2)**2
        metres = 2*6371008.8*asin(sqrt(max(0,min(1,h))))
        gap = dt > gap_seconds or abs(b['ordinal'] - a['ordinal']) != 1
        edges.append(dict(source_id=source_id, from_ordinal=a["ordinal"],
                          to_ordinal=b["ordinal"], seconds=dt, gap=gap,
                          gap_reason=('time threshold' if dt > gap_seconds else 'nonadjacent source records') if gap else None,
                          metres=None if gap else metres,
                          speed_mps=None if gap else metres/dt))
    return clean, edges, rejected
