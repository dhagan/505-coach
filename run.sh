#!/bin/sh
# The one way to run the analysis. No AI: plain Python and fixed rules. See RUNBOOK.md.
set -u
cd "$(dirname "$0")" || exit 1

usage() {
    cat <<'T'
Usage: sh run.sh [options] [step ...]

Steps, in this order. With none given, all but fetch run:
  fetch     get new races from TracTrac. With -N it runs by itself if EVENT_PAGE is set
  weather   get the wind and tide files ready, new ones too. Drop a new day's file in the weather folder in OUT
  build     build each race, twice, so each one knows about all the others
  check     follow every answer back to its GPS points
  report    write the short report, the tracks, where the winners went, the questions page and the dashboard

  test      run the project's own tests. Only when asked for

Options:
  -b "USA 1"  the report for another boat. If the races are built, add "report": it takes seconds
  -N          nightly: build only what is new, then report on every race built. Finds new races by itself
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
# The number of every race that has a tracks folder
found() {
    before=${TRACKS_DIR%%"{n}"*}; after=${TRACKS_DIR##*"{n}"}
    for d in "$TRACKS_ROOT/$before"*"$after"; do [ -d "$d" ] && { d=${d#"$TRACKS_ROOT/$before"}; echo "${d%"$after"}"; }; done | grep '^[1-9][0-9]*$'
}
in_order() { printf '%s\n' "$@" | sort -n -u | tr '\n' ' ' | sed 's/^ *//; s/ *$//'; }
course() { for f in "$TRACKS_ROOT"/$(fill "$COURSE_FILE" "$1"); do [ -f "$f" ] && { echo "$f"; return; }; done; }
# Is it built, with the standings we have now? settings.txt is written last, so a build that broke does not count
built() { [ -f "$(folder "$1")/settings.txt" ] && { [ -z "$STANDINGS" ] || cmp -s "$STANDINGS" "$(folder "$1")/inputs/standings.csv"; }; }
LOGS=$OUT/logs; FAILED=""
failed() { case " $FAILED " in *" $1 "*) ;; *) FAILED="$FAILED $1" ;; esac; }      # each name once

# Only one run at a time: two would write over each other's files
LOCK=$OUT/run.lock
lock() {
    mkdir -p "$OUT"
    if ! mkdir "$LOCK" 2>/dev/null; then
        other=$(cat "$LOCK/pid" 2>/dev/null)
        if [ -z "$other" ] || kill -0 "$other" 2>/dev/null; then
            echo "Another run is still going (process ${other:-not known}). Nothing was started. Wait for it to finish."
            echo "If you are sure none is running, delete the folder $LOCK and run this again."; exit 1
        fi
        echo "The last run was cut off before it finished. Carrying on from what is here."
    fi
    echo $$ >"$LOCK/pid"
    trap 'rm -rf "$LOCK"' EXIT
    trap 'exit 130' HUP INT TERM
}
[ $DRY = yes ] || lock

# Remember how each step went, for the dashboard: step|ok or failed|seconds|when it ended
remember() {
    { [ ! -f "$LOGS/last-run.txt" ] || grep -v "^$1|" "$LOGS/last-run.txt"; echo "$1|$2|$3|$(date -u '+%Y-%m-%d %H:%M UTC')"; } >"$LOGS/last-run.new"
    mv "$LOGS/last-run.new" "$LOGS/last-run.txt"
}

fetch() {
    [ -n "${EVENT_PAGE:-}" ] || { echo "Tracks:   set EVENT_PAGE in .private/run.conf first."; failed "fetch"; return; }
    if "$PYTHON" -m coach.fetch "$EVENT_PAGE" "$TRACKS_ROOT" "$FETCH_TOOLS" ${FETCH_PYTHON:+--python "$FETCH_PYTHON"} >"$LOGS/fetch.log" 2>&1; then echo "Tracks:   $(grep "New races" "$LOGS/fetch.log")"
    else echo "Tracks:   not everything arrived, see $LOGS/fetch.log. Carrying on with what is here."; failed "fetch"; fi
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
RACES=${ASK_RACES:-$RACES}
if [ $NIGHT = yes ] || [ -z "$RACES" ]; then            # every race that has arrived
    [ -n "$ASK_RACES" ] || RACES=$(in_order $RACES $(found))
    have=""
    for n in $RACES; do
        [ -d "$(tracks "$n")" ] || continue
        [ -n "$(course "$n")" ] || { echo "Race $n:   LEFT OUT, it has tracks but no course file under $TRACKS_ROOT"; failed "race-$n"; continue; }
        have="$have $n"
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
    BUILD=${new# }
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
    set --; for n in $RACES; do c=$(course "$n"); [ -z "$c" ] || set -- "$@" "$c"; done
    "$PYTHON" -m coach.weather "$WEATHER_LIST" "$OUT/weather-list.json" "$OUT/environment" $WEATHER_DIRS "$OUT/weather" \
        --download "${WEATHER_GET:-}" --courses "$@" >"$LOGS/weather.log" 2>&1
    went=$?
    case $went in 0|3) sed 's/^/Weather:  /' "$LOGS/weather.log" ;; *) echo "Weather:  FAILED, see $LOGS/weather.log" ;; esac
    [ $went -eq 0 ] || failed "weather"
}

# Races whose wind or tracks arrived after they were built have to be built again
late_files() {
    set --; for n in $RACES; do ! built "$n" || set -- "$@" "$(folder "$n")" "$(tracks "$n")"; done
    [ $# -gt 0 ] || return
    "$PYTHON" -m coach.due "$OUT/environment" "$@" >"$LOGS/due.log" 2>&1 || { echo "Build:    could not tell which races have new files, see $LOGS/due.log"; failed "build"; return; }
    for n in $RACES; do
        late=$(sed -n "s/^$(basename "$(folder "$n")"): //p" "$LOGS/due.log")
        [ -z "$late" ] || { echo "Race $n:   $late, so it is built again"; BUILD=$(in_order $BUILD "$n"); }
    done
}

# Why a race did not build, in one line
why() {
    line=$(sed -n '/^Did not work:/,/^$/s/^  - //p' "$1" | head -1)
    [ -n "$line" ] || line=$(grep -v '^ *$' "$1" | tail -1)
    echo "$line"
}

build_race() {
    log=$LOGS/race-$1.log; mkdir -p "$(folder "$1")"; rm -f "$(folder "$1")/settings.txt"
    if "$PYTHON" -m coach.race "$(tracks "$1")" "$(course "$1")" --folder "$(folder "$1")" --environment "$OUT/environment" \
        ${OUR_BOAT:+--boat "$OUR_BOAT"} ${GATE_BOAT:+--gate-boat "$GATE_BOAT"} ${STANDINGS:+--standings "$STANDINGS"} >"$log" 2>&1; then
        "$PYTHON" -m coach.settings --built >"$(folder "$1")/settings.txt"
        echo "Race $1:   pass $pass of $PASSES done. $(grep Took "$log")"
        [ "$pass" -gt 1 ] || sed -n "s/^  - Left out/Race $1:   PART MISSING, left out/p" "$log"
    else
        echo "Race $1:   FAILED: $(why "$log")"
        echo "          The other races carry on. More in $log"; failed "race-$1"
    fi
}

build() {
    [ $NIGHT = no ] || late_files
    pass=1; list=$BUILD
    while [ "$pass" -le "$PASSES" ]; do
        for n in $list; do
            [ "$pass" -gt 1 ] && ! built "$n" || build_race "$n"
        done
        # At night the last one built already knew about all the others
        [ $NIGHT = no ] || case $list in *" "*) list=${list% *} ;; *) list="" ;; esac
        pass=$((pass + 1))
    done
}

