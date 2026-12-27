#!/bin/sh
# The one way to run the analysis. No AI: plain Python and fixed rules. See RUNBOOK.md.
set -u
cd "$(dirname "$0")" || exit 1

usage() {
    cat <<'T'
Usage: sh run.sh [options] [step ...]

Steps, in this order. With none given, all but fetch run:
  fetch     get new races from TracTrac. With -N it runs by itself if EVENT_PAGE is set
  weather   get the wind and tide files ready (skipped if already done)
  build     build each race, twice, so races can be compared
  check     follow every answer back to its GPS points
  report    write the short report, the tracks, where the winners went, the questions page and the dashboard

  test      run the project's own tests. Only when asked for

Options:
  -b "USA 1"  the report for another boat. If the races are built, add "report": it takes seconds
  -N          nightly: build only races that have tracks and are not built yet, then report on every race built
  -r "1 10"   only these races
  -1          one pass instead of two
  -c FILE     another settings file
  -o NAME     where to write the report, without .html or .pdf
  -n          show what would run, and stop
  -h          this help
T
}

CONF=""; ASK_BOAT=""; ASK_RACES=""; ASK_PASSES=""; ASK_REPORT=""; DRY=no; NIGHT=no
while getopts "b:r:N1c:o:nh" opt; do
    case $opt in
        b) ASK_BOAT=$OPTARG ;;
        N) NIGHT=yes ;;
        r) ASK_RACES=$OPTARG ;;
        1) ASK_PASSES=1 ;;
        c) CONF=$OPTARG ;;
        o) ASK_REPORT=$OPTARG ;;
        n) DRY=yes ;;
        h) usage; exit 0 ;;
        *) usage; exit 2 ;;
    esac
done
shift $((OPTIND - 1))
STEPS=$*
for s in $STEPS; do
    case $s in fetch|weather|build|check|report|test) ;; *) echo "Unknown step: $s"; usage; exit 2 ;; esac
done

