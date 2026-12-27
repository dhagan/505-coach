"""Which built races have to be built again, because their wind, tide or tracks have arrived or changed since.

    python -m coach.due WEATHER_FOLDER RACE_FOLDER TRACKS [RACE_FOLDER TRACKS ...]      prints "folder name: why" for each one
"""
import argparse
import json
from pathlib import Path

from .race import Stop, read_manifest, weather_changed


def tracks_changed(folder, tracks):
    """Are the good tracks there now not the ones this race was built from? A damaged one counts only once a good copy is there."""
    built = json.loads((folder / "fleet_inventory.json").read_text(encoding="utf-8"))["tracks"]
    here = read_manifest(tracks, sorted(Path(tracks).glob("*.kml.gz")))[0]
    return {(t["source_file"], t["manifest_content_sha256"]) for t in built} != {(r["source_kml_gz"], r["source_sha256"].lower()) for r in here}


def due(pairs, weather):
    out = []
    for folder, tracks in pairs:
        folder = Path(folder)
        try:
            why = "its tracks have changed" if tracks_changed(folder, tracks) else "its wind or tide files are new" if weather_changed(folder, weather) else None
        except (OSError, ValueError, KeyError, TypeError, IndexError, ArithmeticError, Stop):
            why = "its files could not be read"
        if why:
            out.append(f"{folder.name}: {why}")
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("weather", type=Path, help="the folder of wind and tide files the races are built with")
    p.add_argument("pairs", nargs="+", help="a built race folder and its tracks folder, for each race")
    a = p.parse_args()
    for line in due(zip(a.pairs[::2], a.pairs[1::2]), a.weather):
        print(line)


if __name__ == "__main__":
    main()
