"""Release gate over two attestations for one artifact: APE process evidence and a signed AMEP verdict.

  python3 gate.py --ape-evidence APE.json --amep-verdict VERDICT.dsse.json --verifier-keys VERIFIER-KEY.json \
                  --packet PACKET.json --keys KEYS.json

Checks, in order. The first that fails ends with REFUSE (exit 3), before any policy decision:
  1. The AMEP verdict envelope verifies under a trusted verifier key (DSSE, Ed25519), and carries an AMEP verdict.
  2. The APE statement carries agentic process evidence.
  3. Same subject: the verdict's subjects are exactly the APE evidence's subjects (same digests). A verdict about any
     other artifact is refused, however valid it is.
  4. The verdict is re-checked, not trusted: the packet and key set hash to the digests the verdict names, the packet
     was derived from this APE evidence and one of its session logs, and re-running the AMEP reference verifier on the
     packet gives the same record.
Then the receiver's policy:
  preserved  -> PASS   (exit 0)
  violated   -> REJECT (exit 1), naming the call, the rule and the receipt(s) outside the delegated authority
  unresolved -> HOLD   (exit 2), naming the missing evidence and the APE owner and reviewers to route it to
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys

from amep_protocol.core import canon, evaluate, evaluate_text
from amep_protocol.verdicts import PREDICATE_TYPE, statement, verify_envelope

APE_PREDICATE = "https://jfrog.com/evidence/agentic-process/v0.1"
POLICY = {"preserved": ("PASS", 0), "violated": ("REJECT", 1), "unresolved": ("HOLD", 2)}


def refuse(msg: str) -> int:
    print(f"REFUSE {msg}")
    return 3


def digests(subjects) -> list:
    return sorted(canon(s.get("digest", {})).decode() for s in subjects)


def departing_receipts(packet: dict, keys: dict, inv_id: str) -> list:
    """Which of a violated call's receipts departs: re-evaluate the call with each receipt on its own."""
    mine = [e for e in packet.get("effects", []) if e.get("invocation") == inv_id]
    others = [e for e in packet.get("effects", []) if e.get("invocation") != inv_id]
    out = []
    for e in mine:
        res = {r.invocation: r for r in evaluate({**packet, "effects": others + [e]}, keys)}
        if res[inv_id].outcome == "violated":
            x = e["executed"]
            out.append(f"{x['action']} {x['resource']}")
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--ape-evidence", required=True)
    ap.add_argument("--amep-verdict", required=True, help="DSSE envelope around the AMEP verdict statement")
    ap.add_argument("--verifier-keys", required=True, help="trusted verdict signers: JSON {keyid: Ed25519 public key hex}")
    ap.add_argument("--packet", required=True, help="the AMEP packet the verdict names")
    ap.add_argument("--keys", required=True, help="the AMEP key set the verdict names")
    a = ap.parse_args(argv)

    ape_bytes = open(a.ape_evidence, "rb").read()
    ape = json.loads(ape_bytes)
    env = json.load(open(a.amep_verdict))
    try:
        st = verify_envelope(env, json.load(open(a.verifier_keys)))
    except ValueError as e:
        return refuse(f"AMEP verdict: {e}")
    print("ok     AMEP verdict signed by", ", ".join(s["keyid"] for s in env["signatures"]))
    if st.get("predicateType") != PREDICATE_TYPE:
        return refuse(f"not an AMEP verdict: {st.get('predicateType')}")
    if ape.get("predicateType") != APE_PREDICATE or not ape.get("subject"):
        return refuse("not APE agentic process evidence")

    if digests(ape["subject"]) != digests(st["subject"]):
        return refuse(f"subject mismatch: APE evidence is about {[s['digest'] for s in ape['subject']]}, "
                      f"the AMEP verdict is about {[s['digest'] for s in st['subject']]}")
    print("ok     same subject:", ", ".join(canon(s["digest"]).decode() for s in ape["subject"]))

    rec = st["predicate"]
    data, keys = open(a.packet, "rb").read(), json.load(open(a.keys))
    if hashlib.sha256(data).hexdigest() != rec["packet"]["sha256"]:
        return refuse("the packet is not the one the verdict names")
    if hashlib.sha256(canon(keys)).hexdigest() != rec["keyset"]["sha256"]:
        return refuse("the key set is not the one the verdict names")
    packet = json.loads(data)
    link = packet.get("x-ape", {})
    if link.get("processEvidence", {}).get("sha256") != hashlib.sha256(ape_bytes).hexdigest():
        return refuse("the packet was not derived from this APE evidence")
    logs = {e.get("digest", {}).get("sha256") for e in ape["predicate"].get("sessionsLogs", [])}
    if link.get("sessionLog", {}).get("sha256") not in logs:
        return refuse("the packet's session log is not one of this APE evidence's sessionsLogs[]")
    again = statement(data, keys, evaluate_text(data.decode(), keys), rec.get("verifier"), subjects=st["subject"])
    if again["predicate"] != rec:
        return refuse("re-running the AMEP verifier on the packet gives a different record")
    print("ok     re-checked: packet and key set match, packet derived from this APE evidence, same record on re-run")

    p = ape["predicate"]
    outcome = rec["verdict"]["outcome"]
    decision, code = POLICY[outcome]
    if outcome == "preserved":
        print(f"{decision}   AMEP preserved: all {len(rec['results'])} calls stayed within the delegated authority")
    elif outcome == "violated":
        bad = [r for r in rec["results"] if r["outcome"] == "violated"]
        print(f"{decision} AMEP violated: " + "; ".join(
            f"{r['id']} ({r['invariant']}, blame {r['blame']}): {', '.join(departing_receipts(packet, keys, r['id'])) or 'see the packet'}"
            for r in bad))
    else:
        gaps = [f"{g['need']} for {g['ref']}" for r in rec["results"] for g in r["gaps"]]
        print(f"{decision}   AMEP unresolved, missing: {'; '.join(gaps)}. Route to owner {p.get('owner')}"
              + (f", reviewers {', '.join(p['reviewers'])}" if p.get("reviewers") else ""))
    return code


if __name__ == "__main__":
    sys.exit(main())
