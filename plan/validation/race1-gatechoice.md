# Race 1, which gate mark, and was it the better one

Private engineering evidence for question 21. Status: **implemented, not yet in the pipeline or on the page; owner review pending**. Nobody has checked these by hand.

| Mark in the course file | Looking downwind, arriving | Looking upwind, leaving |
|---|---|---|
| Gate 3P | left | right |
| Gate 3S | right | left |

Everything below says left and right **looking downwind**.

## Method

`coach/gatechoice.py`, thresholds in `config/gatechoice-defaults.json`.

1. **Which mark.** A boat rounded the mark it came back upwind outside of, allowing 5 m for GPS error. The way it turned must agree: left round the left mark, right round the right. Three boats never quite reached the gate line in the data; they count for the mark they passed close to. Anything else is unknown.
2. **Which was further upwind.** The line between the marks against each wind estimate: the run's courses, the next beat's, and the next beat's while boats were at the gate. One is called likely further upwind only if all agree by more than 3 degrees.
3. **How each choice did.** Boats are paired with one that took the other mark after coming within 100 m of the gate on the same gybe, within 30 s and 60 m sideways. Each boat is used once. The time from there to 100 m upwind of the gate is compared, after allowing for regatta standing. Swapping the pairs at random gives the chance of a difference that large.
4. That time is measured straight up the estimated wind, and the marks send boats to opposite sides. An error in the wind favours one mark, so a result is clear only if every wind estimate agrees.

## Race 1

- **Leg 3 ends at a real two-mark gate**, about 62 m wide, with both marks tracked. **Leg 5 ends at a single mark**, so there was no choice there.
- 54 boats rounded the left mark and 27 the right. One is unknown: GBR 8793 crossed the gate and did not come back.
- **The left mark was probably about 5 to 6 m further upwind**, worth roughly 4 s over the run and beat together. The marks would be level if the wind were 4 to 6 degrees further left than estimated. The runs and beats disagree by that much elsewhere in the race, so this is likely, not certain.
- **Neither mark clearly did better.** 21 matched pairs:

| Wind estimate | Right mark slower to 100 m upwind | Chance |
|---|---:|---:|
| From the run | 5.5 s | 1% |
| From the next beat, at gate time | 3.0 s | 15% |
| From the whole next beat | 0.5 s | 82% |

- By the next mark the right-hand boats were 14 s behind, with a 43% chance of that being luck.
- After rounding, most boats carried on out on the tack they came round on. Five tacked in the rounding, and another 13 within a minute.

### USA 9252

- **Rounded the right mark (Gate 3S), then tacked at once onto port.** That took it back towards the side the left mark leads to.
- It arrived 108 m to the right of the middle of the gate, so the right mark was the nearer one. No boat that took the left mark arrived close enough to be a fair match under the normal limits.
- The four nearest were 66 to 94 m further left and within 19 s. All took the left mark, and got to 100 m upwind 4 to 21 s quicker (71, 73, 83 and 88 s against 92 s).
- **The mark alone does not explain that.** Three boats arrived within 20 m of the same place, within 40 s, and also took the right mark: AUS 9278 took 80 s, GER 9251 76 s and GER 9198 81 s. AUS 9278 also tacked in the rounding.
- All four reached the gate line in much the same time. USA 9252's extra time came between there and 50 m up the beat: 9 to 14 s more than those three, in the rounding and tack. GPS does not show why.
- This fits the places lost early on leg 4 in [race1-shifts.md](race1-shifts.md), but does not prove the cause.

## Checks

- **Second method for USA 9252:** a separate script on the raw KML text and course file. It passed 4.9 m from Gate 3S and 41 m from Gate 3P, and swung 211 degrees round 3S against 11 round 3P in the 20 s after the line.
- **Second method for the fleet:** the direction of turn stored by T10b agrees with the mark for 79 of 79 boats that have a rounding record. AUS 9263 and BEL 9163 have none.
- The event graph's nearest mark at the line also agrees for all 81.
- With the marks swapped at random inside each pair, the final verdict was a false "clear" 2 times in 100.
- Sensitivity: arrival distance 70 or 150 m, time 20 or 45 s, sideways 40 or 100 m, and rounding window 60 s all left "neither clearly better". No setting changed USA 9252's mark or tack.
- **The upwind-mark answer does depend on its threshold:** still likely at 4 degrees, not clear at 5.
- A 1 m GPS allowance loses one boat. Asking for a 90 degree turn loses 11.
- Two runs were byte-identical (`8c4df18e778f...`).

## Limits

- One gate in one race. A small gain at one mark could be missed.
- The 100 m level was chosen after a first look at this race's data, so it needs testing on other races.
- The tracker on a mark can sit a few metres from it. 3 m would change the upwind-mark angle by about 3 degrees.
- Tide, traffic, room at the mark and clear air are not known.

## Owner must review

1. Why the right mark, and was the tack straight after it planned?
2. What happened between the gate and the first 50 m of the beat, at about 12:41:15 to 12:41:55 UTC?