. ./config/run.conf
if [ -n "$CONF" ]; then
    [ -f "$CONF" ] || { echo "No settings file at $CONF"; exit 2; }
    case $CONF in /*) . "$CONF" ;; *) . "./$CONF" ;; esac
elif [ -f .private/run.conf ]; then
    CONF=.private/run.conf
    . ./.private/run.conf
fi
if [ -z "$STEPS" ]; then
    STEPS="weather build check report"
    [ $NIGHT = no ] || [ -z "${EVENT_PAGE:-}" ] || STEPS="fetch $STEPS"
fi
BOAT=${ASK_BOAT:-${BOAT:-}}
REPORT=${REPORT:-$OUT/reports/summary}
[ -z "$BOAT" ] || REPORT=$(dirname "$REPORT")/$(echo "$BOAT" | tr 'A-Z ' 'a-z-')
PASSES=${ASK_PASSES:-$PASSES}; REPORT=${ASK_REPORT:-$REPORT}

if [ -z "$PYTHON" ]; then
    for p in python3 python py; do "$p" -c 'import sys; sys.exit(sys.version_info < (3, 11))' >/dev/null 2>&1 && { PYTHON=$p; break; }; done
fi
[ -n "$PYTHON" ] || { echo "Python 3.11 or newer was not found. Install it, or set PYTHON in .private/run.conf."; exit 1; }

fill() { echo "$1" | sed "s/{n}/$2/g"; }
tracks() { echo "$TRACKS_ROOT/$(fill "$TRACKS_DIR" "$1")"; }
folder() { echo "$OUT/races/$REGATTA-race-$1"; }
course() { for f in "$TRACKS_ROOT"/$(fill "$COURSE_FILE" "$1"); do [ -f "$f" ] && { echo "$f"; return; }; done; }
LOGS=$OUT/logs; FAILED=""

# Remember how each step went, for the dashboard: step|ok or failed|seconds|when it ended
remember() {
    { [ ! -f "$LOGS/last-run.txt" ] || grep -v "^$1|" "$LOGS/last-run.txt"; echo "$1|$2|$3|$(date -u '+%Y-%m-%d %H:%M UTC')"; } >"$LOGS/last-run.new"
    mv "$LOGS/last-run.new" "$LOGS/last-run.txt"
}

fetch() {
    [ -n "${EVENT_PAGE:-}" ] || { echo "Tracks:   set EVENT_PAGE in .private/run.conf first."; FAILED="$FAILED fetch"; return; }
    if "$PYTHON" -m coach.fetch "$EVENT_PAGE" "$TRACKS_ROOT" "$FETCH_TOOLS" ${FETCH_PYTHON:+--python "$FETCH_PYTHON"} >"$LOGS/fetch.log" 2>&1; then echo "Tracks:   $(grep "New races" "$LOGS/fetch.log")"
    else echo "Tracks:   not everything arrived, see $LOGS/fetch.log. Carrying on with what is here."; FAILED="$FAILED fetch"; fi
}

case " $STEPS " in *" fetch "*)
    if [ $DRY = no ]; then
        mkdir -p "$LOGS"; began=$(date +%s); fetch
        case $FAILED in *fetch*) went=failed ;; *) went=ok ;; esac
        remember fetch $went $(($(date +%s) - began))
        [ "$STEPS" != fetch ] || { [ $went = ok ]; exit; }
    fi ;;
esac

if [ -n "$STANDINGS" ] && [ ! -f "$STANDINGS" ]; then echo "No standings file at $STANDINGS."; exit 1; fi
# built N: is it built, with the standings we have now?
built() { [ -f "$(folder "$1")/debrief.json" ] && { [ -z "$STANDINGS" ] || cmp -s "$STANDINGS" "$(folder "$1")/inputs/standings.csv"; }; }

RACES=${ASK_RACES:-$RACES}
if [ $NIGHT = yes ] || [ -z "$RACES" ]; then            # only the races that have arrived
    have=""
    for n in ${RACES:-$(seq 1 40)}; do
        [ -d "$(tracks "$n")" ] && [ -n "$(course "$n")" ] && have="$have $n"
    done
    RACES=${have# }
    if [ -z "$RACES" ]; then
        echo "No race has tracks and a course file yet under $TRACKS_ROOT."
        [ $DRY = yes ] && [ -n "${EVENT_PAGE:-}" ] && exit 0; exit 1
    fi
fi
BUILD=$RACES
if [ $NIGHT = yes ]; then
    new=""; for n in $RACES; do built "$n" || new="$new $n"; done
    BUILD=${new# }; PASSES=1
fi

echo "Settings: config/run.conf${CONF:+, then $CONF}"
[ -z "$BOAT" ] || echo "Boat:     $BOAT"
echo "Races:    $RACES"
[ $NIGHT = no ] || echo "New:      ${BUILD:-none}"
echo "Steps:    $STEPS"
echo "Passes:   $PASSES"
echo "Report:   $REPORT.html"
for s in $STEPS; do
    case $s in build|check|report) for n in $RACES; do
        [ -d "$(tracks "$n")" ] || { echo "No tracks for race $n at $(tracks "$n"). Set TRACKS_ROOT in .private/run.conf."; exit 1; }
        [ -n "$(course "$n")" ] || { echo "No course file for race $n under $TRACKS_ROOT."; exit 1; }
    done; break ;; esac
done
if [ $DRY = yes ]; then "$PYTHON" -m coach.settings --check || exit 1; exit 0; fi
"$PYTHON" -m coach.settings || { echo "Fix config/coach.conf and run again."; exit 1; }
mkdir -p "$LOGS"

weather() {
    if [ -d .private/environment ] && [ $NIGHT = no ]; then echo "Weather:  already done. Delete .private/environment to do it again."; return; fi
    rm -rf .private/weather.new .private/environment.new; mkdir -p .private/weather.new
    for d in $WEATHER_DIRS; do
        [ -d "$d" ] || { echo "Weather:  no folder at $d. The debrief will say what is missing."; continue; }
        find "$d" -type f \( -name '*.csv' -o -name 'current-*.json' \) -exec cp {} .private/weather.new/ \;
    done
    if "$PYTHON" -m coach.environment_batch "$WEATHER_LIST" .private/weather.new .private/environment.new >"$LOGS/weather.log" 2>&1; then
        rm -rf .private/environment; mv .private/environment.new .private/environment
        echo "Weather:  done"
    else
        rm -rf .private/environment.new; echo "Weather:  FAILED, see $LOGS/weather.log"; FAILED="$FAILED weather"
    fi
    rm -rf .private/weather.new
}

build() {
    pass=1
    while [ "$pass" -le "$PASSES" ]; do
        for n in $BUILD; do
            if "$PYTHON" -m coach.race "$(tracks "$n")" "$(course "$n")" --folder "$(folder "$n")" ${OUR_BOAT:+--boat "$OUR_BOAT"} \
                ${GATE_BOAT:+--gate-boat "$GATE_BOAT"} ${STANDINGS:+--standings "$STANDINGS"} >"$LOGS/race-$n.log" 2>&1; then
                "$PYTHON" -m coach.settings --built >"$(folder "$n")/settings.txt"
                echo "Race $n:   pass $pass of $PASSES done. $(grep Took "$LOGS/race-$n.log")"
            else
                echo "Race $n:   FAILED, see $LOGS/race-$n.log"; FAILED="$FAILED race-$n"
            fi
        done
        pass=$((pass + 1))
    done
}

check() {
    for n in $BUILD; do
        r=$(folder "$n"); rm -f "$r/evidence.json"
        "$PYTHON" -m coach.evidence "$r" "$(tracks "$n")" --habits "$OUT/races/habits.json" --json "$r/evidence.json" >"$LOGS/check-$n.log" 2>&1
        if [ $? -eq 0 ] && tail -1 "$LOGS/check-$n.log" | grep -q PASS; then echo "Race $n:   every answer traces back to its GPS points"
        else echo "Race $n:   CHECK FAILED, see $LOGS/check-$n.log"; FAILED="$FAILED check-$n"; fi
    done
}

# page MODULE LABEL NAME ARGUMENTS: write one page and say where it is
page() {
    module=$1; label=$2; out=$REPORT${3:+-$3}.html; log=$LOGS/$module.log; shift 3
    rm -f "$out"
    [ $module = winners ] || set -- "$@" ${BOAT:+--boat "$BOAT"}
    if "$PYTHON" -m "coach.$module" "$out" "$@" >"$log" 2>&1; then echo "$label $out"
    else echo "$label FAILED, see $log"; FAILED="$FAILED $module"; fi
}

report() {
    mkdir -p "$(dirname "$REPORT")"; rm -f "$REPORT.html" "$REPORT.pdf"
    whole=""
    for n in $RACES; do
        if [ -f "$(folder "$n")/debrief.json" ] && [ -f "$(folder "$n")/courseside.json" ]; then whole="$whole $n"
        else echo "Race $n:   left out of the report, as it isn't built. See $LOGS/race-$n.log"; case "$FAILED " in *" race-$n "*) ;; *) FAILED="$FAILED race-$n" ;; esac; fi
    done
    RACES=${whole# }
    [ -n "$RACES" ] || { echo "Report:   nothing to report on yet."; return; }
    old=""; now=$("$PYTHON" -m coach.settings --built)
    for n in $RACES; do [ "$(cat "$(folder "$n")/settings.txt" 2>/dev/null)" = "$now" ] || old="$old $n"; done
    [ -z "$old" ] || echo "Note:     built with other settings, so build again: sh run.sh -r \"${old# }\" build"
    set --; for n in $RACES; do set -- "$@" "$(folder "$n")" "$(tracks "$n")" "$(folder "$n")/inputs/course.json"; done
    if ! "$PYTHON" -m coach.index "$@" >"$LOGS/pieces.log" 2>&1; then echo "Pieces:   FAILED, see $LOGS/pieces.log"; FAILED="$FAILED report"; return; fi
    page trackview "Tracks:  " tracks "$@"
    page trackview "Tracks:  " tracks-paper --paper "$@"
    set --; for n in $RACES; do set -- "$@" "$(folder "$n")" "$(tracks "$n")"; done
    page summary "Report:  " "" "$@"
    page winners "Winners: " winners "$@"
    set --; for n in $RACES; do set -- "$@" "$(folder "$n")"; done
    page questions "Questions:" questions "$@"
    [ "$PDF" = no ] && return
    if [ -z "$CHROME" ]; then
        for c in google-chrome chromium chromium-browser chrome msedge "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" \
                 "/c/Program Files/Google/Chrome/Application/chrome.exe" "/c/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"; do
            command -v "$c" >/dev/null 2>&1 && { CHROME=$c; break; }
        done
    fi
    [ -n "$CHROME" ] || { echo "PDF:      no browser found. Open the report and print it to PDF."; return; }
    here=$(pwd -W 2>/dev/null || pwd)
    case $REPORT in /*) out=$REPORT ;; *) out=$here/$REPORT ;; esac
    for x in "" "-tracks" "-winners"; do
        from=$out$x.html; [ "$x" != "-tracks" ] || from=$out-tracks-paper.html
        rm -f "$REPORT$x.pdf"
        [ -f "$from" ] || continue
        "$CHROME" --headless --disable-gpu ${CHROME_FLAGS:-} --no-pdf-header-footer --print-to-pdf="$out$x.pdf" "file://$from" >"$LOGS/pdf$x.log" 2>&1
        [ -s "$REPORT$x.pdf" ] && echo "PDF:      $REPORT$x.pdf" || echo "PDF:      $REPORT$x.pdf not made, see $LOGS/pdf$x.log. Open the page and print it instead."
    done
}

for s in weather build check report test; do
    case " $STEPS " in *" $s "*)
        before=$FAILED; began=$(date +%s)
        if [ $s = test ]; then "$PYTHON" -m unittest discover -s tests || FAILED="$FAILED tests"; else $s; fi
        [ "$before" = "$FAILED" ] && went=ok || went=failed
        remember $s $went $(($(date +%s) - began)) ;;
    esac
done
"$PYTHON" -m coach.status "$OUT/races" >"$LOGS/status.log" 2>&1 && echo "Dashboard: $OUT/races/status.html" || FAILED="$FAILED dashboard"
if [ -n "$FAILED" ]; then echo "Finished with problems:$FAILED"; exit 1; fi
echo "Finished."
