// The same adding up as coach/questions.py `answer`. tests/test_questions.py holds the two together.
function answer(rows, sail, picked, split, choices) {
  const worth = picked.against || 'top', found = {};
  for (const r of rows) {
    if (r.sail !== sail || r[worth] == null || r[split] == null) continue;
    if (picked.races && !picked.races.includes(r.race)) continue;
    if (Object.keys(choices).some(k => picked[k] && r[k] !== picked[k])) continue;
    (found[r[split]] ||= []).push(r);
  }
  const order = choices[split] || Object.keys(found).sort((a, b) => a - b);
  return order.filter(v => found[v]).map(v => {
    const races = {};
    for (const r of found[v]) races[r.race] = (races[r.race] || 0) + r[worth];
    const each = Object.values(races);
    return [v, each.reduce((a, b) => a + b, 0), each.length, each.filter(x => x < 0).length, found[v].length, found[v].some(r => r.doubt)];
  });
}
if (typeof module !== 'undefined') module.exports = { answer };
