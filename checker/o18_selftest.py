#!/usr/bin/env python3
"""Serial 58 (O18, OI-1065): PROSE-DEFERRED. A register row this session ADDED and has not CLOSED must sit in a
next-steps row or on a HANDOFF: line; named only in prose it escaped the stop checks (O18 reply of 2026-12-04 23:10
PST, Rob 23:12 PST 'WHY DID YOU STOP??? FILE THIS AS A BUG'). Exit 0 = all controls pass."""
import os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "hooks"))
sys.path.insert(0, HERE)
import gate, sixcol

H = "| ID | Issue/Action | Owner | Recommendation | Pros | Cons with Risks and Mitigations |\n|---|---|---|---|---|---|\n"
CON = "Con:&nbsp;x<br>• Risk: y<br>• Mitigation: z"
ROB = "| 1 | Rob decides the merge. BLOCKS: none | Rob | DECISION: Known: x (evidence.log L1). Unknown: y. Choices: a or b. Recommended: a (evidence.log L1). | p | %s |\n" % CON
PROSE = "OI-1062 (calls refused by a PreToolUse hook write no evidence.log line) is registered for its own session.\n\nOBJECTIVE 1 - Test [IN PROGRESS]\n\n" + H + ROB
INROW = "Work continues.\n\nOBJECTIVE 1 - Test [IN PROGRESS]\n\n" + H + ROB.replace("Rob decides the merge.", "OI-1062 (refused calls) waits on row 1's merge; Rob decides the merge.")
HANDOFF = "HANDOFF: OI-1062 (refused calls) to the O19 session.\n\nOBJECTIVE 1 - Test [IN PROGRESS]\n\n" + H + ROB
SILENT = "Work continues.\n\nOBJECTIVE 1 - Test [IN PROGRESS]\n\n" + H + ROB


def ledger(outs):
    fd, p = tempfile.mkstemp(suffix="-evidence.log")
    with os.fdopen(fd, "w") as f:
        for i, out in enumerate(outs, 1):
            f.write("%d\t2026-12-04 23:00:00 PST\tmcp__remote-devices__Desktop_Commander__start_process\tid=t\tin=a\tcmd=command=x\tout=%s\n" % (i, out))
    return p


ADD = "Process started\\nInitial output:\\nADDED OI-1062  (OPEN)  register sha c8fe44ba41193dcc"
CLOSE = "Process started\\nInitial output:\\nCLOSED OI-1062 as DONE  register sha 79d8edc39712177b"
cases = [
    ("named in prose only fails", PROSE, [ADD], True),
    ("not named at all fails", SILENT, [ADD], True),
    ("CONTROL carried in a table row passes", INROW, [ADD], False),
    ("CONTROL on a HANDOFF: line passes", HANDOFF, [ADD], False),
    ("CONTROL added then closed passes", PROSE, [ADD, CLOSE], False),
    ("CONTROL a register read OI-1062 DONE counts as closed", PROSE, [ADD, "Initial output:\\nOI-1062 DONE\\nOI-1061 OPEN"], False),
    ("CONTROL no ADDED line passes", PROSE, ["ok"], False),
    ("CONTROL no readable ledger is silent", PROSE, None, False),
]
ok = 0
for label, text, outs, want in cases:
    lp = ledger(outs) if outs is not None else os.path.join(tempfile.gettempdir(), "o18-no-such-ledger.log")
    os.environ["IMC_EVIDENCE_LOG"] = lp
    got = any(c == "PROSE-DEFERRED" for c, _ in gate.table_row_fails(sixcol.to_internal(text)))
    good = got == want
    ok += good
    print(("ok   " if good else "MISS ") + label + ("" if good else "  got %r" % got))
    if outs is not None:
        os.unlink(lp)
print("O18 SELFTEST %s (%d of %d)" % ("OK" if ok == len(cases) else "FAILED", ok, len(cases)))
sys.exit(0 if ok == len(cases) else 1)
