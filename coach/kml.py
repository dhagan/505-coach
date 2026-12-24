"""Read original timestamped KML Point placemarks without modifying source."""
import gzip
import hashlib
import xml.etree.ElementTree as ET
from pathlib import Path

def read_kml(path):
    raw = Path(path).read_bytes()
    xml = gzip.decompress(raw) if raw.startswith(b'\x1f\x8b') else raw
    root = ET.fromstring(xml)
    rows = []
    for placemark in root.findall('.//{*}Placemark'):
        stamp = placemark.findtext('./{*}TimeStamp/{*}when')
        for point in placemark.findall('.//{*}Point'):
            coords = (point.findtext('./{*}coordinates') or '').strip().split(',')
            rows.append(dict(utc=stamp, lon_deg=coords[0] if coords else None,
                             lat_deg=coords[1] if len(coords)>1 else None,
                             raw_coordinates=','.join(coords)))
    if not rows:
        raise ValueError("No KML Point placemarks; unsupported or empty track")
    return dict(file_sha256=hashlib.sha256(raw).hexdigest(),
                content_sha256=hashlib.sha256(xml).hexdigest(),
                point_count=len(rows), rows=rows)
