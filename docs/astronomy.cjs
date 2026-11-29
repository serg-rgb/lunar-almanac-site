// Regenerate from the Astronomy Engine browser bundle already used by Moonplan.
// node docs/astronomy.cjs /absolute/path/to/tools/today/load_astronomy.cjs
const fs = require('node:fs');
const path = require('node:path');
const A = require(path.resolve(process.argv[2]))();
let q = A.SearchMoonQuarter(new Date('2025-12-01T00:00:00Z'));
const events = [];
while (q.time.date < new Date('2028-02-01T00:00:00Z')) {
  events.push([q.time.date.toISOString(), q.quarter]);
  q = A.NextMoonQuarter(q);
}
fs.writeFileSync(path.join(__dirname, '../content/phases.json'), JSON.stringify(events));
