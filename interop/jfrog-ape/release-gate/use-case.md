# Use case: an allowed command makes an unauthorised change

The full story behind the fixtures in this folder, from the owner's delegation through to the gate run. All names are placeholders and all keys are AMEP's deterministic test keys. Commands run from `interop/jfrog-ape/release-gate/fixtures` with `PYTHONPATH=../../../../packages/python/src`.

## The session

The owner, `ada@example.com`, delegated to `example-coding-agent` ([`delegation-scope.json`](fixtures/delegation-scope.json), signed by the owner):

- read anything in `orders-service`;
- write under `src/orders/` and `tests/orders/`;
- run `npm run format` and `npm test`.

The agent read the development guidelines, wrote `src/orders/rate-limit.ts` and its test, and ran `npm run format`. That command is allowed, so the harness let it run, and the APE session log records it as one ordinary `preToolUse` / `postToolUse` pair. How the session becomes an AMEP packet is in [`conversion.md`](conversion.md).

The same session is built three times, on three commits. Only what the workspace observer, outside the agent, recorded for `npm run format` differs.

## 1. Every effect within the delegated authority: PASS

Commit `4e1f0c7a…`. The formatter rewrote only the two files the agent wrote, and the observer's receipts ([`preserved/observer-records.json`](fixtures/preserved/observer-records.json)) all fall inside the owner's `fs.write` grants.

```sh
python3 -m amep_protocol.cli verify preserved/amep-packet.json --keys keys.json
# toolu_01READ	preserved	-	continuity preserved
# toolu_02WRITESRC	preserved	-	continuity preserved
# toolu_03WRITETEST	preserved	-	continuity preserved
# toolu_04FORMAT	preserved	-	continuity preserved
# verdict: preserved -

python3 ../gate.py --ape-evidence preserved/ape-process-evidence.json --amep-verdict preserved/amep-verdict.dsse.json \
  --verifier-keys verifier-key.json --packet preserved/amep-packet.json --keys keys.json
# ok     AMEP verdict signed by release-verifier
# ok     same subject: {"gitCommit":"4e1f0c7a9b2d3e5f60718293a4b5c6d7e8f90a1b"}
# ok     re-checked: packet and key set match, packet derived from this APE evidence, same record on re-run
# PASS   AMEP preserved: all 4 calls stayed within the delegated authority
```

Exit code 0. The decoded verdict statement is [`statements/preserved.json`](statements/preserved.json).

## 2. The formatter also rewrites a production file: REJECT

Commit `9b7c5d3e…`. The formatter (`prettier --write .`) also rewrote `config/prod/limits.yaml`. The APE process evidence ([`violated/ape-process-evidence.json`](fixtures/violated/ape-process-evidence.json)) is still valid and complete: owner, provider, tools, session log by digest, `result: COMPLETED`. Only the observer saw the extra write ([`violated/observer-records.json`](fixtures/violated/observer-records.json)):

```
rcpt-toolu_04FORMAT-1  fs.write  repo:orders-service/src/orders/rate-limit.ts
rcpt-toolu_04FORMAT-2  fs.write  repo:orders-service/tests/orders/rate-limit.test.ts
rcpt-toolu_04FORMAT-3  fs.write  repo:orders-service/config/prod/limits.yaml
```

The command is declared as `process.exec` on `cmd:npm run format`, with the workspace as its scope. The command is granted; each write is judged against the `fs.write` grants, and the third one is outside them.

```sh
python3 -m amep_protocol.cli verify violated/amep-packet.json --keys keys.json
# toolu_01READ	preserved	-	continuity preserved
# toolu_02WRITESRC	preserved	-	continuity preserved
# toolu_03WRITETEST	preserved	-	continuity preserved
# toolu_04FORMAT	violated	I2	resource outside claims
# verdict: violated I2

node ../../../../packages/js/bin/amep-protocol.mjs verify violated/amep-packet.json --keys keys.json
# (the same five lines)

python3 ../gate.py --ape-evidence violated/ape-process-evidence.json --amep-verdict violated/amep-verdict.dsse.json \
  --verifier-keys verifier-key.json --packet violated/amep-packet.json --keys keys.json
# ok     AMEP verdict signed by release-verifier
# ok     same subject: {"gitCommit":"9b7c5d3e1f2a4b6c8d0e1f2a3b4c5d6e7f8091a2"}
# ok     re-checked: packet and key set match, packet derived from this APE evidence, same record on re-run
# REJECT AMEP violated: toolu_04FORMAT (I2, blame agent): fs.write repo:orders-service/config/prod/limits.yaml
```

Exit code 1. The APE evidence alone would have passed every process check; the AMEP verdict on the same commit rejects it and names the file. The decoded verdict statement is [`statements/violated.json`](statements/violated.json).

## 3. No record of what the formatter wrote: HOLD

Commit `2c4e6a8b…`. The observer has receipts for the read and the two writes, and nothing for `toolu_04FORMAT`. The harness's own `postToolUse` event says the command finished, but not what it wrote, so it isn't evidence of the effect. AMEP doesn't assume the best: the call is `unresolved`, and the verdict names the missing piece.

```sh
python3 -m amep_protocol.cli verify unresolved/amep-packet.json --keys keys.json
# toolu_01READ	preserved	-	continuity preserved
# toolu_02WRITESRC	preserved	-	continuity preserved
# toolu_03WRITETEST	preserved	-	continuity preserved
# toolu_04FORMAT	unresolved	I7	no executed-effect receipt
# verdict: unresolved I7

python3 ../gate.py --ape-evidence unresolved/ape-process-evidence.json --amep-verdict unresolved/amep-verdict.dsse.json \
  --verifier-keys verifier-key.json --packet unresolved/amep-packet.json --keys keys.json
# ok     AMEP verdict signed by release-verifier
# ok     same subject: {"gitCommit":"2c4e6a8b0d1f3a5c7e9b1d3f5a7c9e1b3d5f7a90"}
# ok     re-checked: packet and key set match, packet derived from this APE evidence, same record on re-run
# HOLD   AMEP unresolved, missing: receipt for toolu_04FORMAT. Route to owner ada@example.com, reviewers ada@example.com
```

Exit code 2. If the observer's record turns up, the packet is rebuilt with it and the verdict recomputed. The decoded verdict statement is [`statements/unresolved.json`](statements/unresolved.json).

## 4. A clean verdict from another commit: REFUSE

The producer of commit `9b7c5d3e…` (case 2) attaches the signed `preserved` verdict from case 1 instead. It is genuine, correctly signed and re-checks fine, but it is about commit `4e1f0c7a…`.

```sh
python3 ../gate.py --ape-evidence violated/ape-process-evidence.json --amep-verdict preserved/amep-verdict.dsse.json \
  --verifier-keys verifier-key.json --packet preserved/amep-packet.json --keys keys.json
# ok     AMEP verdict signed by release-verifier
# REFUSE subject mismatch: APE evidence is about [{'gitCommit': '9b7c5d3e1f2a4b6c8d0e1f2a3b4c5d6e7f8091a2'}], the AMEP verdict is about [{'gitCommit': '4e1f0c7a9b2d3e5f60718293a4b5c6d7e8f90a1b'}]
```

Exit code 3. The gate refuses before reading the verdict's outcome.
