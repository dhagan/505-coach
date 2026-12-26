"""E17: how do we fix it? One fixed line, approved by the owner, for each mistake the other rules found."""
import json
from pathlib import Path

LINES = json.loads((Path(__file__).resolve().parents[2] / "config" / "debrief-advice.json").read_text(encoding="utf-8"))["advice"]
# The answer each mistake was found in, whose evidence is this line's evidence too.
FROM = dict(late="E1", slow_start="E1", rolled="E2", early_tack="E3", slow_tack="E15", slow_gybe="E15")


def answer(self):
    seen = set(self.mistakes)
    named = [k for k in LINES if k in seen]
    asked = [r for i, r in self.result.items() if i[0] == "E" and i not in ("E16", "E17")]
    if named:
        rows = [self.result[FROM.get(k, k.split()[0])] for k in named]
        text = "\n".join(LINES[k] + (f" Where: {'; '.join(dict.fromkeys(self.mistakes[k]))}." if self.mistakes[k] else "") for k in named)
        how = "One fixed line for each mistake found above, in race order. The order does not say which cost most; E16 does."
    elif any(r["evidence"] for r in asked):
        rows, text = asked, "Nothing to fix: none of the questions above found a clear mistake."
        how = "Only a clear yes above brings a line of advice."
    else:
        return self.missing("E17", "No mistake could be looked for, so there is no advice.")
    self.put("E17", text, how, [e for r in rows for e in r["evidence"]])