check() {
    for n in $BUILD; do
        built "$n" || continue                # it has been named already
        r=$(folder "$n"); rm -f "$r/evidence.json"
        "$PYTHON" -m coach.evidence "$r" "$(tracks "$n")" --habits "$OUT/races/habits.json" --json "$r/evidence.json" >"$LOGS/check-$n.log" 2>&1
        if [ $? -eq 0 ] && tail -1 "$LOGS/check-$n.log" | grep -q PASS; then echo "Race $n:   every answer traces back to its GPS points"
        else echo "Race $n:   CHECK FAILED, see $LOGS/check-$n.log"; failed "check-$n"; fi
    done
}

# page MODULE LABEL NAME ARGUMENTS: write one page and say where it is
page() {
    module=$1; label=$2; out=$REPORT${3:+-$3}.html; log=$LOGS/$module.log; shift 3
    rm -f "$out"
    [ $module = winners ] || set -- "$@" ${BOAT:+--boat "$BOAT"}
    if "$PYTHON" -m "coach.$module" "$out" "$@" >"$log" 2>&1; then echo "$label $out"
    else echo "$label FAILED, see $log"; BROKEN=${BROKEN:-$log}; fi
}

# Every page, for these races. BROKEN is the log of the first one that did not work
pages() {
    BROKEN=""; these=$1
    set --; for n in $these; do set -- "$@" "$(folder "$n")" "$(tracks "$n")" "$(folder "$n")/inputs/course.json"; done
    if ! "$PYTHON" -m coach.index "$@" >"$LOGS/pieces.log" 2>&1; then echo "Pieces:   FAILED, see $LOGS/pieces.log"; BROKEN=$LOGS/pieces.log; return; fi
    page trackview "Tracks:  " tracks "$@"
    page trackview "Tracks:  " tracks-paper --paper "$@"
    set --; for n in $these; do set -- "$@" "$(folder "$n")" "$(tracks "$n")"; done
    page summary "Report:  " "" "$@"
    page winners "Winners: " winners "$@"
    set --; for n in $these; do set -- "$@" "$(folder "$n")"; done
    page questions "Questions:" questions "$@"
}

