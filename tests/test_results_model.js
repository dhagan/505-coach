"use strict";
const test = require("node:test"), assert = require("node:assert/strict");
const fs = require("node:fs");
globalThis.ReplayModel = require("../coach/web/replay-model.js");
const M = require("../coach/web/results-model.js");
// Written by tests/test_results.py from the same Python code that builds the page.
const data = JSON.parse(fs.readFileSync(process.env.RESULTS_FIXTURE, "utf8"));
const S = 1e6;

test("starts on the subject and the whole race", () => {
  const s = M.create(data).state();
  assert.match(s.note, /start time is provisional/);
  assert.deepEqual([s.sail, s.part, s.interval, s.cursor], ["USA 1", "race", {start: 40 * S, end: 160 * S}, 40 * S]);
});
test("boat, leg and event each publish one interval to every listener", () => {
  const store = M.create(data), a = [], b = [];
  store.subscribe(s => a.push(s)); store.subscribe(s => b.push(s));
  store.selectPart("leg:2");
  assert.deepEqual(store.state().interval, {start: 100 * S, end: 160 * S});
  store.selectPart("event:1");
  assert.deepEqual(store.state().interval, {start: 70 * S, end: 130 * S});
  assert.equal(store.state().cursor, 100 * S);
  store.selectBoat("GER 2");
  assert.equal(store.state().part, "event:1");
  assert.deepEqual(store.state().interval, {start: 80 * S, end: 140 * S});
  assert.equal(a.length, 4);
  a.forEach((s, i) => assert.equal(s, b[i]));
  assert.throws(() => { store.state().interval.start = 0; }, TypeError);
});
test("event interval is clipped to the recording", () => {
  const store = M.create(data);
  store.selectPart("event:2");
  assert.deepEqual(store.state().interval, {start: 130 * S, end: 180 * S});
});
test("cursor stays inside the interval and survives a change of comparison only", () => {
  const store = M.create(data);
  store.selectPart("leg:1"); store.setCursor(999 * S);
  assert.equal(store.state().cursor, 100 * S);
  store.setCursor(55 * S); store.selectCompare("GER 2");
  assert.deepEqual([store.state().cursor, store.state().compare], [55 * S, "GER 2"]);
  store.selectBoat("GER 2");
  assert.deepEqual([store.state().cursor, store.state().compare], [50 * S, null]);
  assert.throws(() => store.setCursor(NaN));
});
test("unresolved boundaries give no interval, a reason, and never an earlier one", () => {
  const store = M.create(data);
  store.selectPart("leg:2"); store.selectBoat("GBR 3");
  let s = store.state();
  assert.deepEqual([s.status, s.interval, s.cursor], ["unresolved", null, null]);
  assert.match(s.note, /^Mark 1 has no time\. The GPS track does not show/);
  store.setCursor(60 * S);
  assert.equal(store.state().cursor, null);
  store.selectPart("event:1");
  assert.equal(store.state().interval, null);
  store.selectPart("event:2");
  s = store.state();
  assert.equal(s.status, "isolated");
  assert.match(s.note, /may not have been racing/);
  store.selectPart("race");
  assert.deepEqual([store.state().label, store.state().interval], ["Whole recording", {start: 0, end: 180 * S}]);
});
test("ambiguous boundary keeps its flag", () => {
  const store = M.create(data);
  store.selectBoat("GER 2"); store.selectPart("event:1");
  assert.equal(store.state().status, "ambiguous");
  store.selectPart("leg:1");
  assert.equal(store.state().status, "ambiguous");
});
test("boats without a track have no interval anywhere", () => {
  const store = M.create(data);
  for (const [sail, note] of [["GBR 4", /is empty/], ["GBR 5", /No tracker file/]])
    for (const part of ["race", "leg:1", "event:0"]) {
      store.selectBoat(sail); store.selectPart(part);
      assert.deepEqual([store.state().status, store.state().interval], ["missing", null]);
      assert.match(store.state().note, note);
    }
});
test("rejects unknown selections and leaves the state alone", () => {
  const store = M.create(data), before = store.state();
  for (const bad of ["leg:0", "leg:3", "event:9", "tack:1", ""]) assert.throws(() => store.selectPart(bad));
  assert.throws(() => store.selectBoat("USA 99"));
  assert.throws(() => store.selectCompare("USA 99"));
  assert.equal(store.state(), before);
});
test("unpacked track keeps ordinals, gaps and reasons", () => {
  const t = M.create(data).track("USA 1"), gap = t.edges.find(e => e.gap);
  assert.equal(t.edges.length, t.fixes.length - 1);
  assert.deepEqual([gap.start_us, gap.gap_reason, gap.speed_mps], [120 * S, "time threshold", null]);
  assert.equal(ReplayModel.sample(t, 125 * S).position, null);
});
test("text helpers do not overstate", () => {
  assert.deepEqual([M.clock(31.93 * S), M.clock(59.6 * S)], ["00:00:32", "00:01:00"]);
  assert.deepEqual([M.percent(1), M.percent(0.99996), M.percent(0.9966)], ["100%", "99.9%", "99.6%"]);
  assert.deepEqual([M.duration(59.7), M.duration(1167.6), M.duration(3709.6)], ["1:00", "19:28", "1:01:50"]);
  assert.equal(M.eventNote({status: "unresolved", reason: "a new reason"}), "a new reason");
});
test("wind moves only where a shift is supported", () => {
  const boat = M.create(data).boat("USA 1");
  assert.deepEqual(M.windAt(data, boat, 90 * S), {from_deg: 0, moving: true});
  assert.deepEqual(M.windAt(data, boat, 130 * S), {from_deg: 358, moving: false});
  assert.equal(M.windAt(data, boat, 10 * S), null);
  assert.equal(M.windAt({...data, tacks: null}, boat, 90 * S), null);
});
test("tack notes are estimates and admit doubt", () => {
  const beat = data.tacks.legs[0], run = data.tacks.legs[1], secs = {header: 0, lift: 0, average: 0, unknown: 0};
  const note = (t, leg = beat) => M.tackNote({seconds: 162, own_course_agrees: null, own_course_lift_deg: null, ...t, state_seconds: {...secs, ...t.state_seconds}}, leg);
  assert.equal(note({state: "header", state_seconds: {header: 132}}), "We think you were on a header for about 2:10 of this 2:42 tack.");
  assert.match(note({state: "header", state_seconds: {header: 132}, own_course_agrees: false}), /treat this as a maybe/);
  assert.match(note({state: "average", state_seconds: {average: 162}}), /close to your average/);
  assert.match(note({state: "unknown", state_seconds: {unknown: 162}}, run), /not estimated downwind/);
  assert.match(note({state: "unknown", own_course_lift_deg: -5}, {kind: "beat", shift_status: "unsupported"}), /cannot tell.*5° lower.*wind, steering or current/);
});
test("question answers use the race cohort, leave the boat out, and stay silent without data", () => {
  const leg = (n, s, m) => ({leg: n, name: "A -> B", elapsed_s: s, supported_distance_m: m});
  const boat = (sail, s, m, cohort = true) => ({sail, in_race_cohort: cohort, legs: [leg(1, s, m), {leg: 2, name: "B -> C"}], tacks: [], straightline: []});
  const me = boat("ME", 140, 1300), d = {cohort_sizes: {race: 4, overall: 4}, tacks: null, straightline: null,
    boats: [me, boat("A", 100, 1000), boat("B", 110, 1100), boat("C", 120, 1200), boat("D", 1, 1, false)]};
  assert.deepEqual(M.legGaps(d, me).map(g => [g.leg, g.seconds, g.metres, g.boats]), [[1, 30, 200, 3]]);
  assert.match(M.answer(d, me, "where-lost").text, /took 30 s longer/);
  assert.match(M.answer(d, me, "why-lost").text, /200 m further/);
  assert.match(M.answer(d, d.boats[1], "where-lost").text, /No leg was slower/);
  for (const id of ["headers", "tack-count", "up-speed", "weak-tack", "down-angle", "gate-mark"]) assert.equal(M.answer(d, me, id), null);
  const side = v => ({seconds: 300, speed_mps: v, speed_error: .05, angle_deg: v, angle_error: .5, progress_mps: v, progress_error: .05});
  me.straightline = [{kind: "beat", cohort: "race", starboard: side(-.3), port: side(.05), result: {status: "no_clear_difference"}}];
  const s = {...d, straightline: {}};
  assert.equal(M.answer(s, me, "up-speed").text, "Speed: on starboard 0.30 m/s slower, on port no clear difference.");
  assert.match(M.answer(s, me, "weak-tack").text, /Not that we can see/);
  const t = {...s, tacks: {legs: [{leg: 1, kind: "beat", shift_status: "unsupported"}]}, boats: d.boats.map((b, i) => ({...b, straight_legs: [{leg: 1, kind: "beat", turns: i ? 4 : 7}]}))};
  assert.match(M.answer(t, t.boats[0], "tack-count").text, /leg 1: 7 against 4/);
  assert.equal(M.answer(t, t.boats[0], "headers"), null);
});
test("overstanding is counted, and doubt is said aloud", () => {
  const row = (leg, extra) => ({leg, judged: 3, overstood: 0, possible: 0, unknown: 0, overstood_s: 0, extra_m: 0, ...extra});
  const ask = (...rows) => M.answer({cohort_sizes: {race: 15}, laylines: {}, boats: []}, {sail: "ME", laylines: rows}, "overstood");
  assert.deepEqual(ask(row(1), row(4)), {state: "answered", text: "Not clearly on legs 1 and 4."});
  const one = ask(row(1, {possible: 1}), row(4, {overstood: 1, overstood_s: 42, extra_m: 150.4}));
  assert.deepEqual([one.state, one.text], ["partly", "Once on leg 4, for about 0:40 in all. That added about 150 m."]);
  assert.match(one.missing, /1 tack was too close/);
  assert.equal(ask(row(1, {judged: 0})), null);
});
test("top of the beat and turn cost compare with the race cohort and admit noise", () => {
  const row = extra => ({leg: 4, radius_m: 300, status: "measured", side: "right", tacks: 2, seconds: 128, places_gained: -2, ...extra});
  const d = {cohort_sizes: {race: 15}, boats: [], topcone: {distances_m: [300, 400], typical: [{leg: 4, radius_m: 300, group: "race", side: null, seconds: 87, tacks: 0}]},
    turncost: {noise: {tack: {spread_m: 4.1}}, typical: [{kind: "tack", group: "race", onto: null, lost_m: 10, lost_s: 4.1}]}};
  const ask = (boat, id) => M.answer(d, boat, id);
  assert.equal(ask({topcone: [row(), row({radius_m: 400})]}, "top-approach").text,
    "Leg 4, last 300 m: in from the right with 2 tacks to make, 2:08 to the mark against 1:27 and 0 tacks for the middle of the race top 15. You lost 2 places.");
  assert.equal(ask({topcone: [row({status: "unknown"})]}, "top-approach"), null);
  assert.match(M.answer({...d, places: {steps: 10}}, {topcone: [row()], places: {legs: [{leg: 4, step_places: [50, 9], step_boats: 81}]}}, "top-approach").text, /you were 9th fastest of 81 over the last 10% of the leg\.$/);
  const turn = (lost_m, status = "measured") => ({kind: "tack", leg: 4, start_us: 60 * S, status, lost_m, lost_s: lost_m / 2});
  const cost = ask({turns: [turn(8), turn(14), turn(null, "unknown")]}, "tack-cost");
  assert.equal(cost.text, "About 11 m (5.5 s) each, against 10 m (4.1 s) for the middle of the race top 15. The worst was at 00:01:00 on leg 4: 14 m (7.0 s).");
  assert.match(cost.missing, /1 of 3 could not be measured.*about 4 m/);
  assert.equal(ask({turns: []}, "gybe-cost"), null);
  assert.match(ask({turns: [turn(-6), turn(-2), turn(5)]}, "tack-cost").text, /^Nothing we could see, on average/);
  assert.match(ask({turns: [turn(-6)]}, "tack-cost").text, /^The one tack we could measure cost nothing we could see/);
});
test("start and side answers name the comparison and what is missing", () => {
  const after = [{seconds: 60, gained_m: 15.1, beaten: 9, neighbours: 9}, {seconds: 120, gained_m: -4, beaten: 2, neighbours: 9}];
  const me = {start: {status: "measured", after_opening_s: 40.2, order: 13, boats_started: 83, behind_gate_boat_m: 4.6, crossing_share: .9, first_tack_s: 562, after},
    courseside: [{leg: 1, supported: true, mean_offset_m: -714, long_first: .97}, {leg: 4, supported: true, mean_offset_m: 367, long_first: null}]};
  const d = {cohort_sizes: {race: 15}, boats: [], start: {typical: [{group: "race", behind_gate_boat_m: 10, crossing_share: .94, first_tack_s: 430}]},
    courseside: {legs: [{leg: 1, long_tack: {side: "starboard", share: .56}, paid: {status: "not_clear"}}, {leg: 4, long_tack: {side: null}, paid: {status: "clear", side: "right"}}],
      typical: [{leg: 1, group: "race", mean_offset_m: -335, long_first: .73}, {leg: 4, group: "race", mean_offset_m: null, long_first: null}]}};
  const ask = id => M.answer(d, me, id).text;
  assert.equal(ask("start-time-place"), "You started 40 s after the gate opened, 13 of 83, about 5 m behind the gate boat's GPS; the middle of the race top 15 was 10 m.");
  assert.equal(ask("start-speed"), "You crossed at 90% of your own settled speed on that tack, against 94% for the middle of the race top 15.");
  assert.match(ask("start-lane"), /After 60 s you had gained 15 m .* gained on 9 of 9\. After 120 s you had lost 4 m/);
  assert.match(ask("first-tack"), /9:22 after starting, against 7:10/);
  assert.equal(ask("side"), "Leg 1: you averaged 714 m left of the middle, against 335 m left for the middle of the race top 15. Neither side clearly paid. Leg 4: you averaged 367 m right of the middle. Boats further right did better.");
  assert.equal(ask("long-tack"), "Leg 1: starboard was the longer tack, but only just (56% of the route). You spent 97% of the first half on it, against 73% for the middle of the race top 15. Leg 4: the two tacks were about equal, so there was no long one.");
  assert.equal(M.answer(d, {...me, start: {status: "unknown"}}, "start-speed"), null);
});
test("places answer says where they went and never invents a stretch", () => {
  const leg = (n, before, ladder, gained) => ({leg: n, gained, place_before: before, ladder_places: ladder, ladder_us: ladder && ladder.map((_, k) => 60 * k * S)});
  const d = {cohort_sizes: {race: 15}, boats: [], places: {}, controls: [{}, {name: "Mark 1"}, {name: "Gate 3"}, {name: "Finish"}]};
  const boat = {places: {marks: [{control: 1, place: 7}, {control: 2, place: 10}, {control: 3, place: 9}], legs: [leg(1, null, [null, 3, 7], null), leg(2, 7, [7, 10, 10], -3), leg(3, 10, null, 1)]}};
  assert.equal(M.answer(d, boat, "places").text, "By GPS you were 7th at Mark 1, 10th at Gate 3, 9th at the finish. Lost 3 places on leg 2. Gained 1 place on leg 3. On leg 2 most of it went between 00:00:00 and 00:01:00.");
  assert.equal(M.placeLoss(leg(2, 7, null, -3)), null);
  assert.equal(M.placeLoss(leg(2, 7, [7, 9, 6], 1)), null);
  assert.equal(M.answer(d, {places: {marks: [], legs: []}}, "places"), null);
});
test("shift answer describes the wind and never says sooner or later", () => {
  const leg = (kind, drift_deg) => ({leg: 4, wind: {kind, drift_deg}});
  const typical = tacked => [{leg: 4, group: "race", tacked, onto: {lift: 5, average: 45, header: 9, unknown: 5}}];
  const d = (wind, tacked = 6) => ({cohort_sizes: {race: 15}, boats: [], shifts: {legs: [wind], typical: typical(tacked)}});
  const boat = {shifts: [{leg: 4, spells: [{wait_s: 251, ended: "tacked"}, {wait_s: 60, ended: "tacked"}, {wait_s: 90, ended: "mark"}], turns: [{onto: "lift"}, {onto: "header"}]}]};
  const a = M.answer(d(leg("drift", -8.2)), boat, "shift-response");
  assert.equal(a.state, "partly");
  assert.equal(a.text, "Leg 4: the wind made one slow drift of about 8 degrees to the left, not separate shifts. You tacked 4:11 and 1:00 after a header first showed. 1 of your 2 tacks began on a lift, against 5 of 64 for the race top 15.");
  assert.equal(a.missing, "We cannot say if that was sooner or later than the top boats. On leg 4 they tacked off only 6 headers, too few to compare.");
  assert.match(M.answer(d(leg("mixed", 1)), {shifts: [{leg: 4, spells: [], turns: []}, {leg: 4, spells: [], turns: [{onto: "average"}]}]}, "shift-response").text, /without one steady drift\. You did not tack off a header\. 0 of your 1 tack began /);
  assert.equal(M.answer(d(leg("drift", -8)), {shifts: []}, "shift-response"), null);
});
test("time split names only clear causes, biggest cost first", () => {
  const part = (seconds, clear = true) => ({seconds, clear});
  const row = (leg, distance, speed, turns) => ({leg, group: "race", parts: {distance, speed, turns}});
  const d = {cohort_sizes: {race: 15}, timesplit: {}, boats: [1, 2, 3].map(n => ({sail: "R" + n, in_race_cohort: true, legs: [{leg: 1, name: "a", elapsed_s: 100, supported_distance_m: 400}]}))};
  const me = rows => ({sail: "ME", legs: [{leg: 1, name: "a", elapsed_s: 120, supported_distance_m: 500}], timesplit: rows});
  assert.match(M.answer(d, me([row(3, part(18.3), part(-4, false), part(5.6)), row(5, part(28.2), part(-10.6), part(4.2))]), "why-lost").text,
    /^Sailing further cost 18 s on leg 3, 28 s on leg 5\. Turns cost 6 s on leg 3, 4 s on leg 5\. Better speed gave back 11 s on leg 5\. That is against/);
  assert.match(M.answer(d, me([row(1, part(9, false), part(0), part(0))]), "why-lost").text, /^Nothing stood out clearly/);
});
test("wind stations can cast doubt, lend support or stay silent", () => {
  const say = c => M.windDoubt({windcheck: {legs: [{leg: 4, stations: [1, 2, 3, 4, 5], same_way: [1], ...c}]}}, 4);
  assert.equal(say({verdict: "not_backed"}), "1 of 5 nearby wind stations turned the same way on leg 4, so treat this wind shift as doubtful.");
  assert.match(say({verdict: "backed", same_way: [1, 2, 3]}), /^3 of 5 .*supports this\.$/);
  assert.match(say({verdict: "unknown"}), /^Too few/);
  assert.equal(say({verdict: "too_small"}), "");
  assert.equal(M.windDoubt({}, 4), "");
});
test("speed, rounding, run and gate answers keep their doubts", () => {
  const S15 = {cohort_sizes: {race: 15}};
  const held = (leg, speed, progress, a = "no_clear_change", b = "no_clear_change") => ({leg, against: {fleet: {status: "compared", fade: {speed_mps: speed, progress_mps: progress}, result: {speed_mps: a, progress_mps: b}}}});
  const steady = rows => M.answer({...S15, heldspeed: {}}, {heldspeed: rows}, "steady-speed");
  const s = steady([held(1, .05, -.16), {leg: 2, against: null}, {leg: 3, against: {fleet: {status: "unknown"}}}, held(4, .22, .06)]);
  assert.equal(s.text, "We found no clear loss of speed on legs 1, 4. Progress towards the mark slipped late on leg 1 (0.16 m/s), but not by enough to be sure.");
  assert.match(s.missing, /Too few were alongside on leg 3\.$/);
  assert.match(steady([held(5, -.4, -.3, "faded", "faded")]).text, /^You lost speed late on leg 5 \(0\.40 m\/s\)\. Progress towards the mark faded on leg 5/);

  const round = (c, lost, into, out) => ({controls: [c], marks: ["M" + c], status: "measured", lost_s: lost, lost_in_s: into, lost_out_s: out});
  const rd = {...S15, roundings: {typical: [{group: "race", controls: [1], lost_s: 9}, {group: "race", controls: [3], lost_s: 10.6}]}};
  const r = M.answer(rd, {roundings: [round(1, 8.5, 4, 4), round(3, 13.9, .3, 13.6), {controls: [4], status: "unknown"}]}, "rounding");
  assert.equal(r.text, "Seconds lost: M1 9, against 9; M3 14, against 11 for the middle of the race top 15. M3 cost most compared with them, mostly after the mark.");
  assert.match(r.missing, /1 rounding could not be measured\.$/);

  const leg = (paid, same) => ({leg: 3, paid: {status: paid, side: "right"}, paid_equal_gybes: {status: same}});
  const run = l => M.answer({...S15, gybes: {legs: [l], typical: [{leg: 3, group: "race", gybe_count: 1, first_gybe_s: 200, mean_offset_m: 458}]}}, {gybes: [{leg: 3, supported: true, gybe_count: 3, first_gybe_s: 100, mean_offset_m: 99}]}, "down-way").text;
  assert.equal(run(leg("clear", "not_clear")), "Leg 3: you gybed 3 times, first after 1:40, and averaged 99 m right of the middle. The middle of the race top 15 gybed once, first after 3:20, and averaged 458 m right. Boats further right did better, but they also tended to gybe less, so we cannot tell which helped.");
  assert.match(run(leg("not_clear", "not_clear")), /Neither side clearly paid\.$/);

  const gate = (side, better) => M.answer({...S15, gatechoice: {gates: [{leg: 3, name: "Gate 3", status: "measured", upwind: {status: "likely", side: "left"}, outcome: better ? {status: "clear", better} : {status: "not_clear"}}]}}, {gatechoice: [{leg: 3, status: "measured", side, tacked_in_rounding: true}]}, "gate-mark").text;
  assert.equal(gate("right"), "At Gate 3 you rounded the right-hand mark looking downwind (left looking upwind) and tacked straight away. The other mark was probably a little further upwind. Neither mark clearly did better.");
  assert.match(gate("left", "left"), /It was probably .* left-hand mark did better\.$/);
});
test("what to practise comes from several races, for its own boat only", () => {
  const d = {cohort_sizes: {race: 15}, habits: {subject: "USA 1", text: "t", missing: "m"}};
  assert.deepEqual(M.answer(d, {sail: "USA 1"}, "practise"), {state: "partly", text: "t", missing: "m"});
  assert.equal(M.answer(d, {sail: "GBR 2"}, "practise"), null);
  assert.equal(M.answer({cohort_sizes: {race: 15}}, {sail: "USA 1"}, "practise"), null);
});
