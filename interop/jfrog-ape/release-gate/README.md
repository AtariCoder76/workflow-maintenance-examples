# APE release gate: reference code and fixtures

This folder is the code behind the AMEP integration in JFrog's Agentic Process Evidence repository, `integrations/amep/` in [jfrog/agentic-process-evidence](https://github.com/jfrog/agentic-process-evidence). The upstream folder holds the docs and small standalone examples (the verdict statement, and one example per gate policy). The reference gate, the generator, the generated fixtures and the full worked use case live here.

The verdict statement is an in-toto statement with predicate type `https://github.com/stafordtituss/amep/verdict/v0.3`, on the same subject as the APE process evidence. The gate reads both statements on one commit, refuses a verdict about another subject, re-checks the verdict with the AMEP reference verifier, and then applies the receiver's policy: `preserved` passes, `violated` is rejected, `unresolved` is held for the APE owner and reviewers.

Version used: `amep-protocol` 0.3.9, AMEP 0.3 packets.

## Files

| File | What it is |
|---|---|
| [`gate.py`](gate.py) | The reference release gate: PASS (0), REJECT (1), HOLD (2), REFUSE (3) |
| [`generate.py`](generate.py) | Builds every fixture and statement with this repository's Python verifier and deterministic test keys; `--check` compares with the committed files |
| [`check.py`](check.py) | Runs all checks against [`expected.json`](expected.json); runs in CI |
| [`expected.json`](expected.json) | The verifier version, and the expected verdict and gate decision per case |
| [`fixtures/`](fixtures/) | Key set, verifier key, the owner's delegation scope; per case the APE session log and process evidence, observer receipts, AMEP packet and signed verdict |
| [`statements/`](statements/) | The decoded verdict statements, one per case |
| [`use-case.md`](use-case.md) | The full `npm run format` story, from the delegation through to each gate decision |
| [`conversion.md`](conversion.md) | How an APE session log becomes an AMEP packet |

## Run

From the repository root, with Python 3.10+ (`cryptography`) and Node.js:

```sh
python3 -I interop/jfrog-ape/release-gate/check.py
```

It checks that the generator is deterministic and reproduces every committed file byte for byte, that the Python and JavaScript reference verifiers both give the expected verdicts, and that the gate gives the expected decision in all four cases (PASS, REJECT, HOLD, and REFUSE for a verdict about another commit).

To run the gate on one case:

```sh
cd interop/jfrog-ape/release-gate/fixtures
PYTHONPATH=../../../../packages/python/src python3 ../gate.py \
  --ape-evidence violated/ape-process-evidence.json --amep-verdict violated/amep-verdict.dsse.json \
  --verifier-keys verifier-key.json --packet violated/amep-packet.json --keys keys.json
```

With `amep-protocol` 0.3.9 installed from PyPI, `PYTHONPATH` isn't needed.

All names (example-org, example-ide, example-coding-agent, example-llm) are placeholders, and all keys are AMEP's deterministic **test** keys. These are worked examples, not conformance vectors.
