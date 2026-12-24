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
  function duration(seconds) {
    const s = Math.round(seconds), h = Math.floor(s / 3600), m = Math.floor(s / 60) % 60;
    return h ? h + ":" + pad(m) + ":" + pad(s % 60) : m + ":" + pad(s % 60);
  }
  const clock = us => new Date(Math.round(us / 1e6) * 1000).toISOString().slice(11, 19);
  /* Rounds down so that incomplete coverage never reads as 100%. */
  const percent = x => x === 1 ? "100%" : (Math.floor(x * 1000) / 10).toFixed(1) + "%";
  return {WHOLE, LABELS, create, resolve, unpack, eventNote, legNote, legName, trackReason, duration, clock, percent, windAt, tackNote};
})();
if (typeof module !== "undefined") module.exports = ResultsModel;
