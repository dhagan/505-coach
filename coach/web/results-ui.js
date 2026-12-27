(() => {
  "use strict";
  const data = JSON.parse(document.getElementById("payload").textContent);
  const M = ResultsModel, R = ReplayModel, store = M.create(data);
  const $ = id => document.getElementById(id);
  const knots = mps => mps * 1.9438444924406;
  let view = "questions", playing = false, frame = 0, last = 0, drawn = null;

  function el(tag, props = {}, ...children) {
    const node = document.createElement(tag);
    for (const [k, v] of Object.entries(props)) k in node ? node[k] = v : node.setAttribute(k, v);
    node.append(...children.filter(c => c !== null));
    return node;
  }
  const tag = status => el("span", {className: "tag" + (status === "candidate" ? "" : " warn")}, M.LABELS[status] || status);
  const option = (value, text) => el("option", {value}, text);
  const utc = us => M.clock(us) + " UTC";

  /* Fixed parts of the page */
  $("title").textContent = data.race + " results";
  document.title = data.race + " results · 505 Coach";
  const boatText = b => b.sail + (b.race_rank ? ", " + ordinal(b.race_rank) : ", " + b.score_raw) + (b.track.ordinal.length ? "" : " (no GPS)");
  function ordinal(n) {
    const end = n % 100 > 10 && n % 100 < 14 ? "th" : ["th", "st", "nd", "rd"][n % 10] || "th";
    return n + end;
  }
  const sorted = [...data.boats].sort((a, b) => (a.race_rank ?? 1e9) - (b.race_rank ?? 1e9) || a.sail.localeCompare(b.sail));
  $("boat").append(...sorted.map(b => option(b.sail, boatText(b))));
  $("part").append(option(M.WHOLE, "Whole race"),
    el("optgroup", {label: "Legs"}, ...data.controls.slice(1).map((c, i) =>
      option("leg:" + c.index, "Leg " + c.index + ": " + data.controls[i].name + " to " + c.name))),
    el("optgroup", {label: "Start, marks and finish"}, ...data.controls.map(c => option("event:" + c.index, c.name))));
  $("boat").onchange = e => store.selectBoat(e.target.value);
  $("part").onchange = e => store.selectPart(e.target.value);
  $("compare").onchange = e => store.selectCompare(e.target.value || null);

  for (const v of data.views) {
    $("nav").append(el("li", {}, el("a", {href: "#" + v.id, id: "nav-" + v.id, className: v.available ? "" : "missing"},
      v.title, v.available ? null : el("span", {className: "hidden-text"}, " (not available yet)"))));
    if (v.available) continue;
    $("unavailable").append(el("section", {className: "view", id: "view-" + v.id, "aria-labelledby": "h-" + v.id, hidden: true},
      el("h2", {id: "h-" + v.id}, v.title),
      el("p", {}, el("strong", {}, "Not available yet. "), "This analysis has not been done, so there are no numbers to show."),
      el("h3", {}, "What will be here"), el("p", {}, v.will_show),
      el("p", {className: "scope"}),
      el("h3", {}, "What you can use now"), el("p", {}, v.meanwhile),
      el("p", {className: "small muted"}, "Project " + (v.tasks.length > 1 ? "tasks" : "task") + " that will supply this: " +
        v.tasks.map(t => t.id + " (" + t.title + ")").join(", ") + ".")));
  }

  function showView() {
    const wanted = location.hash.slice(1);
    view = data.views.some(v => v.id === wanted) ? wanted : "questions";
    for (const v of data.views) {
      $("view-" + v.id).hidden = v.id !== view;
      if (v.id === view) $("nav-" + v.id).setAttribute("aria-current", "page");
      else $("nav-" + v.id).removeAttribute("aria-current");
    }
    stop();
    drawTrack(store.state());
  }
  addEventListener("hashchange", showView);

  /* Buttons that select part of the race. Rebuilding a list keeps keyboard focus. */
  function pick(part, state, className, ...children) {
    return el("button", {type: "button", className: "row " + className, "data-part": part,
      "aria-pressed": String(state.part === part), onclick: () => store.selectPart(part)}, ...children);
  }
  function fill(id, ...children) {
    const box = $(id), focus = box.contains(document.activeElement) && document.activeElement.dataset.part;
    box.replaceChildren(...children.filter(c => c !== null));
    if (focus) box.querySelector('[data-part="' + focus + '"]')?.focus();
  }
  const span = (className, ...children) => el("span", {className}, ...children);

  function summary(s) {
    const when = s.interval ? utc(s.interval.start) + " to " + utc(s.interval.end) + " (" +
      M.duration((s.interval.end - s.interval.start) / 1e6) + ")" : "No time to show";
    $("summary").replaceChildren(
      el("p", {}, el("strong", {}, s.sail + ", " + s.label), " ", tag(s.status)),
      el("p", {className: "num"}, when + (s.focus === null ? "" : ", centred on " + utc(s.focus))),
      el("p", {className: "small muted"}, s.note));
    for (const p of document.querySelectorAll(".scope")) p.textContent = s.interval ?
      "It will cover your current selection: " + s.sail + ", " + s.label + ", " + when + "." :
      "Your current selection, " + s.sail + ", " + s.label + ", has no time. " + s.note;
  }

  /* The way in: every coaching question, with what this race can say about it. */
  function questions() {
    const boat = store.boat(), all = data.questions.flatMap(g => g.questions), found = new Map(all.map(q => [q.id, M.answer(data, boat, q.id)]));
    const count = state => all.filter(q => (found.get(q.id)?.state || "not yet") === state).length;
    fill("questions",
      el("p", {}, all.length + " questions to ask after a race. For " + boat.sail + " we can answer " + count("answered") + ", partly answer " + count("partly") + ", and " + count("not yet") + " are not ready yet."),
      el("p", {className: "small muted"}, "Answers are for the whole race and come from GPS, not a wind instrument. Nobody has checked them by hand yet."),
      ...data.questions.flatMap(g => [el("h3", {}, g.title), el("ul", {className: "questions"}, ...g.questions.map(q => { const a = found.get(q.id);
        return el("li", {"data-question": q.id, "data-state": a ? a.state : "not yet"}, el("strong", {}, q.text),
          a ? el("p", {}, a.text) : el("p", {className: "muted"}, "Not ready yet."),
          a && a.missing ? el("p", {className: "small muted"}, a.missing) : "",
          a && q.view ? el("p", {className: "small"}, el("a", {href: "#" + q.view}, "See the evidence")) : ""); }))]));
  }

  function overview(s) {
    const boat = store.boat();
    if (!boat.legs.length) { fill("overview", el("p", {}, M.trackReason(boat) + " There are no leg times for it.")); return; }
    const whole = M.resolve(data, boat, M.WHOLE), timed = boat.legs.filter(l => l.elapsed_s !== undefined);
    const found = boat.events.filter(e => e.utc_us !== undefined && e.status !== "isolated");
    const fact = (name, value) => el("div", {}, el("dt", {}, name), el("dd", {className: "num"}, value));
    const longest = Math.max(1, ...timed.map(l => l.elapsed_s));
    const doubtful = boat.events.filter(e => !["candidate", "provisional_start_proxy"].includes(e.status));
    fill("overview",
      el("dl", {className: "facts"},
        fact("Published race result", boat.race_rank ? ordinal(boat.race_rank) : boat.score_raw),
        fact("Start to finish, by GPS", whole.status === "unresolved" ? "Not known" : M.duration((whole.interval.end - whole.interval.start) / 1e6)),
        fact("Start, marks and finish found", found.length + " of " + boat.events.length)),
      data.results_status === "provisional" ? el("p", {className: "small muted"}, "Race results are the organiser's provisional list.") : null,
      el("h3", {}, "Time on each leg"),
      el("p", {className: "small muted"}, "Minutes and seconds. Choose a leg to set it for the whole page."),
      el("ol", {className: "rows"}, ...boat.legs.map(l => el("li", {}, pick("leg:" + l.leg, s, "bar-row",
        span("name", M.legName(l)),
        l.elapsed_s === undefined ? tag(l.status) : span("num", M.duration(l.elapsed_s)),
        l.elapsed_s === undefined ? span("small muted track", M.legNote(boat, l)) :
          span("track", el("span", {className: "bar", style: "width:" + (100 * l.elapsed_s / longest) + "%"}))))),
      ),
      doubtful.length ? el("h3", {}, "Times to be careful with") : null,
      doubtful.length ? el("ul", {}, ...doubtful.map(e => el("li", {}, tag(e.status), " " + e.name + ". " + M.eventNote(e)))) : null,
      el("h3", {}, "Before you rely on this"),
      el("ul", {},
        el("li", {}, data.review_status === "unreviewed" ?
          "Start, mark and finish times are unreviewed. They are worked out from GPS and are not official roundings." :
          "Review status of start, mark and finish times: " + data.review_status + ". They are not official roundings."),
        el("li", {}, "The start time is provisional, which also affects the time for Leg 1."),
        el("li", {}, "A leg time shows how long it took, not why.")));
  }

  function eventDetail(e) {
    const parts = e.status === "candidate" ? [] : [M.eventNote(e)];
    if (e.basis === "close_mark_approach") parts.push("Timed at the closest point to " + e.nearest_mark + ", because the track does not quite reach the line between the marks.");
    else if (e.nearest_mark) parts.push("Crossed nearest to " + e.nearest_mark + ".");
    else if (e.distance_m !== undefined) parts.push("Closest GPS distance to the mark: " + e.distance_m.toFixed(0) + " m.");
    if (e.alternatives_us?.length) parts.push("Other possible times: " + e.alternatives_us.map(utc).join(", ") + ".");
    return parts.join(" ");
  }

  /* Place at each mark, change on each leg, and place through the race. */
  function placeChart(boat) {
    const n = data.controls.length - 1, W = 900, H = 250, L = 34, top = 22, bottom = 214, wide = (W - L - 14) / n;
    const known = boat.places.legs.filter(r => r.ladder_places), all = [...boat.places.marks.map(m => m.place), ...known.flatMap(r => r.ladder_places.filter(p => p !== null))];
    const worst = Math.max(5, ...all), y = p => top + (p - 1) / (worst - 1) * (bottom - top), x = (leg, k) => L + (leg - 1 + k / data.places.steps) * wide;
    const svg = sv("svg", {viewBox: `0 0 ${W} ${H}`, role: "img", class: "strip", "data-place-chart": "", "aria-label": "Place through the race for " + boat.sail + ". The table below gives the place at each mark."});
    for (const p of [...new Set([1, Math.round((worst + 1) / 2), worst])]) svg.append(sv("line", {x1: L, x2: W - 14, y1: y(p), y2: y(p), class: "grid"}), sv("text", {x: 0, y: y(p) + 4}, ordinal(p)));
    for (let leg = 1; leg <= n; leg++) svg.append(sv("text", {x: x(leg, data.places.steps / 2), y: H - 6, "text-anchor": "middle"}, "Leg " + leg));
    for (const r of known) {
      const pts = r.ladder_places.map((p, k) => [p, k]).filter(([p]) => p !== null);
      svg.append(sv("polyline", {class: "placeline", points: pts.map(([p, k]) => x(r.leg, k).toFixed(1) + "," + y(p).toFixed(1)).join(" ")}));
      for (const [p, k] of pts) svg.append(tip(sv("circle", {cx: x(r.leg, k), cy: y(p), r: 9, class: "hit"}), "Leg " + r.leg + ", " + utc(r.ladder_us[k]) + ": " + ordinal(p)));
    }
    for (const m of boat.places.marks) svg.append(tip(sv("circle", {cx: x(m.control + 1, 0), cy: y(m.place), r: 5, class: "placemark"}), data.controls[m.control].name + ": " + ordinal(m.place)),
      sv("text", {x: x(m.control + 1, 0), y: y(m.place) + 19, "text-anchor": m.control === n ? "end" : "middle", class: "strong"}, ordinal(m.place)));
    return svg;
  }
  function placesPart(boat) {
    if (!data.places) return [];
    if (!boat.places.marks.length) return [el("h3", {}, "Places"), el("p", {}, "No mark times were found for this boat.")];
    const change = v => v === null || v === undefined ? "Not known" : v === 0 ? "No change" : (v > 0 ? "Gained " : "Lost ") + Math.abs(v);
    const rows = data.controls.slice(1).map(c => {
      const m = boat.places.marks.find(x => x.control === c.index), r = boat.places.legs.find(x => x.leg === c.index), w = r && M.placeLoss(r), t = data.places.typical.find(x => x.leg === c.index && x.group === "race");
      return [c.name, m ? ordinal(m.place) + " of " + m.boats : "Not known", c.index === 1 ? "No place at the start" : change(r?.gained), c.index === 1 ? "" : change(t?.gained), w ? M.clock(w.start_us) + " to " + M.clock(w.end_us) : ""];
    });
    return [el("h3", {}, "Places"), el("div", {className: "scroll"}, placeChart(boat)),
      el("p", {className: "small muted"}, "Higher is better. Dots are places at the marks. The line is the order in which boats first got that far up or down the leg, so on a beat it can flatter a boat out to one side."),
      el("div", {className: "scroll"}, el("table", {className: "small num", "data-places": ""},
        el("thead", {}, el("tr", {}, ...["At", "Place by GPS", "On the leg before it", "Middle of the race top " + data.cohort_sizes.race, "Most of the loss (UTC)"].map(h => el("th", {scope: "col"}, h)))),
        el("tbody", {}, ...rows.map(r => el("tr", {}, el("th", {scope: "row"}, r[0]), ...r.slice(1).map(x => el("td", {}, x))))))),
      el("p", {className: "small muted"}, "Changes count only boats timed at both ends of a leg, so they can differ by a place or so from the places at the marks. Places are unofficial."),
      el("h3", {}, "Times")];
  }

  function timePart(boat) {
    if (!data.timesplit) return [];
    const rows = boat.timesplit.filter(r => r.group === "race"), gap = v => (v > 0 ? "+" : v < 0 ? "\u2212" : "") + Math.abs(v).toFixed(0) + " s";
    const cell = p => el("td", {}, Math.abs(p.seconds) < .5 ? "0 s" : gap(p.seconds), p.clear || Math.abs(p.seconds) < .5 ? "" : span("muted", " (not clear)"));
    return [el("h3", {}, "Where the time went"), !rows.length ? el("p", {}, "There is not enough GPS to split this boat's time.") :
      el("div", {className: "scroll"}, el("table", {className: "small num", "data-timesplit": ""},
        el("thead", {}, el("tr", {}, ...["Leg", "In all", "Sailing further", "Speed", "Turns", "Extra distance", "Boats compared"].map(h => el("th", {scope: "col"}, h)))),
        el("tbody", {}, ...rows.map(r => el("tr", {}, el("th", {scope: "row"}, "Leg " + r.leg), el("td", {}, gap(r.gap_s)), cell(r.parts.distance), cell(r.parts.speed),
          el("td", {}, ...cell(r.parts.turns).childNodes, r.unmeasured_turns ? span("muted", " (" + r.unmeasured_turns + " of " + r.turns + " not measured)") : ""),
          el("td", {}, (r.further_m < 0 ? "\u2212" : "+") + Math.abs(r.further_m).toFixed(0) + " m"), el("td", {}, r.boats)))))),
      el("p", {className: "small muted"}, "Plus means it cost you time against the average of the other boats in the race top " + data.cohort_sizes.race + "; minus means you gained. Not clear means the difference is within the spread between those boats. " + data.timesplit.limitations.join(" "))];
  }

  const plain = (name, heads, rows) => el("div", {className: "scroll"}, el("table", {className: "small num", ["data-" + name]: ""},
    el("thead", {}, el("tr", {}, ...heads.map(h => el("th", {scope: "col"}, h)))),
    el("tbody", {}, ...rows.map(r => el("tr", {}, el("th", {scope: "row"}, r[0]), ...r.slice(1).map(x => el("td", {}, x)))))));
  const notes = made => el("p", {className: "small muted"}, made.limitations.join(" "));

  function steadyPart(boat) {
    if (!data.heldspeed || !boat.heldspeed.length) return [];
    const signed = v => (v < 0 ? "\u2212" : "+") + Math.abs(v).toFixed(2), say = {faded: ", faded", gained: ", gained", no_clear_change: " (not clear)"};
    const cells = a => !a || a.status !== "compared" ? ["Not known", "Not known"] : ["speed_mps", "progress_mps"].map(k => signed(a.fade[k]) + " \u00b1 " + a.error[k].toFixed(2) + say[a.result[k]]);
    return [el("h3", {}, "Speed from early to late in the leg"), plain("steady", ["Leg", "Speed, against the fleet (m/s)", "Progress, against the fleet (m/s)", "Boats alongside", "Progress, against the race top " + data.cohort_sizes.race + " (m/s)"],
      boat.heldspeed.map(r => ["Leg " + r.leg, ...cells(r.against?.fleet), r.against?.fleet.status === "compared" ? r.against.fleet.boats : "", cells(r.against?.race)[1]])), notes(data.heldspeed)];
  }

  function runsPart(boat) {
    const offset = v => v === null || v === undefined ? "Not known" : Math.abs(v).toFixed(0) + " m " + (v > 0 ? "right" : "left"), first = v => v === null || v === undefined ? "None" : M.duration(v), out = [];
    if (data.gybes && boat.gybes.length) out.push(el("h3", {}, "Gybes and side of the runs"), plain("runs", ["Leg", "Boat", "Gybes", "First gybe after", "Average place, looking downwind"],
      boat.gybes.flatMap(r => { const t = data.gybes.typical.find(x => x.leg === r.leg && x.group === "race");
        return [["Leg " + r.leg, boat.sail, r.gybe_count ?? "Not known", first(r.first_gybe_s), offset(r.mean_offset_m)], ["", "Middle of the race top " + data.cohort_sizes.race, t?.gybe_count ?? "Not known", first(t?.first_gybe_s), offset(t?.mean_offset_m)]]; })), notes(data.gybes));
    if (data.gatechoice && data.gatechoice.gates.length) out.push(el("h3", {}, "Gate marks"), plain("gates", ["Gate", "You rounded, looking downwind", "Boats left / right", "Further upwind", "Did better"],
      data.gatechoice.gates.map(g => { const r = boat.gatechoice.find(x => x.leg === g.leg);
        return g.status !== "measured" ? [g.name, g.status === "no_choice" ? "One mark, so no choice" : "Not known", "", "", ""] :
          [g.name, r?.side ? r.side[0].toUpperCase() + r.side.slice(1) : "Not known", g.rounded.left + " / " + g.rounded.right, g.upwind.status === "likely" ? "Probably " + g.upwind.side : "Not known", g.outcome.status === "clear" ? g.outcome.better : "Not clear"]; })), notes(data.gatechoice));
    return out;
  }

  function roundingPart(boat) {
    if (!data.roundings || !boat.roundings.length) return [];
    const kn = v => v === null ? "?" : knots(v).toFixed(1), secs = v => v === null || v === undefined ? "Not known" : v.toFixed(1) + " s";
    return [el("h3", {}, "Mark roundings"), plain("roundings", ["Mark", "Lost", "Middle of the race top " + data.cohort_sizes.race, "Going in", "Coming out", "Knots in / slowest / out", "Place among boats measured"],
      boat.roundings.map(r => { const t = M.typicalRounding(data, r), m = data.roundings.marks.find(x => x.controls.join() === r.controls.join());
        return [r.marks.join(" and "), r.status === "measured" ? secs(r.lost_s) : "Not known: " + r.reason, secs(t?.lost_s), secs(r.lost_in_s), secs(r.lost_out_s), [r.speed_in_mps, r.slowest_mps, r.speed_out_mps].map(kn).join(" / "), r.place ? ordinal(r.place) + " of " + m.measured : ""]; })), notes(data.roundings)];
  }

  function legs(s) {
    const boat = store.boat(), other = s.compare && store.boat(s.compare);
    if (!boat.legs.length) { fill("legs", el("p", {}, M.trackReason(boat) + " There are no legs to show.")); return; }
    const rows = [];
    for (const e of boat.events) {
      const l = boat.legs[e.control - 1];
      if (l) {
        const o = other && other.legs[l.leg - 1], timed = l.elapsed_s !== undefined;
        rows.push(el("li", {}, pick("leg:" + l.leg, s, "leg-row", span("name", M.legName(l)),
          span("right", timed ? span("num name", M.duration(l.elapsed_s)) : null, tag(l.status)),
          span("detail num", timed ? (l.supported_distance_m / 1852).toFixed(2) + " nautical miles sailed over the ground, with GPS for " + M.percent(l.supported_fraction) + " of the leg." : M.legNote(boat, l)),
          other ? span("detail num", other.sail + ": " + (o?.elapsed_s !== undefined ? M.duration(o.elapsed_s) : "no time for this leg")) : null)));
      }
      rows.push(el("li", {}, pick("event:" + e.control, s, "", span("name", e.name),
        span("right", e.utc_us === undefined ? null : span("num name", utc(e.utc_us)), tag(e.status)),
        span("detail num", eventDetail(e)))));
    }
    const evidence = boat.events.map(e => el("tr", {}, el("th", {scope: "row"}, e.name),
      el("td", {className: "num"}, e.boat_ordinals ? e.boat_ordinals.join(", ") : "None"),
      el("td", {className: "num"}, e.bracket_us ? e.bracket_us.map(M.clock).join(" to ") : "None"),
      el("td", {}, e.status + (e.reason ? ": " + e.reason : ""))));
    fill("legs", ...timePart(boat), ...steadyPart(boat), ...runsPart(boat), ...placesPart(boat), el("p", {className: "muted small"}, "In course order. Choose a leg or mark to set it for the whole page. All of these are unofficial and " + data.review_status + "."),
      el("ol", {className: "rows course"}, ...rows),
      el("details", {}, el("summary", {}, "GPS records behind these times"),
        el("div", {className: "scroll"}, el("table", {className: "small"},
          el("thead", {}, el("tr", {}, ...["Where", "GPS record numbers", "Between (UTC)", "Status in the data"].map(h => el("th", {scope: "col"}, h)))),
          el("tbody", {}, ...evidence))),
        el("p", {className: "small muted hash"}, "Source file SHA-256: " + boat.source_id)));
  }

  /* Tacks and headers */
  const NS = "http://www.w3.org/2000/svg";
  function sv(tag, attrs = {}, ...children) {
    const node = document.createElementNS(NS, tag);
    for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
    node.append(...children);
    return node;
  }
  const STATE = {header: "Header", lift: "Lift", average: "Close to average", unknown: "Not known"};
  const SIDE = {port: "Port", starboard: "Starboard"};
  let picked = null;
  const degrees = d => ((Math.round(d) % 360) + 360) % 360;
  const tip = (node, text) => { node.append(sv("title", {}, text)); return node; };

  function splitBars(boat) {
    const kinds = [["starboard", "Starboard"], ["port", "Port"], ["maneuver", "Turning"], ["unknown", "Not known"]];
    return [el("div", {className: "legend small"}, ...kinds.map(([k, name]) => el("span", {}, el("i", {className: "key part-" + k}), name))),
      el("div", {className: "scroll"}, el("table", {className: "small num split"},
        el("thead", {}, el("tr", {}, ...["Leg", "Share of time", "Starboard", "Port", "Turning", "Not known", "Race top " + data.cohort_sizes.race + ", on starboard", "Overall top " + data.cohort_sizes.overall + ", on starboard"].map(h => el("th", {scope: "col"}, h)))),
        el("tbody", {}, ...boat.tacks.map(x => {
          const total = Object.values(x.seconds).reduce((a, b) => a + b, 0), leg = data.tacks.legs.find(l => l.leg === x.leg);
          const typical = c => c.starboard_share === null ? "No sides here" : Math.round(100 * c.starboard_share) + "% (" + c.boats + " boats)";
          const sided = x.seconds.port + x.seconds.starboard;
          return el("tr", {}, el("th", {scope: "row"}, "Leg " + x.leg + (leg.kind ? ", " + leg.kind : "")),
            el("td", {}, el("span", {className: "stack"}, ...kinds.filter(([k]) => x.seconds[k] > 0).map(([k, name]) =>
              el("i", {className: "part-" + k, style: "flex-grow:" + x.seconds[k] / total, title: name + " " + M.duration(x.seconds[k])})))),
            el("td", {}, M.duration(x.seconds.starboard) + (sided ? " (" + Math.round(100 * x.seconds.starboard / sided) + "%)" : "")),
            ...["port", "maneuver", "unknown"].map(k => el("td", {}, M.duration(x.seconds[k]))),
            el("td", {}, typical(leg.cohorts.race)), el("td", {}, typical(leg.cohorts.overall)));
        }))))];
  }

  /* The beat with the average wind blowing down the page, coloured by header and lift. */
  function beatMap(boat, row, leg) {
    const [a, b] = [boat.events[row.leg - 1].utc_us, boat.events[row.leg].utc_us], track = store.track(boat.sail);
    const segs = R.segments(track, a, b);
    if (!segs.length) return el("p", {}, "No GPS data for this leg.");
    const o = segs[0].from, cos = Math.cos(o.lat_deg * Math.PI / 180), turn = leg.wind_from_deg * Math.PI / 180;
    const xy = p => { const e = (p.lon_deg - o.lon_deg) * 111195 * cos, n = (p.lat_deg - o.lat_deg) * 111195;
      return [e * Math.cos(turn) - n * Math.sin(turn), -(e * Math.sin(turn) + n * Math.cos(turn))]; };
    const all = segs.flatMap(g => [xy(g.from), xy(g.to)]), xs = all.map(p => p[0]), ys = all.map(p => p[1]);
    const W = 460, H = 460, x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
    const k = Math.min((W - 110) / Math.max(50, x1 - x0), (H - 70) / Math.max(50, y1 - y0));
    const at = p => { const [x, y] = xy(p); return [W / 2 + (x - (x0 + x1) / 2) * k, H / 2 + (y - (y0 + y1) / 2) * k]; };
    const svg = sv("svg", {viewBox: `0 0 ${W} ${H}`, role: "img", class: "beat", "aria-label": "Track of " + boat.sail + " on leg " + row.leg + ", wind from the top. The list of tacks gives the same information."});
    const draw = (from, to, cls, text) => {
      for (const run of runs(R.segments(track, from, to)))
        svg.append(tip(sv("polyline", {class: cls, points: [run[0].from, ...run.map(g => g.to)].map(p => at(p).map(v => v.toFixed(1)).join(",")).join(" ")}), text));
    };
    draw(a, b, "path", "Turning, or not known");
    for (const t of row.tacks) for (const [from, to, state] of t.segments)
      draw(from, to, "path s-" + state + (picked === row.leg + ":" + t.tack ? " on" : ""), `Tack ${t.tack}, ${SIDE[t.side].toLowerCase()}: ${STATE[state].toLowerCase()}`);
    // Arrows fly with the wind, beside the boat, so shifts show as a change in slant.
    const count = 7;
    for (let i = 0; i < count; i++) {
      const t = a + (b - a) * (i + .5) / count, p = R.sample(track, t).position, w = M.windAt(data, boat, t);
      if (!p || !w) continue;
      const [x, y] = at(p), lean = ((w.from_deg - leg.wind_from_deg + 540) % 360) - 180, right = x > W / 2;
      svg.append(tip(sv("g", {class: "wind" + (w.moving ? "" : " mean"), transform: `translate(${x + (right ? 26 : -26)} ${y}) rotate(${lean})`},
        sv("path", {d: "M0-15V13M-5 6L0 14L5 6"})), "Wind from about " + degrees(w.from_deg) + "° at " + utc(t)));
      if (w.moving) svg.append(sv("text", {x: x + (right ? 36 : -36), y: y + 4, "text-anchor": right ? "start" : "end"}, degrees(w.from_deg) + "°"));
    }
    for (const t of row.tacks) {
      const p = R.sample(track, (t.start_us + t.end_us) / 2).position;
      if (!p) continue;
      const [x, y] = at(p);
      svg.append(sv("circle", {cx: x, cy: y, r: 10, class: "badge"}), sv("text", {x, y: y + 4, "text-anchor": "middle", class: "badge-text"}, t.tack));
    }
    return svg;
  }

  /* Wind direction through the beat, above the tacks sailed at the same time. */
  function windStrip(boat, row, leg) {
    const a = boat.events[row.leg - 1].utc_us, b = boat.events[row.leg].utc_us, W = 460, H = 190, L = 44, Rt = W - 8, top = 14, bottom = 112;
    const x = t => L + (t - a) / (b - a) * (Rt - L);
    const pts = []; for (let i = 0; i <= 60; i++) { const t = a + (b - a) * i / 60, w = M.windAt(data, boat, t); if (w?.moving) pts.push([t, ((w.from_deg - leg.wind_from_deg + 540) % 360) - 180]); }
    const svg = sv("svg", {viewBox: `0 0 ${W} ${H}`, role: "img", class: "strip", "aria-label": "Estimated wind direction through leg " + row.leg + " and the tacks sailed. The list of tacks gives the same information."});
    if (pts.length > 1) {
      const top5 = Math.max(5, Math.ceil(Math.max(...pts.map(p => Math.abs(p[1]))))), y = d => (top + bottom) / 2 - d / top5 * (bottom - top) / 2;
      for (const d of [top5, 0, -top5]) svg.append(sv("line", {x1: L, x2: Rt, y1: y(d), y2: y(d), class: "grid"}), sv("text", {x: 0, y: y(d) + 4}, degrees(leg.wind_from_deg + d) + "°"));
      svg.append(tip(sv("polyline", {class: "windline", points: pts.map(p => x(p[0]).toFixed(1) + "," + y(p[1]).toFixed(1)).join(" ")}), "Estimated wind direction"));
    } else svg.append(sv("text", {x: L, y: 60}, "Wind shifts are not clear on this leg"));
    for (const t of row.tacks) {
      for (const [from, to, state] of t.segments) svg.append(tip(sv("rect", {x: x(from), y: 128, width: Math.max(1, x(to) - x(from)), height: 22, class: "f-" + state}), "Tack " + t.tack + ": " + STATE[state].toLowerCase()));
      if (x(t.end_us) - x(t.start_us) > 14) svg.append(sv("text", {x: (x(t.start_us) + x(t.end_us)) / 2, y: 166, "text-anchor": "middle"}, t.tack));
    }
    svg.append(sv("text", {x: L, y: H - 4}, M.clock(a)), sv("text", {x: Rt, y: H - 4, "text-anchor": "end"}, M.clock(b) + " UTC"));
    return svg;
  }

  /* Plain figures for each leg and tack, beside the middle of each group of top boats. */
  function straightLegs(boat) {
    const measures = [["speed_mps", "Speed, m/s", 2], ["angle_deg", "Angle to the wind, degrees", 0], ["progress_mps", "Progress up or down wind, m/s", 2]];
    const groups = ["race", "overall"], show = (v, d) => v === null || v === undefined ? "Not known" : v.toFixed(d);
    const typical = (leg, side, cohort) => data.straightline.typical.find(t => t.leg === leg && t.side === side && t.cohort === cohort);
    return [el("p", {}, "Each leg on its own: you / race top " + data.cohort_sizes.race + " / overall top " + data.cohort_sizes.overall + ". These are plain averages for the leg, so boats sailing at different times had different wind."),
      el("div", {className: "scroll"}, el("table", {className: "small num", "data-straight-legs": ""},
        el("thead", {}, el("tr", {}, ...["Leg", "Tack", ...measures.map(m => m[1])].map(h => el("th", {scope: "col"}, h)))),
        el("tbody", {}, ...boat.straight_legs.flatMap(x => ["starboard", "port"].map(side => el("tr", {},
          el("th", {scope: "row"}, "Leg " + x.leg + ", " + x.kind), el("td", {}, SIDE[side]),
          ...measures.map(([k, , d]) => el("td", {}, [x[side], ...groups.map(c => typical(x.leg, side, c))].map(v => show(v && v[k], d)).join(" / ")))))))))];
  }

  /* Speed, angle and progress against the top boats on the same tack in the same minute. */
  function straightLine(boat) {
    if (!data.straightline) return [el("p", {}, "Straight-line speed has not been worked out for this page.")];
    const rows = boat.straightline.filter(c => c.cohort === "race" || c.cohort === "overall");
    if (!rows.length) return [el("p", {}, "No port or starboard sailing could be judged for this boat.")];
    const kinds = [["beat", "upwind"], ["run", "downwind"]].filter(([k]) => rows.some(r => r.kind === k));
    const name = c => (c === "race" ? "race" : "overall") + " top " + data.cohort_sizes[c];
    const give = e => e === null ? "" : " (± " + e.toFixed(e < 1 ? 2 : 1) + ")";
    const signed = (v, d) => (Number(v.toFixed(d)) > 0 ? "+" : Number(v.toFixed(d)) < 0 ? "−" : "") + Math.abs(v).toFixed(d);
    // A smaller angle to the wind is higher, on either point of sail.
    const angle = (v, kind) => Math.abs(v) < .05 ? "same" : Math.abs(v).toFixed(1) + "° " + (v <= 0 ? "higher" : kind === "run" ? "deeper" : "lower");
    const verdict = (r, word) => (word === "upwind" ? "Upwind" : "Downwind") + ", against the " + name(r.cohort) + ": " + (
      r.result.status === "clear_difference" ? "you did worse on " + r.result.weaker + " than on " + (r.result.weaker === "port" ? "starboard" : "port") + "." :
      r.result.status === "unknown" ? "we cannot compare your two tacks, because there was " + r.result.reason + "." :
      "no clear difference between your two tacks.");
    return [el("p", {className: "small muted"}, "Turns are left out. Each minute is compared with the middle of the top boats on the same leg and tack in that minute, so shared wind and current mostly cancel. The ± is one standard error."),
      ...kinds.flatMap(([kind, word]) => [
        ...rows.filter(r => r.kind === kind).map(r => el("p", {}, verdict(r, word))),
        el("div", {className: "scroll"}, el("table", {className: "small num", "data-straight": kind},
          el("thead", {}, el("tr", {}, ...["Against", "Tack", "Speed, m/s", "Angle to the wind", (word === "upwind" ? "Upwind" : "Downwind") + " progress, m/s", "Metres gained or lost", "Time compared"].map(h => el("th", {scope: "col"}, h)))),
          el("tbody", {}, ...rows.filter(r => r.kind === kind).flatMap(r => ["starboard", "port"].map(side => { const x = r[side];
            return el("tr", {}, el("th", {scope: "row"}, name(r.cohort)), el("td", {}, SIDE[side]),
              ...(x.seconds ? [signed(x.speed_mps, 2) + give(x.speed_error), angle(x.angle_deg, kind) + give(x.angle_error), signed(x.progress_mps, 2) + give(x.progress_error), signed(x.progress_metres, 0) + " m", M.duration(x.seconds) + ", " + x.tacks + (x.tacks === 1 ? " tack" : " tacks")] : ["Too few boats", "", "", "", ""]).map(t => el("td", {}, t))); })))))]),
      ...straightLegs(boat)];
  }

  /* Tacks held past the line from which the other tack would have reached the mark. */
  function overstands(boat) {
    if (!data.laylines) return [el("p", {}, "Laylines have not been worked out for this page.")];
    if (!boat.laylines.length) return [el("p", {}, "No beat could be judged for this boat.")];
    const CALL = {overstood: "Overstood", short: "Overstood, but only briefly", possible: "Too close to call"};
    const CAUSE = {sailed_past: "Sailed past the line", shift: "The wind moved the line"};
    const rows = boat.laylines.flatMap(r => r.tacks.map(t => [r.leg, t]));
    return [el("p", {className: "small muted"}, "You have overstood when you are past the point where the other tack would have reached the mark. We count it only when you were clearly past and lost " + data.laylines.short_lengths + " boat lengths or more by it."),
      ...boat.laylines.map(r => { const peers = data.laylines.typical.filter(t => t.leg === r.leg);
        return el("p", {}, "Leg " + r.leg + ": " + (!r.judged ? "your tacks could not be judged." : !r.overstood ? "no clear overstand." : "overstood " + (r.overstood === 1 ? "once" : r.overstood + " times") + ", for " + M.duration(r.overstood_s) + ", adding about " + r.extra_m.toFixed(0) + " m or " + r.extra_s.toFixed(0) + " s.") +
          (r.unknown ? " " + r.unknown + (r.unknown === 1 ? " tack" : " tacks") + " could not be judged, because too few boats were on both tacks then." : "") + " " +
          peers.map(t => t.boats_overstood + " of " + t.boats + " in the " + (t.cohort === "race" ? "race" : "overall") + " top " + data.cohort_sizes[t.cohort] + " overstood").join("; ") + "."); }),
      rows.length ? el("div", {className: "scroll"}, el("table", {className: "small num", "data-overstands": ""},
        el("thead", {}, el("tr", {}, ...["Leg and tack", "Call", "Reached the line", "Held on for", "Past the line", "Extra distance", "Why"].map(h => el("th", {scope: "col"}, h)))),
        el("tbody", {}, ...rows.map(([leg, t]) => el("tr", {}, el("th", {scope: "row"}, "Leg " + leg + ", tack " + t.tack + ", " + SIDE[t.side].toLowerCase()),
          ...[CALL[t.status], M.clock(t.layline_us), M.duration(t.overstood_s), t.past_m.toFixed(0) + " m", t.extra_m.toFixed(0) + " m", (t.status !== "possible" && CAUSE[t.cause]) || "Not known"].map(x => el("td", {}, x))))))) : ""];
  }

  /* From a set distance below the windward mark to the mark itself. */
  function topOfBeat(boat) {
    if (!data.topcone) return [el("p", {}, "The top of the beat has not been worked out for this page.")];
    const show = (v, f) => v === null || v === undefined ? "Too few boats" : f(v), whole = v => v.toFixed(0) + " m", either = v => v > 0 ? "+" + v : String(v).replace("-", "−");
    const line = (name, x) => [name, x.side || "Any", show(x.seconds, M.duration), show(x.tacks, String), show(x.needed_m, whole), show(x.metres, whole), show(x.places_gained, either)];
    const typical = (r, group, side) => data.topcone.typical.find(t => t.leg === r.leg && t.radius_m === r.radius_m && t.group === group && t.side === side);
    return [el("p", {className: "small muted"}, "Left and right are looking upwind. Shortest route is what was left to sail on the two tacks from where the boat came in: about the same as the distance if it was already on the layline, and much more from the middle."),
      ...boat.topcone.flatMap(r => [el("h4", {}, "Leg " + r.leg + ", last " + r.radius_m + " m"),
        r.status !== "measured" ? el("p", {}, "Not known. " + r.reason + ".") : "",
        el("div", {className: "scroll"}, el("table", {className: "small num", "data-cone": r.leg + "-" + r.radius_m},
          el("thead", {}, el("tr", {}, ...["Boats", "Came in from", "Time to the mark", "Tacks", "Shortest route", "Sailed", "Places gained"].map(h => el("th", {scope: "col"}, h)))),
          el("tbody", {}, ...[...(r.status === "measured" ? [line(boat.sail, r)] : []),
            ...["race", "overall"].map(c => { const t = typical(r, c, null); return line((c === "race" ? "Race" : "Overall") + " top " + data.cohort_sizes[c] + " (" + t.boats + ")", t); }),
            ...["left", "middle", "right"].map(side => { const t = typical(r, "fleet", side); return line("Whole fleet (" + t.boats + ")", t); })]
            .map(cells => el("tr", {}, el("th", {scope: "row"}, cells[0]), ...cells.slice(1).map(c => el("td", {}, c)))))))])];
  }

  /* Which side of the middle line, and how much of the long tack came first. */
  function sideOfBeat(boat) {
    if (!data.courseside) return [el("p", {}, "The side of the beat has not been worked out for this page.")];
    const place = v => v === null ? "Not known" : Math.abs(v).toFixed(0) + " m " + (v > 0 ? "right" : "left"), pc = v => v === null || v === undefined ? "Not known" : (100 * v).toFixed(0) + "%";
    return [el("p", {className: "small muted"}, "Left and right are looking at the windward mark, from one middle line for the whole fleet."),
      ...boat.courseside.flatMap(r => {
        const leg = data.courseside.legs.find(l => l.leg === r.leg), all = Object.values(r.seconds).reduce((a, b) => a + b, 0), peers = ["race", "overall", "fleet"].map(g => data.courseside.typical.find(t => t.leg === r.leg && t.group === g));
        const names = {race: "Race top " + data.cohort_sizes.race, overall: "Overall top " + data.cohort_sizes.overall, fleet: "Whole fleet"};
        return [el("h4", {}, "Leg " + r.leg),
          el("p", {}, (leg.paid.status === "clear" ? "Boats further " + leg.paid.side + " did better, after allowing for their regatta standing." : leg.paid.status === "not_clear" ? "Neither side clearly paid, after allowing for each boat's regatta standing." : "We cannot say which side paid: " + leg.paid.reason + ".") +
            (r.supported ? " The furthest you went was " + place(r.furthest_m) + " of the middle." : " GPS is missing for part of your leg.") + (leg.long_tack.side ? " The longer tack was " + leg.long_tack.side + "." : " The two tacks were about equal.")),
          el("div", {className: "scroll"}, el("table", {className: "small num", "data-side": r.leg},
            el("thead", {}, el("tr", {}, ...["Boats", "Average place", "Time on the left", "Time on the right", ...(leg.long_tack.side ? ["Longer tack, first half", "Longer tack, second half"] : [])].map(h => el("th", {scope: "col"}, h)))),
            el("tbody", {}, ...[[boat.sail, r.mean_offset_m, all ? r.seconds.left / all : null, all ? r.seconds.right / all : null, r.long_first, r.long_second],
              ...peers.map(t => [names[t.group] + " (" + t.boats + ")", t.mean_offset_m, t.left_share, t.right_share, t.long_first, t.long_second])]
              .map(c => el("tr", {}, el("th", {scope: "row"}, c[0]), ...[place(c[1]), pc(c[2]), pc(c[3]), ...(leg.long_tack.side ? [pc(c[4]), pc(c[5])] : [])].map(x => el("td", {}, x)))))))];
      })];
  }

  function startView() {
    const boat = store.boat(), s = boat.start;
    if (!data.start) { fill("start", el("p", {}, "The start has not been worked out for this page.")); return; }
    if (!s) { fill("start", el("p", {}, M.trackReason(boat))); return; }
    if (s.status !== "measured") { fill("start", el("p", {}, "We could not find a clear crossing of the start gate for this boat.")); return; }
    const show = (v, f) => v === null || v === undefined ? "Not known" : f(v), whole = u => v => v.toFixed(0) + u, signed = v => { const n = Math.round(v); return (n > 0 ? "+" : n < 0 ? "−" : "") + Math.abs(n) + " m"; };
    const peers = ["race", "overall", "fleet"].map(g => data.start.typical.find(t => t.group === g)), columns = [s, ...peers];
    const rows = [["Started after the gate opened", x => show(x.after_opening_s, whole(" s"))], ["Behind the gate boat's GPS", x => show(x.behind_gate_boat_m, whole(" m"))],
      ["Speed crossing", x => show(x.crossing_mps, v => knots(v).toFixed(1) + " kn")], ["Share of own settled speed", x => show(x.crossing_share, v => (100 * v).toFixed(0) + "%")],
      ...s.after.flatMap((a, i) => [["Gained on neighbours after " + a.seconds + " s", x => show(x.after[i].gained_m, signed)], ["Behind the leader after " + a.seconds + " s", x => show(x.after[i].behind_leader_m, whole(" m"))]]),
      ["First tack, after starting", x => show(x.first_tack_s, M.duration)]];
    fill("start",
      el("p", {}, "You started " + s.order + " of " + s.boats_started + ". The last boat started " + M.duration(data.start.last_start_s) + " after the gate opened."),
      ...s.after.filter(a => a.gained_m !== null).map(a => el("p", {}, "After " + a.seconds + " seconds you had gained on " + a.beaten + " of the " + a.neighbours + " boats that started within " + data.start.window_s + " seconds of you.")),
      el("div", {className: "scroll"}, el("table", {className: "small num", "data-start": ""},
        el("thead", {}, el("tr", {}, ...["", boat.sail, "Race top " + data.cohort_sizes.race, "Overall top " + data.cohort_sizes.overall, "Whole fleet"].map(h => el("th", {scope: "col"}, h)))),
        el("tbody", {}, ...rows.map(([name, f]) => el("tr", {}, el("th", {scope: "row"}, name), ...columns.map(x => el("td", {}, f(x)))))))),
      el("p", {className: "small muted"}, "Gains and gaps are measured upwind. The other columns show the middle boat of each group."),
      el("p", {}, el("button", {type: "button", onclick: () => { store.selectPart("leg:1"); store.setCursor(s.start_us); location.hash = "track"; }}, "Show the start on Track and speed")),
      el("h3", {}, "Before you rely on this"), el("ul", {}, ...data.start.limitations.concat("Nobody has checked these starts by hand yet.").map(t => el("li", {}, t))));
  }

  /* Every turn of one kind laid over the others: wind from the top, all turned the same way. */
  function overlay(boat, kind, turns, worst) {
    const track = store.track(boat.sail), W = 420, H = 300, before = 20, after = 35, lines = [];
    for (const t of turns) {
      const middle = (t.start_us + t.end_us) / 2, o = R.sample(track, middle).position, leg = data.tacks?.legs.find(l => l.leg === t.leg);
      if (!o || !leg) continue;
      const cos = Math.cos(o.lat_deg * Math.PI / 180), turn = leg.wind_from_deg * Math.PI / 180, flip = t.onto === "port" ? 1 : -1, points = [];
      for (let k = -before; k <= after; k++) {
        const p = R.sample(track, middle + k * 1e6).position;
        if (!p) { points.push(null); continue; }
        const e = (p.lon_deg - o.lon_deg) * 111195 * cos, n = (p.lat_deg - o.lat_deg) * 111195;
        points.push([flip * (e * Math.cos(turn) - n * Math.sin(turn)), -(e * Math.sin(turn) + n * Math.cos(turn))]);
      }
      lines.push({t, points});
    }
    const all = lines.flatMap(l => l.points.filter(Boolean));
    if (!all.length) return "";
    const xs = all.map(p => p[0]), ys = all.map(p => p[1]), x0 = Math.min(...xs), y0 = Math.min(...ys), wide = Math.max(...xs) - x0, tall = Math.max(...ys) - y0, k = Math.min((W - 40) / wide, (H - 60) / tall);
    const at = p => (20 + ((W - 40) - k * wide) / 2 + k * (p[0] - x0)).toFixed(1) + " " + (35 + k * (p[1] - y0)).toFixed(1);
    const svg = sv("svg", {viewBox: `0 0 ${W} ${H}`, role: "img", class: "beat", "data-overlay": kind, "aria-label": lines.length + " " + kind + "s laid over each other with the wind from the top. The table lists each one."});
    lines.sort((a, b) => (a.t === worst) - (b.t === worst));
    for (const l of lines) { let d = "", pen = false; for (const p of l.points) { if (p) d += (pen ? "L" : "M") + at(p); pen = !!p; }
      svg.append(tip(sv("path", {d, class: "path " + (l.t === worst ? "s-header" : "s-average")}), M.clock(l.t.start_us) + ", leg " + l.t.leg)); }
    svg.append(sv("text", {x: 20, y: 20}, "↓ Wind"));
    const metres = [5, 10, 20, 50, 100].find(m => k * m >= 40) || 100;
    svg.append(sv("path", {d: `M20 ${H - 12}h${k * metres}`, class: "windline"}), sv("text", {x: 26 + k * metres, y: H - 8}, metres + " m"));
    return svg;
  }

  function turnsView() {
    const boat = store.boat();
    if (!data.turncost) { fill("maneuvers", el("p", {}, "The cost of turns has not been worked out for this page.")); return; }
    if (!boat.turns.length) { fill("maneuvers", el("p", {}, boat.legs.length ? "No tack or gybe was found that could be measured for this boat." : M.trackReason(boat))); return; }
    const speeds = t => [t.entry_mps, t.slowest_mps, t.exit_mps].map(v => knots(v).toFixed(1)).join(" / ");
    fill("maneuvers",
      el("p", {}, "How much progress up or down the wind each turn cost, compared with your own sailing just before and just after it. This does not say whether the turn was worth making."),
      ...roundingPart(boat),
      ...["tack", "gybe"].flatMap(kind => {
        const turns = boat.turns.filter(t => t.kind === kind), known = turns.filter(t => t.status === "measured").sort((a, b) => b.lost_m - a.lost_m), worst = known[0];
        if (!turns.length) return [el("h3", {}, kind === "tack" ? "Tacks" : "Gybes"), el("p", {}, "None found outside the mark roundings.")];
        const typical = (group, onto) => data.turncost.typical.find(t => t.kind === kind && t.group === group && t.onto === onto);
        const own = onto => { const x = known.filter(t => t.onto === onto).map(t => t.lost_m).sort((a, b) => a - b), n = x.length >> 1; return !x.length ? "none measured" : (x.length % 2 ? x[n] : (x[n - 1] + x[n]) / 2).toFixed(0) + " m (" + x.length + ")"; };
        const peer = (group, onto) => { const t = typical(group, onto); return t.lost_m === null ? "too few" : t.lost_m.toFixed(0) + " m (" + t.turns + ")"; };
        return [el("h3", {}, kind === "tack" ? "Tacks" : "Gybes"),
          el("p", {className: "small muted"}, "One " + kind + " is only good to about " + data.turncost.noise[kind].spread_m.toFixed(0) + " m, so trust the middle of several more than any single one."),
          el("div", {className: "scroll"}, el("table", {className: "small num"}, el("thead", {}, el("tr", {}, ...["Middle loss, and how many", boat.sail, "Race top " + data.cohort_sizes.race, "Overall top " + data.cohort_sizes.overall].map(h => el("th", {scope: "col"}, h)))),
            el("tbody", {}, ...["port", "starboard"].map(onto => el("tr", {}, el("th", {scope: "row"}, "Onto " + onto), ...[own(onto), peer("race", onto), peer("overall", onto)].map(c => el("td", {}, c))))))),
          el("h4", {}, "All your " + kind + "s together"),
          el("p", {className: "small muted"}, "From 20 seconds before to 35 seconds after. " + (kind === "tack" ? "Tacks" : "Gybes") + " onto starboard are mirrored so they all turn the same way." + (worst ? " The thick line is the one that cost most." : "")),
          el("div", {className: "plots"}, overlay(boat, kind, turns, worst)),
          el("h4", {}, "Most costly first"),
          el("div", {className: "scroll"}, el("table", {className: "small num", "data-turns": kind},
            el("thead", {}, el("tr", {}, ...["Time", "Leg", "Onto", "Lost", "Speed in / slowest / out, knots", "Turn"].map(h => el("th", {scope: "col"}, h)))),
            el("tbody", {}, ...known.concat(turns.filter(t => t.status !== "measured")).map(t => el("tr", {},
              el("th", {scope: "row"}, el("button", {type: "button", onclick: () => { store.selectPart("leg:" + t.leg); store.setCursor(t.start_us); location.hash = "track"; }}, M.clock(t.start_us))),
              ...[String(t.leg), t.onto, t.status === "measured" ? t.lost_m.toFixed(0) + " m, " + t.lost_s.toFixed(1) + " s" : "Not known: " + t.reason, speeds(t), t.turn_deg.toFixed(0) + "° in " + t.turn_seconds.toFixed(0) + " s"].map(c => el("td", {}, c)))))))];
      }),
      el("h3", {}, "Before you rely on this"), el("ul", {}, ...data.turncost.limitations.concat("Nobody has checked these turns by hand yet.").map(t => el("li", {}, t))));
  }

  function tacksView(s) {
    const box = $("tacks"), boat = store.boat();
    const say = (...text) => box.replaceChildren(...text.map(t => el("p", {}, t)));
    if (!data.tacks) { say("Tacks have not been worked out for this page."); return; }
    if (!boat.tacks.length) { say(M.trackReason(boat).startsWith("No usable") ? "No leg has both a start and an end time for this boat." : M.trackReason(boat)); return; }
    const chosen = s.part.startsWith("leg:") ? Number(s.part.slice(4)) : null;
    const rows = boat.tacks.filter(r => r.tacks.length && (chosen ? r.leg === chosen : data.tacks.legs.find(l => l.leg === r.leg).kind === "beat"));
    const focus = box.contains(document.activeElement) && document.activeElement.dataset.tack;
    box.replaceChildren(
      el("p", {className: "small muted"}, "Estimates from GPS tracks, not from a wind instrument. A header is where the wind swung towards your bow, compared with your own average on that beat; a lift is the opposite."),
      ...rows.flatMap(row => {
        const leg = data.tacks.legs.find(l => l.leg === row.leg);
        const total = k => row.tacks.reduce((n, t) => n + t.state_seconds[k], 0), known = total("header") + total("lift") + total("average");
        return [el("h3", {}, M.legName(boat.legs[row.leg - 1]) + ", " + leg.kind),
          el("p", {}, leg.kind !== "beat" ? "Headers and lifts are estimated on beats only." : leg.shift_status !== "supported" ?
            "We cannot say when you were on a header here. Port and starboard boats did not swing together, so no wind shift is clear. The arrows show the average wind only." :
            "We think you were on a header for about " + M.duration(Math.round(total("header") / 10) * 10) + " and a lift for about " + M.duration(Math.round(total("lift") / 10) * 10) + ", out of " + M.duration(known) + " we could judge."),
          leg.shift_status === "supported" && M.windDoubt(data, row.leg) ? el("p", {"data-winddoubt": ""}, M.windDoubt(data, row.leg)) : "",
          el("div", {className: "legend small"}, ...["header", "lift", "average", "unknown"].map(k => el("span", {}, el("i", {className: "key b-" + k}), STATE[k])), el("span", {}, "↓ Wind")),
          el("div", {className: "plots"},
            el("div", {}, el("h4", {}, "Track, with the average wind from the top"), beatMap(boat, row, leg)),
            el("div", {}, el("h4", {}, "Wind direction (true) and your tacks"), windStrip(boat, row, leg))),
          el("ol", {className: "rows"}, ...row.tacks.map(t => { const id = row.leg + ":" + t.tack; return el("li", {},
            el("button", {type: "button", className: "row tack-row", "data-tack": id, "aria-pressed": String(picked === id), onclick: () => { picked = picked === id ? null : id; tacksView(store.state()); }},
              span("name", "Tack " + t.tack + ", " + SIDE[t.side].toLowerCase() + " "), span("right num", M.clock(t.start_us) + " to " + M.clock(t.end_us) + ", " + M.duration(t.seconds)),
              span("detail", M.tackNote(t, leg)))); })),
          el("p", {}, el("button", {type: "button", onclick: () => {
            const t = row.tacks.find(t => picked === row.leg + ":" + t.tack);
            store.selectPart("leg:" + row.leg); if (t) store.setCursor(t.start_us); location.hash = "track"; }}, "Show this leg on Track and speed"))];
      }),
      rows.length ? "" : el("p", {}, chosen ? "This leg has one main course, so it has no port and starboard tacks to compare." : "No beat could be analysed for this boat."),
      el("h3", {}, "Time on port and starboard"), ...splitBars(boat),
      el("h3", {}, "Side of the beat"), ...sideOfBeat(boat),
      el("h3", {}, "Overstanding the windward mark"), ...overstands(boat),
      el("h3", {}, "Top of the beat"), ...topOfBeat(boat),
      el("h3", {}, "Straight-line speed on each tack"), ...straightLine(boat),
      el("h3", {}, "Before you rely on this"), el("ul", {}, ...data.tacks.limitations.concat(data.straightline ? data.straightline.limitations : [], data.laylines ? data.laylines.limitations : [], data.topcone ? data.topcone.limitations : [], data.courseside ? data.courseside.limitations : [], data.shifts ? data.shifts.limitations : [], data.windcheck ? data.windcheck.limitations : []).map(t => el("li", {}, t)), el("li", {}, "Nobody has checked these tacks by hand yet.")));
    if (focus) box.querySelector('[data-tack="' + focus + '"]')?.focus();
  }

  /* Track and speed */
  const css = name => getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  const shown = s => [{track: store.track(s.sail), color: css("--boat")}].concat(
    s.compare ? [{track: store.track(s.compare), color: css("--other")}] : []);
  function canvas(id) {
    const c = $(id), dpr = devicePixelRatio || 1, w = c.clientWidth, h = c.clientHeight;
    const W = Math.round(w * dpr), H = Math.round(h * dpr);
    if (c.width !== W || c.height !== H) { c.width = W; c.height = H; }
    const ctx = c.getContext("2d");
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, w, h); ctx.font = "12px system-ui"; ctx.lineJoin = "round";
    return {ctx, w, h};
  }
  function line(ctx, points, color, width) {
    ctx.strokeStyle = color; ctx.lineWidth = width; ctx.beginPath();
    points.forEach((p, i) => i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1])); ctx.stroke();
  }
  function dot(ctx, x, y, color, solid) {
    ctx.beginPath(); ctx.arc(x, y, 6, 0, 2 * Math.PI); ctx.fillStyle = solid ? color : css("--surface");
    ctx.fill(); ctx.lineWidth = 2.5; ctx.strokeStyle = color; ctx.stroke();
  }
  /* Join touching segments only, so missing data stays a visible break. */
  function runs(segments) {
    const out = [];
    for (const s of segments) {
      const run = out[out.length - 1];
      if (run && run[run.length - 1].end === s.start) run.push(s); else out.push([s]);
    }
    return out;
  }
  function geometry(s) {
    const lines = shown(s).map(x => ({...x, runs: runs(R.segments(x.track, s.interval.start, s.interval.end))}));
    const all = lines.flatMap(l => l.runs.flat().flatMap(g => [g.from, g.to]));
    const o = all[0] || {lat_deg: 0, lon_deg: 0}, cos = Math.cos(o.lat_deg * Math.PI / 180);
    const local = p => [(((p.lon_deg - o.lon_deg + 540) % 360) - 180) * 111195 * cos, (p.lat_deg - o.lat_deg) * 111195];
    const box = [Infinity, -Infinity, Infinity, -Infinity];
    let fastest = 5;
    for (const p of all) {
      const [x, y] = local(p);
      box[0] = Math.min(box[0], x); box[1] = Math.max(box[1], x); box[2] = Math.min(box[2], y); box[3] = Math.max(box[3], y);
    }
    for (const l of lines) for (const g of l.runs.flat()) fastest = Math.max(fastest, knots(g.speed_mps));
    return {lines, local, box: all.length ? box : [0, 1, 0, 1], top: Math.ceil(fastest / 5) * 5, empty: !all.length};
  }
  function drawMap(s, g) {
    const {ctx, w, h} = canvas("map"), [x0, x1, y0, y1] = g.box, muted = css("--muted");
    const scale = Math.min((w - 90) / Math.max(20, x1 - x0), (h - 80) / Math.max(20, y1 - y0));
    const at = p => { const [x, y] = g.local(p); return [w / 2 + (x - (x0 + x1) / 2) * scale, h / 2 - (y - (y0 + y1) / 2) * scale]; };
    for (const l of g.lines) for (const run of l.runs) line(ctx, [at(run[0].from), ...run.map(q => at(q.to))], l.color, 2);
    const boat = store.boat(), used = [];
    for (const e of boat.events) {
      if (e.utc_us === undefined || e.utc_us < s.interval.start || e.utc_us > s.interval.end) continue;
      const p = R.sample(g.lines[0].track, e.utc_us).position;
      if (!p) continue;
      const [x, y] = at(p), width = ctx.measureText(e.name).width;
      line(ctx, [[x - 4, y - 4], [x + 4, y + 4]], css("--ink"), 2); line(ctx, [[x - 4, y + 4], [x + 4, y - 4]], css("--ink"), 2);
      const lx = x + 10 + width > w - 4 ? x - 10 - width : x + 10;
      let ly = y + 4;
      while (used.some(u => Math.abs(u.y - ly) < 14 && lx < u.x + u.width && u.x < lx + width)) ly += 14;
      used.push({x: lx, y: ly, width});
      ctx.lineWidth = 4; ctx.strokeStyle = css("--surface"); ctx.strokeText(e.name, lx, ly);
      ctx.fillStyle = css("--ink"); ctx.fillText(e.name, lx, ly);
    }
    for (const l of g.lines) {
      const q = R.sample(l.track, s.cursor);
      if (q.position) dot(ctx, ...at(q.position), l.color, q.position_status === "observed");
    }
    /* Wind arrows for the chosen boat, where the fleet's angles give a direction. */
    let arrows = 0;
    for (let i = 0; i < 8; i++) {
      const t = s.interval.start + (s.interval.end - s.interval.start) * (i + .5) / 8, p = R.sample(g.lines[0].track, t).position, v = M.windAt(data, boat, t);
      if (!p || !v) continue;
      const [x, y] = at(p), to = (v.from_deg + 180) * Math.PI / 180, ux = Math.sin(to), uy = -Math.cos(to), cx = x + 24, cy = y;
      if (used.some(q => cx > q.x - 16 && cx < q.x + q.width + 16 && Math.abs(cy - q.y) < 28)) continue;
      const tipAt = [cx + ux * 14, cy + uy * 14], wing = q => [tipAt[0] - 8 * (ux * Math.cos(q) - uy * Math.sin(q)), tipAt[1] - 8 * (ux * Math.sin(q) + uy * Math.cos(q))];
      line(ctx, [[cx - ux * 14, cy - uy * 14], tipAt], css("--ink"), 1.5); line(ctx, [wing(.5), tipAt, wing(-.5)], css("--ink"), 1.5);
      arrows++;
    }
    $("wind-note").hidden = !arrows;
    const power = 10 ** Math.floor(Math.log10(90 / scale)), metres = [5, 2, 1].map(k => k * power).find(m => m * scale <= 90);
    line(ctx, [[12, h - 12], [12 + metres * scale, h - 12]], muted, 2);
    ctx.fillStyle = muted; ctx.fillText(metres + " m", 12, h - 18); ctx.fillText("N ↑", 12, 18);
    if (g.empty) ctx.fillText("No GPS data in this time", 12, h / 2);
  }
  let plot = {left: 32, right: 100};
  function drawSpeed(s, g) {
    const {ctx, w, h} = canvas("speed"), left = 32, right = w - 12, top = 14, bottom = h - 26, muted = css("--muted");
    plot = {left, right};
    const span = Math.max(1, s.interval.end - s.interval.start), x = t => left + (t - s.interval.start) / span * (right - left);
    const y = k => bottom - k / g.top * (bottom - top);
    ctx.fillStyle = muted;
    for (let k = 0; k <= g.top; k += 5) { line(ctx, [[left, y(k)], [right, y(k)]], css("--grid"), 1); ctx.fillText(k, 8, y(k) + 4); }
    for (let i = 0; i <= 3; i++) {
      const text = M.duration(span * i / 3e6), width = ctx.measureText(text).width;
      ctx.fillText(text, Math.min(right - width, Math.max(left, left + (right - left) * i / 3 - width / 2)), h - 8);
    }
    for (const l of g.lines) for (const run of l.runs)
      line(ctx, run.flatMap(q => [[x(q.start), y(knots(q.speed_mps))], [x(q.end), y(knots(q.speed_mps))]]), l.color, 1.5);
    line(ctx, [[x(s.cursor), top], [x(s.cursor), bottom]], css("--ink"), 1);
    for (const l of g.lines) {
      const v = R.sample(l.track, s.cursor).speed_mps;
      if (v !== null) dot(ctx, x(s.cursor), y(knots(v)), l.color, true);
    }
  }
  const POSITION = {observed: "Recorded", "estimated between fixes": "Estimated between two GPS records", "outside track coverage": "Outside this boat's recording"};
  function readout(s, g) {
    const now = [], evidence = [];
    for (const l of g.lines) {
      const q = R.sample(l.track, s.cursor), none = l.track.fixes.length ? null : M.trackReason(store.boat(l.track.sail));
      now.push(el("tr", {}, el("th", {scope: "row"}, l.track.sail),
        el("td", {className: "num"}, q.speed_mps === null ? "No GPS speed here" : knots(q.speed_mps).toFixed(1) + " kn"),
        el("td", {}, none || POSITION[q.position_status] || "GPS data missing here")));
      evidence.push(el("tr", {}, el("th", {scope: "row"}, l.track.sail),
        el("td", {className: "num"}, (q.position_ordinals.join(" to ") || "None") + ", " + q.position_status),
        el("td", {className: "num"}, q.edge ? q.edge.from_ordinal + " to " + q.edge.to_ordinal + ", " + q.speed_status : "None"),
        el("td", {className: "num"}, q.position ? q.position.lat_deg.toFixed(6) + ", " + q.position.lon_deg.toFixed(6) : "None"),
        el("td", {className: "hash"}, l.track.source_id || "None")));
    }
    $("now").replaceChildren(...now); $("evidence").replaceChildren(...evidence);
  }
  function drawTrack(s) {
    if (view !== "track") return;
    $("track-body").hidden = !s.interval;
    $("track-missing").replaceChildren(...(s.interval ? [] : [el("p", {}, "There is no time to show for this selection. " + s.note), el("p", {}, "Choose another leg or mark, or the whole race.")]));
    if (!s.interval) return;
    const {start, end} = s.interval, key = [s.sail, s.compare, start, end].join("|");
    if (drawn?.key !== key) {
      drawn = {key, g: geometry(s)};
      $("cursor").max = String(Math.ceil((end - start) / 1e6));
      $("legend").replaceChildren(...drawn.g.lines.map(l => el("span", {}, el("span", {style: "background:" + l.color}), l.track.sail + (l.track.fixes.length ? "" : " (no GPS track)"))));
      $("same-time").hidden = !s.compare;
      $("map").setAttribute("aria-label", "Track of " + drawn.g.lines.map(l => l.track.sail).join(" and ") + " for " + s.label);
      $("speed").setAttribute("aria-label", "Speed over ground of " + drawn.g.lines.map(l => l.track.sail).join(" and ") + " for " + s.label + ". Values at the chosen time are in the table below.");
    }
    $("cursor").value = String((s.cursor - start) / 1e6);
    $("cursor").setAttribute("aria-valuetext", utc(s.cursor));
    $("time").textContent = utc(s.cursor);
    drawMap(s, drawn.g); drawSpeed(s, drawn.g); readout(s, drawn.g);
  }

  function stop() { playing = false; cancelAnimationFrame(frame); $("play").textContent = "Play"; }
  function tick(now) {
    if (!playing) return;
    const s = store.state();
    store.setCursor(s.cursor + (now - last) * 1000 * Number($("rate").value)); last = now;
    if (store.state().cursor >= s.interval.end) stop(); else frame = requestAnimationFrame(tick);
  }
  $("play").onclick = () => {
    if (playing) { stop(); return; }
    const s = store.state();
    if (s.cursor >= s.interval.end) store.setCursor(s.interval.start);
    playing = true; last = performance.now(); $("play").textContent = "Pause"; frame = requestAnimationFrame(tick);
  };
  $("cursor").oninput = e => { stop(); store.setCursor(store.state().interval.start + Number(e.target.value) * 1e6); };
  const scrub = e => {
    const r = $("speed").getBoundingClientRect(), {start, end} = store.state().interval;
    stop(); store.setCursor(start + R.clamp((e.clientX - r.left - plot.left) / (plot.right - plot.left), 0, 1) * (end - start));
  };
  $("speed").onpointerdown = e => { $("speed").setPointerCapture(e.pointerId); scrub(e); };
  $("speed").onpointermove = e => { if (e.buttons) scrub(e); };
  const redraw = () => { drawn = null; drawTrack(store.state()); };
  new ResizeObserver(redraw).observe($("map"));
  matchMedia("(prefers-color-scheme: dark)").addEventListener("change", redraw);

  let before = null;
  store.subscribe(s => {
    if (!before || ["sail", "part", "compare"].some(k => before[k] !== s[k])) {
      stop();
      $("boat").value = s.sail; $("part").value = s.part;
      $("compare").replaceChildren(option("", "No other boat"), ...sorted.filter(b => b.sail !== s.sail).map(b => option(b.sail, boatText(b))));
      $("compare").value = s.compare || "";
      picked = null; summary(s); questions(); overview(s); legs(s); tacksView(s); turnsView(); startView();
    }
    before = s;
    drawTrack(s);
  });
  showView();
  globalThis.results = store;
})();
