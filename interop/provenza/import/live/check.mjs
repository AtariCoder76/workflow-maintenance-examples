#!/usr/bin/env node
// Laziz Kironov's live cases (provenza#249, agent 293) against expected-live.json, committed before the change.
// Build live.json with his gen_live.py (AMEP=<this checkout> python3 -I gen_live.py), then:
//   node check.mjs <path/to/live.json> <path/to/completeness-agent-293.json>
import { readFileSync } from "node:fs";
import { createHash } from "node:crypto";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { importReport } from "../import.mjs";
const HERE = dirname(fileURLToPath(import.meta.url));
const [livePath, reportPath] = process.argv.slice(2);
const expected = JSON.parse(readFileSync(join(HERE, "expected-live.json"), "utf8"));
const sha = createHash("sha256").update(readFileSync(reportPath)).digest("hex");
if (sha !== expected._source.report_sha256) { console.log(`report sha256 ${sha} is not the pinned one`); process.exit(2); }
const L = JSON.parse(readFileSync(livePath, "utf8"));
let bad = 0, n = 0;
for (const [name, c] of Object.entries(L.cases)) {
  const got = importReport(c.packet, L.keys, c.trust, reportPath);
  const shape = { import: got.import, final: Object.fromEntries(Object.entries(got.final).map(([k, r]) => [k, [r.outcome, r.invariant, r.blame]])) };
  const ok = JSON.stringify(shape) === JSON.stringify(expected[name]);
  n++; bad += !ok;
  console.log(`${ok ? "ok  " : "FAIL"} ${name.slice(0, 70)}`);
  if (!ok) console.log("     expected", JSON.stringify(expected[name]), "\n     got     ", JSON.stringify(shape));
}
console.log(`${n - bad}/${n} live cases as pre-committed`);
process.exit(bad ? 1 : 0);
