/* Shared selection for the results page: one boat, one part of the race, one time
   interval and one cursor. Every view reads this state. No browser dependencies. */
const ResultsModel = (() => {
  const WHOLE = "race";
  const LABELS = {
    candidate: "Candidate", provisional_start_proxy: "Provisional start", ambiguous: "Ambiguous",
    isolated: "Isolated", unresolved: "Unresolved", missing: "No GPS track"
  };
  const MEANING = {
    candidate: "Worked out from GPS positions. Nobody has checked it yet.",
    provisional_start_proxy: "Our best estimate of when the boat crossed the gate start line. The official gate details have not been checked.",
    ambiguous: "More than one moment could fit. This is the best match, not a certain one.",
    isolated: "The boat passed here, but was not seen at the marks just before or after, so it may not have been racing. This time is not used for any leg."
  };
  const PROVISIONAL = "The start time is provisional. ";
  const REASONS = {
    "no supported approach in course order": "The GPS track does not show the boat passing here at the right point in the race.",
    "approach observed but closest point is unsupported or out of sequence": "The boat came close, but GPS data is missing at the key moment or the pass was out of order.",
    no_supported_candidate: "No clear crossing of the gate start line was found in the GPS track.",
    ambiguous_multiple: "The boat crossed the gate start line more than once, so we cannot say which crossing was the start.",
    pathfinder_candidate_excluded: "This boat looks like the pathfinder, which opens the gate and does not start through it."
  };
  const NO_TRACK = {
    verified_empty: "The tracker file for this boat is empty.",
    no_matching_track: "No tracker file matches this boat."
  };

  /* Rebuild the fixes and edges that ReplayModel works on. */
  function unpack(boat) {
    const c = boat.track, fixes = c.ordinal.map((ordinal, i) => ({
      ordinal, utc_us: c.base_us + c.offset_us[i], lat_deg: c.lat_deg[i], lon_deg: c.lon_deg[i],
      quality: c.quality[i] || "valid"
    }));
    const edges = c.speed_mps.map((speed_mps, i) => ({
      from_ordinal: fixes[i].ordinal, to_ordinal: fixes[i + 1].ordinal,
      start_us: fixes[i].utc_us, end_us: fixes[i + 1].utc_us,
      speed_mps, gap: i in c.gap_reason, gap_reason: c.gap_reason[i] || null
    }));
    return {sail: boat.sail, source_id: boat.source_id, state: boat.state, fixes, edges};
  }

  const time = e => e.utc_us ?? null;
  const reasonText = reason => REASONS[reason] || reason;
  const trackReason = boat => NO_TRACK[boat.state] || "No usable GPS data for this boat (" + boat.state + ").";
  const legName = leg => "Leg " + leg.leg + ": " + leg.name.replace(" -> ", " to ");

  function eventNote(event) {
    return time(event) === null ? reasonText(event.reason) : MEANING[event.status] || event.status;
  }
  function legNote(boat, leg) {
    if (leg.status !== "unresolved") return (leg.leg === 1 ? PROVISIONAL : "") + (MEANING[leg.status] || leg.status);
    return [boat.events[leg.leg - 1], boat.events[leg.leg]].filter(e => time(e) === null)
      .map(e => e.name + " has no time. " + reasonText(e.reason)).join(" ");
  }

  /* Turn a boat and part of the race into one interval, or say why there is none. */
  function resolve(data, boat, part) {
    const none = (label, status, note) => ({label, status, note, interval: null, focus: null});
    const some = (label, status, note, start, end, focus) =>
      ({label, status, note, interval: ReplayModel.interval(data, start, end), focus});
    const [kind, number] = part.split(":"), n = Number(number);
    const control = data.controls[n];
    if (part !== WHOLE && !(["leg", "event"].includes(kind) && control && (kind === "event" || n > 0)))
      throw Error("Unknown part of the race: " + part);
    const label = part === WHOLE ? "Whole race" : kind === "event" ? control.name :
      "Leg " + n + ": " + data.controls[n - 1].name + " to " + control.name;
    if (!boat.track.ordinal.length) return none(label, "missing", trackReason(boat));
    if (part === WHOLE) {
      const first = boat.events[0], last = boat.events[boat.events.length - 1];
      if (time(first) !== null && time(last) !== null && last.status !== "isolated")
        return some(label, "candidate", "From the start to the finish. " + PROVISIONAL + MEANING.candidate, first.utc_us, last.utc_us, null);
      const c = boat.track, end = c.base_us + c.offset_us[c.offset_us.length - 1];
      return some("Whole recording", "unresolved",
        "This is everything the tracker recorded, because a start and finish could not both be found.", c.base_us, end, null);
    }
    if (kind === "event") {
      const e = boat.events[n], t = time(e);
      if (t === null) return none(label, "unresolved", eventNote(e));
      return some(label, e.status, eventNote(e), Math.max(data.start_us, t - data.event_margin_us),
        Math.min(data.end_us, t + data.event_margin_us), t);
    }
    const leg = boat.legs[n - 1], a = time(boat.events[n - 1]), b = time(boat.events[n]);
    if (a === null || b === null) return none(label, "unresolved", legNote(boat, leg));
    return some(label, leg.status, legNote(boat, leg), a, b, null);
  }

  function create(data) {
    const boats = new Map(data.boats.map(b => [b.sail, b])), tracks = new Map(), listeners = [];
    const find = sail => { const b = boats.get(sail); if (!b) throw Error("Unknown boat: " + sail); return b; };
    let state;
    function commit(sail, part, compare) {
      const boat = find(sail);
      if (compare !== null) find(compare);
      const chosen = resolve(data, boat, part);
      const same = state && state.interval && chosen.interval && state.sail === sail && state.part === part;
      const cursor = same ? state.cursor : chosen.focus ?? chosen.interval?.start ?? null;
      set({sail, part, compare: compare === sail ? null : compare, ...chosen, cursor});
    }
    function set(next) {
      state = Object.freeze({...next, interval: next.interval && Object.freeze(next.interval)});
      for (const f of listeners) f(state);
    }
    commit(data.subject, WHOLE, null);
    return Object.freeze({
      state: () => state,
      boat: sail => find(sail ?? state.sail),
      track(sail) { if (!tracks.has(sail)) tracks.set(sail, unpack(find(sail))); return tracks.get(sail); },
      /* A new boat keeps the same leg or mark, at that boat's own time. */
      selectBoat: sail => commit(sail, state.part, state.compare),
      selectPart: part => commit(state.sail, part, state.compare),
      selectCompare: sail => commit(state.sail, state.part, sail),
      setCursor(t) {
        if (!state.interval) return;
        if (!Number.isFinite(t)) throw Error("Invalid cursor time");
        set({...state, cursor: ReplayModel.clamp(Math.round(t), state.interval.start, state.interval.end)});
      },
      subscribe(f) { listeners.push(f); f(state); }
    });
  }

  /* Wind direction the fleet's own angles suggest for one boat at one time: a moving
     estimate where a shift is supported, else the leg's average, else null. */
  function windAt(data, boat, t) {
    if (!data.tacks) return null;
    const n = boat.legs.findIndex((l, i) => l.elapsed_s !== undefined && t >= boat.events[i].utc_us && t <= boat.events[i + 1].utc_us);
    const leg = n < 0 ? null : data.tacks.legs.find(l => l.leg === boat.legs[n].leg);
    if (!leg || leg.wind_from_deg === null) return null;
    const p = leg.shift, k = p.findIndex(q => q[0] >= t);
    if (k > 0 && p[k][0] - p[k - 1][0] <= data.tacks.step_us) {
      const f = (t - p[k - 1][0]) / (p[k][0] - p[k - 1][0]);
      return {from_deg: (leg.wind_from_deg + p[k - 1][1] + f * (p[k][1] - p[k - 1][1]) + 360) % 360, moving: true};
    }
    return {from_deg: leg.wind_from_deg, moving: false};
  }
  const about = seconds => duration(Math.max(10, Math.round(seconds / 10) * 10));
  /* One tack in plain words. Always an estimate, never a statement of fact. */
  function tackNote(tack, leg) {
    const s = tack.state_seconds, own = tack.own_course_lift_deg;
    if (tack.state === "unknown") {
      if (leg.kind !== "beat") return "Headers and lifts are not estimated downwind.";
      const why = leg.shift_status === "supported" ? "Not enough boats around you to judge the wind here." : "We cannot tell whether you were on a header or a lift.";
      if (own === null || Math.abs(own) < 2) return why;
      return why + " You sailed about " + Math.abs(own).toFixed(0) + "° " + (own < 0 ? "lower" : "higher") + " than your average on this tack, which could be wind, steering or current.";
    }
    const found = ["header", "lift"].filter(k => s[k] >= 20);
    if (!found.length) return "The wind was close to your average for this beat.";
    const text = "We think you were on " + found.map(k => "a " + k + " for about " + about(s[k])).join(", and ") + " of this " + duration(tack.seconds) + " tack.";
    if (found.length > 1 || tack.own_course_agrees === null) return text;
    return text + (tack.own_course_agrees ? " Your own course moved the same way." : " Your own course did not clearly show it, so treat this as a maybe.");
  }

  const pad = n => String(n).padStart(2, "0");
  const middle = xs => { const s = xs.slice().sort((a, b) => a - b), n = s.length >> 1; return !s.length ? null : s.length % 2 ? s[n] : (s[n - 1] + s[n]) / 2; };
  const sized = (v, unit, digits) => Math.abs(v).toFixed(digits) + " " + unit;
  const more = (v, unit, up, down) => sized(v, unit, 0) + " " + (v > 0 ? up : down);

  /* This boat's timed legs beside the middle race-top boat, itself left out. */
  function legGaps(data, boat) {
    const rivals = data.boats.filter(b => b.in_race_cohort && b.sail !== boat.sail);
    return boat.legs.flatMap(l => {
      const theirs = rivals.map(b => b.legs.find(x => x.leg === l.leg)).filter(x => x && x.elapsed_s !== undefined);
      if (l.elapsed_s === undefined || theirs.length < 3) return [];
      return [{leg: l.leg, name: legName(l), boats: theirs.length, seconds: l.elapsed_s - middle(theirs.map(x => x.elapsed_s)),
        metres: l.supported_distance_m - middle(theirs.map(x => x.supported_distance_m))}];
    });
  }
  /* A difference counts only when it is at least twice its standard error. */
  function against(row, side, key) {
    const x = row[side], error = x[key.replace(/_[a-z]+$/, "_error")];
    if (!x.seconds || error === null || error === undefined) return null;
    return {value: x[key], clear: Math.abs(x[key]) >= 2 * error};
  }

  const typicalRounding = (data, r) => data.roundings.typical.find(t => t.group === "race" && t.controls.join() === r.controls.join());

  /* What nearby wind stations say about the fleet's estimate on one beat, or "" when nothing was checked. */
  function windDoubt(data, leg) {
    const c = data.windcheck && data.windcheck.legs.find(l => l.leg === leg), n = c ? c.stations.length : 0;
    if (!c || c.verdict === "too_small") return "";
    if (c.verdict === "unknown") return "Too few wind stations reported during leg " + leg + " to check this.";
    return c.same_way.length + " of " + n + " nearby wind stations turned the same way on leg " + leg + (c.verdict === "backed" ? ", which supports this." : ", so treat this wind shift as doubtful.");
  }

  /* Short answers to the coaching questions, or null where nothing can answer yet. */
  function answer(data, boat, id) {
    const top = "the race top " + data.cohort_sizes.race, partly = (text, missing) => ({state: "partly", text, missing});
    const straight = kind => data.straightline && boat.straightline.find(c => c.kind === kind && c.cohort === "race");
    const sides = (row, key, words) => ["starboard", "port"].every(side => against(row, side, key)?.clear === false) ? "no clear difference on either tack." : ["starboard", "port"].map(side => {
      const d = against(row, side, key);
      return (side === "port" ? "on port " : "on starboard ") + (d === null ? "not enough to compare" : !d.clear ? "no clear difference" : words(d.value));
    }).join(", ") + ".";
    if (id === "where-lost" || id === "why-lost") {
      const gaps = legGaps(data, boat);
      if (!gaps.length) return null;
      if (id === "where-lost") {
        const worst = gaps.slice().sort((a, b) => b.seconds - a.seconds).filter(g => g.seconds >= 1).slice(0, 2);
        return partly(!worst.length ? "No leg was slower than the middle of " + top + "." : worst.map(g => g.name.replace(": ", " (") + ") took " + more(g.seconds, "s", "longer", "less")).join(", and ") +
          ", compared with the middle of " + top + ".", "Boats that sailed at other times had other wind.");
      }
      if (data.timesplit) {
        const rows = boat.timesplit.filter(r => r.group === "race"), names = {distance: ["sailing further", "a shorter route"], turns: ["turns", "cheaper turns"], speed: ["slower speed", "better speed"]};
        if (!rows.length) return null;
        const found = Object.entries(names).flatMap(([part, [cost, saved]]) => [[1, cost + " cost "], [-1, saved + " gave back "]].map(([sign, words]) => {
          const hit = rows.filter(r => r.parts[part].clear && sign * r.parts[part].seconds >= 2);
          return {cost: sign > 0, size: hit.reduce((n, r) => n + Math.abs(r.parts[part].seconds), 0),
            text: hit.length && words + hit.map(r => sized(r.parts[part].seconds, "s", 0) + " on leg " + r.leg).join(", ")};
        })).filter(x => x.text).sort((a, b) => b.cost - a.cost || b.size - a.size);
        const text = found.map(x => x.text[0].toUpperCase() + x.text.slice(1) + ".").join(" ");
        return partly(text ? text + " That is against the average of the other boats in " + top + "." : "Nothing stood out clearly against the other boats in " + top + ".",
          "Sailing low and fast shows up as extra distance and better speed, so read those two together. Boats at other times had other wind and tide.");
      }
      const total = gaps.reduce((n, g) => n + g.metres, 0), big = gaps.reduce((a, b) => b.metres > a.metres ? b : a);
      return partly("Over " + gaps.length + " legs you sailed " + more(total, "m", "further", "less") + " than the middle of " + top +
        (big.metres > 0 ? ", with " + sized(big.metres, "m", 0) + " of it on leg " + big.leg : "") + ".", "The cost has not been split between speed, distance and turns yet.");
    }
    if (id === "places" && data.places) {
      const legs = boat.places.legs.filter(r => r.gained !== null), nth = n => n + (n === 1 ? " place" : " places");
      if (!legs.length) return null;
      const list = rows => rows.map(r => nth(Math.abs(r.gained)) + " on leg " + r.leg).join(", ");
      const up = legs.filter(r => r.gained > 0), down = legs.filter(r => r.gained < 0);
      const where = down.map(r => [r, placeLoss(r)]).filter(([, w]) => w).map(([r, w]) => "On leg " + r.leg + " most of it went between " + clock(w.start_us) + " and " + clock(w.end_us) + ".");
      return {state: "answered", text: "By GPS you were " + boat.places.marks.map(m => ordinal(m.place) + " at " + (m.control === data.controls.length - 1 ? "the finish" : data.controls[m.control].name)).join(", ") + ". " +
        (down.length ? "Lost " + list(down) + "." : "You lost no places.") + (up.length ? " Gained " + list(up) + "." : "") + (where.length ? " " + where.join(" ") : "")};
    }
    if (id === "headers" && data.tacks) {
      const rows = boat.tacks.filter(r => data.tacks.legs.find(l => l.leg === r.leg).shift_status === "supported");
      const add = k => rows.reduce((n, r) => n + r.tacks.reduce((m, t) => m + t.state_seconds[k], 0), 0), known = add("header") + add("lift") + add("average");
      if (!known) return null;
      return partly("On leg " + rows.map(r => r.leg).join(" and ") + ", about " + about(add("header")) + " out of " + duration(known) + ".", ["The other beats had no clear wind shift.", ...rows.map(r => windDoubt(data, r.leg))].filter(Boolean).join(" "));
    }
    if (id === "shift-response" && data.shifts) {
      const rows = boat.shifts.filter(r => r.turns.length || r.spells.length);
      if (!rows.length) return null;
      return partly(rows.map(r => {
        const w = data.shifts.legs.find(l => l.leg === r.leg).wind, t = data.shifts.typical.find(x => x.leg === r.leg && x.group === "race");
        const waits = r.spells.filter(s => s.ended === "tacked").map(s => duration(s.wait_s)), all = Object.values(t.onto).reduce((a, b) => a + b, 0);
        return "Leg " + r.leg + ": " + (w.kind === "drift" ? "the wind made one slow drift of about " + sized(w.drift_deg, "degrees", 0) + " to the " + (w.drift_deg < 0 ? "left" : "right") + ", not separate shifts." : "the wind moved about without one steady drift.") +
          (waits.length ? " You tacked " + waits.join(" and ") + " after a header first showed." : " You did not tack off a header.") +
          (r.turns.length ? " " + r.turns.filter(x => x.onto === "lift").length + " of your " + r.turns.length + (r.turns.length === 1 ? " tack" : " tacks") + " began on a lift" + (all ? ", against " + t.onto.lift + " of " + all + " for " + top : "") + "." : "");
      }).join(" "), "We cannot say if that was sooner or later than the top boats. " + rows.map(r => {
        const n = data.shifts.typical.find(x => x.leg === r.leg && x.group === "race").tacked;
        return "On leg " + r.leg + " they tacked off only " + n + (n === 1 ? " header" : " headers");
      }).join(", and ") + ", too few to compare." + rows.map(r => " " + windDoubt(data, r.leg)).join("").trimEnd());
    }
    if (id === "practise" && data.habits) return boat.sail === data.habits.subject ? partly(data.habits.text, data.habits.missing) : null;
    if (id === "steady-speed" && data.heldspeed) {
      const rows = boat.heldspeed.filter(r => r.against?.fleet.status === "compared").map(r => ({leg: r.leg, ...r.against.fleet}));
      if (!rows.length) return null;
      const on = xs => (xs.length > 1 ? "legs " : "leg ") + xs.map(r => r.leg).join(", "), size = (r, k) => "leg " + r.leg + " (" + sized(r.fade[k], "m/s", 2) + ")";
      const faded = rows.filter(r => r.result.speed_mps === "faded"), rest = rows.filter(r => !faded.includes(r));
      const lost = rows.filter(r => r.result.progress_mps === "faded"), hint = rows.filter(r => r.result.progress_mps === "no_clear_change" && r.fade.progress_mps <= -.1);
      const missing = boat.heldspeed.filter(r => r.against && r.against.fleet.status !== "compared");
      return partly((faded.length ? "You lost speed late on " + faded.map(r => size(r, "speed_mps")).join(", ") + ". " : "") + (rest.length ? "We found no clear loss of speed on " + on(rest) + ". " : "") +
        (lost.length ? "Progress towards the mark faded on " + lost.map(r => size(r, "progress_mps")).join(", ") + ". " : "") +
        (hint.length ? "Progress towards the mark slipped late on " + hint.map(r => size(r, "progress_mps")).join(", ") + ", but not by enough to be sure." : "").trim(),
        "This is against boats sailing beside you, early and late in each leg." + (missing.length ? " Too few were alongside on " + on(missing) + "." : ""));
    }
    if (id === "rounding" && data.roundings) {
      const known = boat.roundings.filter(r => r.status === "measured"), unknown = boat.roundings.length - known.length;
      if (!known.length) return null;
      const rows = known.map(r => ({...r, usual: typicalRounding(data, r)?.lost_s ?? null})), worst = rows.filter(r => r.usual !== null && r.lost_s - r.usual >= 2).sort((a, b) => (b.lost_s - b.usual) - (a.lost_s - a.usual))[0];
      return partly("Seconds lost: " + rows.map(r => r.marks.join(" and ") + " " + r.lost_s.toFixed(0) + (r.usual === null ? "" : ", against " + r.usual.toFixed(0))).join("; ") + " for the middle of " + top + "." +
        (worst ? " " + worst.marks.join(" and ") + " cost most compared with them, mostly " + (worst.lost_out_s > worst.lost_in_s ? "after" : "before") + " the mark." : " None cost clearly more than theirs."),
        "One rounding is only good to about 2 s." + (unknown ? " " + unknown + (unknown === 1 ? " rounding" : " roundings") + " could not be measured." : ""));
    }
    if (id === "down-way" && data.gybes) {
      const rows = boat.gybes.filter(r => r.supported), times = n => n === 1 ? "once" : n + " times", place = v => sized(v, "m", 0) + (v > 0 ? " right" : " left");
      if (!rows.length) return null;
      return partly(rows.map(r => {
        const t = data.gybes.typical.find(x => x.leg === r.leg && x.group === "race"), l = data.gybes.legs.find(x => x.leg === r.leg), clear = l.paid.status === "clear";
        const enough = t && t.gybe_count !== null, first = v => v === null || v === undefined ? "" : ", first after " + duration(v);
        return "Leg " + r.leg + ": you gybed " + times(r.gybe_count) + first(r.first_gybe_s) + ", and averaged " + place(r.mean_offset_m) + " of the middle" +
          (enough ? ". The middle of " + top + " gybed " + times(t.gybe_count) + first(t.first_gybe_s) + ", and averaged " + place(t.mean_offset_m) : "") + ". " +
          (!clear ? l.paid.status === "not_clear" ? "Neither side clearly paid." : "We cannot say which side paid." : "Boats further " + l.paid.side + " did better" +
            (l.paid_equal_gybes.status === "clear" ? "." : ", but they also tended to gybe less, so we cannot tell which helped."));
      }).join(" "), "Left and right are looking downwind. Wind shifts cannot be read on the runs, so we cannot say if a gybe was well timed.");
    }
    if (id === "gate-mark" && data.gatechoice) {
      const rows = boat.gatechoice.filter(r => r.status === "measured").map(r => [r, data.gatechoice.gates.find(g => g.leg === r.leg)]).filter(([, g]) => g.status === "measured"), swap = {left: "right", right: "left"};
      if (!rows.length) return null;
      return partly(rows.map(([r, g]) => "At " + g.name + " you rounded the " + r.side + "-hand mark looking downwind (" + swap[r.side] + " looking upwind)" + (r.tacked_in_rounding ? " and tacked straight away" : "") + ". " +
        (g.upwind.status === "likely" ? (g.upwind.side === r.side ? "It" : "The other mark") + " was probably a little further upwind. " : "We cannot say which mark was further upwind. ") +
        (g.outcome.status === "clear" ? "Boats that took the " + g.outcome.better + "-hand mark did better." : "Neither mark clearly did better.")).join(" "),
        "This rests on an estimated wind direction; a few degrees would make the marks level.");
    }
    if (id === "tack-count" && data.straightline) {
      const rivals = data.boats.filter(b => b.in_race_cohort && b.sail !== boat.sail);
      const parts = boat.straight_legs.filter(x => x.kind === "beat").flatMap(x => {
        const theirs = rivals.map(b => b.straight_legs.find(y => y.leg === x.leg)).filter(Boolean).map(y => y.turns);
        return theirs.length < 3 ? [] : ["leg " + x.leg + ": " + x.turns + " against " + middle(theirs)];
      });
      return parts.length ? partly("Tacks on " + parts.join("; on ") + " for the middle of " + top + ".", "This does not say whether each tack was worth it, and tacks inside a mark rounding are not counted.") : null;
    }
    if (id === "overstood" && data.laylines) {
      const rows = boat.laylines.filter(r => r.judged), add = k => rows.reduce((n, r) => n + r[k], 0);
      if (!rows.length) return null;
      const n = add("overstood"), unsure = add("possible"), unknown = add("unknown"), on = xs => (xs.length > 1 ? "on legs " : "on leg ") + xs.map(r => r.leg).join(" and ");
      const text = n ? (n === 1 ? "Once" : n + " times") + " " + on(rows.filter(r => r.overstood)) + ", for about " + about(add("overstood_s")) + " in all. That added about " + add("extra_m").toFixed(0) + " m." : "Not clearly " + on(rows) + ".";
      const notes = [unsure ? unsure + (unsure === 1 ? " tack was" : " tacks were") + " too close to the line to call." : "", unknown ? unknown + (unknown === 1 ? " tack" : " tacks") + " could not be judged." : "", rows.length < 2 ? "Only one beat could be judged." : ""].filter(Boolean).join(" ");
      return notes ? partly(text, notes) : {state: "answered", text};
    }
    if (/^(start-|first-tack)/.test(id) && data.start) {
      const s = boat.start, t = data.start.typical.find(x => x.group === "race");
      if (!s || s.status !== "measured") return null;
      if (id === "start-time-place") return partly("You started " + s.after_opening_s.toFixed(0) + " s after the gate opened, " + s.order + " of " + s.boats_started + (s.behind_gate_boat_m === null ? "" : ", about " + s.behind_gate_boat_m.toFixed(0) + " m behind the gate boat's GPS" + (t.behind_gate_boat_m === null ? "" : "; the middle of " + top + " was " + t.behind_gate_boat_m.toFixed(0) + " m")) + ".", "Whether early or late was better needs more than one race.");
      if (id === "start-speed") return s.crossing_share === null ? null : {state: "answered", text: "You crossed at " + (100 * s.crossing_share).toFixed(0) + "% of your own settled speed on that tack" + (t.crossing_share === null ? "" : ", against " + (100 * t.crossing_share).toFixed(0) + "% for the middle of " + top) + "."};
      if (id === "start-lane") {
        const known = s.after.filter(a => a.seconds >= 60 && a.gained_m !== null);
        return !known.length ? null : {state: "answered", text: known.map(a => "After " + a.seconds + " s you had " + (a.gained_m >= 0 ? "gained " : "lost ") + sized(a.gained_m, "m", 0) + " upwind on the middle of your neighbours, and gained on " + a.beaten + " of " + a.neighbours).join(". ") + "."};
      }
      return s.first_tack_s === null ? null : partly("You first tacked " + duration(s.first_tack_s) + " after starting" + (t.first_tack_s === null ? "" : ", against " + duration(t.first_tack_s) + " for the middle of " + top) + ".", "We cannot say yet whether it helped.");
    }
    if (id === "side" && data.courseside) {
      const rows = boat.courseside.filter(r => r.supported);
      if (!rows.length) return null;
      const place = v => sized(v, "m", 0) + (v > 0 ? " right" : " left");
      return {state: "answered", text: rows.map(r => {
        const t = data.courseside.typical.find(x => x.leg === r.leg && x.group === "race"), paid = data.courseside.legs.find(l => l.leg === r.leg).paid;
        return "Leg " + r.leg + ": you averaged " + place(r.mean_offset_m) + " of the middle" + (t.mean_offset_m === null ? "" : ", against " + place(t.mean_offset_m) + " for the middle of " + top) + ". " +
          (paid.status === "clear" ? "Boats further " + paid.side + " did better." : paid.status === "not_clear" ? "Neither side clearly paid." : "We cannot say which side paid.");
      }).join(" ")};
    }
    if (id === "long-tack" && data.courseside) {
      const rows = boat.courseside.map(r => [r, data.courseside.legs.find(l => l.leg === r.leg).long_tack]).filter(([r, l]) => l.side === null || r.long_first !== null);
      if (!rows.length) return null;
      return partly(rows.map(([r, l]) => {
        if (l.side === null) return "Leg " + r.leg + ": the two tacks were about equal, so there was no long one.";
        const t = data.courseside.typical.find(x => x.leg === r.leg && x.group === "race"), pc = v => (100 * v).toFixed(0) + "%";
        return "Leg " + r.leg + ": " + l.side + " was the longer tack" + (l.share < .6 ? ", but only just" : "") + " (" + pc(l.share) + " of the route). You spent " + pc(r.long_first) + " of the first half on it" + (t.long_first === null ? "" : ", against " + pc(t.long_first) + " for the middle of " + top) + ".";
      }).join(" "), "A wind shift during the leg can change which tack is the long one.");
    }
    if (id === "top-approach" && data.topcone) {
      const radius = data.topcone.distances_m[0], rows = boat.topcone.filter(r => r.radius_m === radius && r.status === "measured");
      if (!rows.length) return null;
      return partly(rows.map(r => {
        const t = data.topcone.typical.find(x => x.leg === r.leg && x.radius_m === radius && x.group === "race" && x.side === null);
        const count = n => n + (n === 1 ? " tack" : " tacks");
        return "Leg " + r.leg + ", last " + radius + " m: in from the " + r.side + " with " + count(r.tacks) + " to make, " + duration(r.seconds) +
          (t && t.seconds !== null ? " to the mark against " + duration(t.seconds) + " and " + count(t.tacks) + " for the middle of " + top : "") +
          (r.places_gained ? ". You " + (r.places_gained > 0 ? "gained " : "lost ") + Math.abs(r.places_gained) + (Math.abs(r.places_gained) === 1 ? " place" : " places") : ". You held your place") + "." + (() => {
            const p = data.places && boat.places.legs.find(x => x.leg === r.leg);
            return p?.step_places ? " Measured straight upwind instead, you were " + ordinal(p.step_places.at(-1)) + " fastest of " + p.step_boats + " over the last " + (100 / data.places.steps).toFixed(0) + "% of the leg." : "";
          })();
      }).join(" "), "Boats that arrive already on the layline have less left to sail, so a gap like this can be mostly where you came in. The straight-upwind figure is the fairer one.");
    }
    if ((id === "tack-cost" || id === "gybe-cost") && data.turncost) {
      const kind = id.slice(0, 4), all = boat.turns.filter(t => t.kind === kind), known = all.filter(t => t.status === "measured");
      if (!known.length) return null;
      const typical = data.turncost.typical.find(t => t.kind === kind && t.group === "race" && t.onto === null), worst = known.reduce((a, b) => b.lost_m > a.lost_m ? b : a);
      const lost = t => t.lost_m.toFixed(0) + " m (" + t.lost_s.toFixed(1) + " s)";
      return partly((known.length === 1 ? "The one " + kind + " we could measure cost " + (worst.lost_m > 0 ? lost(worst) : "nothing we could see") :
        middle(known.map(t => t.lost_m)) <= 0 ? "Nothing we could see, on average" : "About " + middle(known.map(t => t.lost_m)).toFixed(0) + " m (" + middle(known.map(t => t.lost_s)).toFixed(1) + " s) each") +
        (typical && typical.lost_m !== null ? ", against " + lost(typical) + " for the middle of " + top : "") + "." +
        (known.length > 1 ? " The worst was at " + clock(worst.start_us) + " on leg " + worst.leg + ": " + lost(worst) + "." : ""),
        (all.length > known.length ? all.length - known.length + " of " + all.length + " could not be measured. " : "") +
        "One " + kind + " is only good to about " + data.turncost.noise[kind].spread_m.toFixed(0) + " m.");
    }
    const up = straight("beat"), down = straight("run");
    const speed = v => sized(v, "m/s", 2) + (v > 0 ? " faster" : " slower"), angle = v => sized(v, "degrees", 1) + (v > 0 ? " lower" : " higher");
    const progress = v => sized(v, "m/s", 2) + (v > 0 ? " better" : " worse");
    if (up && id === "up-speed") return {state: "answered", text: "Speed: " + sides(up, "speed_mps", speed)};
    if (up && id === "up-angle") return {state: "answered", text: "Angle: " + sides(up, "angle_deg", angle) + " Progress upwind: " + sides(up, "progress_mps", progress)};
    if (up && id === "weak-tack") return up.result.status === "clear_difference" ? partly("Upwind you did worse on " + up.result.weaker + ".", "One race is too few tacks to trust this.") :
      partly(up.result.status === "unknown" ? "There was too little sailing on one tack to say." : "Not that we can see upwind in this race.", "One race is too few tacks to be sure.");
    if (down && id === "down-angle") return partly("Angle: " + sides(down, "angle_deg", angle) + " Progress downwind: " + sides(down, "progress_mps", progress), "This rests on only a few gybes.");
    return null;
  }

  const ordinal = n => n + (n % 100 > 10 && n % 100 < 14 ? "th" : ["th", "st", "nd", "rd"][n % 10] || "th");
  /* The shortest stretch of a leg holding most of the places lost on it, or null. */
  function placeLoss(row) {
    const p = row.ladder_places;
    if (!p || p[0] === null || p.at(-1) <= p[0]) return null;
    for (let n = 1; n < p.length; n++) for (let i = 0; i + n < p.length; i++)
      if (2 * (p[i + n] - p[i]) > p.at(-1) - p[0]) return {start_us: row.ladder_us[i], end_us: row.ladder_us[i + n], lost: p[i + n] - p[i]};
    return null;
  }

  function duration(seconds) {
    const s = Math.round(seconds), h = Math.floor(s / 3600), m = Math.floor(s / 60) % 60;
    return h ? h + ":" + pad(m) + ":" + pad(s % 60) : m + ":" + pad(s % 60);
  }
  const clock = us => new Date(Math.round(us / 1e6) * 1000).toISOString().slice(11, 19);
  /* Rounds down so that incomplete coverage never reads as 100%. */
  const percent = x => x === 1 ? "100%" : (Math.floor(x * 1000) / 10).toFixed(1) + "%";
  return {WHOLE, LABELS, create, resolve, unpack, eventNote, legNote, legName, trackReason, duration, clock, percent, windAt, tackNote, legGaps, placeLoss, windDoubt, typicalRounding, answer};
})();
if (typeof module !== "undefined") module.exports = ResultsModel;