# One race must not cost us the report. Try each alone, name the ones that break it, and leave them out
without_broken() {
    good=""
    for n in $1; do
        what=$(REPORT=$LOGS/alone; pages "$n" >/dev/null; [ -z "$BROKEN" ] || why "$BROKEN")
        if [ -z "$what" ]; then good="$good $n"; else echo "Race $n:   LEFT OUT of the report: $what"; failed "race-$n"; fi
    done
    rm -f "$LOGS"/alone*.html
    good=${good# }
}

report() {
    mkdir -p "$(dirname "$REPORT")"; rm -f "$REPORT.html" "$REPORT.pdf"
    old=""; show=""; now=$("$PYTHON" -m coach.settings --built)
    for n in $RACES; do
        built "$n" || { echo "Race $n:   LEFT OUT of the report, it is not built"; failed "race-$n"; continue; }
        show="$show $n"
        [ "$(cat "$(folder "$n")/settings.txt")" = "$now" ] || old="$old $n"
    done
    show=${show# }
    [ -n "$show" ] || { echo "Report:   no race is built, so there is nothing to show"; failed "report"; return; }
    [ -z "$old" ] || echo "Note:     built with other settings, so build again: sh run.sh -r \"${old# }\" build"
    pages "$show"
    if [ -n "$BROKEN" ]; then
        echo "Report:   something went wrong, so each race is tried alone"
        without_broken "$show"
        if [ -z "$good" ] || [ "$good" = "$show" ]; then failed "report"; else pages "$good"; [ -z "$BROKEN" ] || failed "report"; fi
    fi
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
        if [ $s = test ]; then "$PYTHON" -m unittest discover -s tests || failed "tests"; else $s; fi
        [ "$before" = "$FAILED" ] && went=ok || went=failed
        remember $s $went $(($(date +%s) - began)) ;;
    esac
done
"$PYTHON" -m coach.status "$OUT/races" >"$LOGS/status.log" 2>&1 && echo "Dashboard: $OUT/races/status.html" || failed "dashboard"
if [ -n "$FAILED" ]; then echo "Finished with problems:$FAILED"; exit 1; fi
echo "Finished."
