#!/usr/bin/env python3
"""OI-1091: 'ALL OBJECTIVES DONE:' must not waive the next-steps table while a register row this session read or wrote is
still OPEN, and a 'HANDOFF:' line does not close that row (chat 339b7bc6, 2026-12-05: OI-1044 and OI-1045 OPEN, header-only
table, PRECHECK PASS). Exit 0 = all controls pass."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "hooks")); sys.path.insert(0, HERE)
import gate, sixcol
H = "| ID | Issue/Action | Owner | Recommendation | Pros | Cons with Risks and Mitigations |\n|---|---|---|---|---|---|\n"
DONE = "ALL OBJECTIVES DONE: openitems.py close returned CLOSED OI-1043 as DONE at 1:40 PM PST and all selftests exit 0.\n"
HAND = "HANDOFF: OI-1044 and OI-1045 to the O19 session.\n\n"
REPLY = HAND + DONE + "\n" + H
INPROG = "OBJECTIVE 1 - x [IN PROGRESS]\n\n" + H
ADD = "Process started\\nInitial output:\\nADDED OI-1044  (OPEN)  register sha c8fe44ba41193dcc"
READ = "Initial output:\\nOI-1045 OPEN\\nOI-1043 DONE"
CLOSE = "Initial output:\\nCLOSED OI-1044 as DONE  register sha 79d8edc39712177b"
CLOSE45 = "Initial output:\\nCLOSED OI-1045 as DONE  register sha 79d8edc39712177b"
def ledger(outs):
    fd, p = tempfile.mkstemp(suffix="-evidence.log")
    with os.fdopen(fd, "w") as f:
        for i, out in enumerate(outs, 1):
            f.write("%d\t2026-12-05 13:40:00 PST\tBash\tid=t\tin=a\tcmd=command=x\tout=%s\n" % (i, out))
    return p
cases = [
    ("DONE line + HANDOFF for a row ADDED and still open fails", REPLY, [ADD], True),
    ("DONE line + HANDOFF for a row a register read lists OPEN fails", REPLY, [READ], True),
    ("CONTROL both rows closed passes", REPLY, [ADD, READ, CLOSE, CLOSE45], False),
    ("CONTROL DONE line, register lists only rows the reply does not name, passes", DONE + "\n" + H, [READ], False),
    ("CONTROL no DONE line, HANDOFF for an ADDED row still passes (OI-1065 behaviour kept)", HAND + "OBJECTIVE 1 - x [IN PROGRESS]\n\n" + H + "| 1 (a) | OI-1044 and OI-1045 wait. | Claude | none | p | c |\n", [ADD], False),
    ("CONTROL no readable ledger is silent", REPLY, None, False),
    # review finding 14: the latest status in ledger order decides, and every terminal status is closed
    ("a row CLOSED and then listed OPEN again counts as open (latest status wins)", "HANDOFF: OI-1044 to the O19 session.\n\n" + DONE + "\n" + H, [ADD, CLOSE, "Initial output:\\nOI-1044 OPEN"], True),
    ("a row listed OPEN and then CLOSED counts as closed", REPLY, [READ, "OI-1044 OPEN", CLOSE, CLOSE45], False),
    ("CONTROL rows read as WONT-DO and CANCELLED are closed: an honest DONE reply passes", REPLY, [ADD, READ, "Initial output:\\nOI-1044 WONT-DO\\nOI-1045 CANCELLED"], False),
    ("a terminal status for only one of the two named rows leaves the other open", REPLY, [ADD, READ, "Initial output:\\nOI-1044 WONT-DO"], True),
    # round 2 N2: terminal words are case-sensitive and count only in the register's own output shapes
    ("N2 'notes.md:3: do not mark OI-1044 done yet' does not close an ADDED row (IN PROGRESS reply)", INPROG, [ADD, "Initial output:\\nnotes.md:3: do not mark OI-1044 done yet"], True),
    ("N2 'Q: was OI-1044 closed? no' does not close an ADDED row", INPROG, [ADD, "Initial output:\\nwas OI-1044 closed? no"], True),
    ("N2 'we never closed OI-1044 yet' does not close an ADDED row", INPROG, [ADD, "Initial output:\\nwe never closed OI-1044 yet"], True),
    ("N2 'OI-1044 out-of-scope check pending' does not close an ADDED row", INPROG, [ADD, "Initial output:\\nOI-1044 out-of-scope check pending"], True),
    ("N2 DONE reply: 'do not mark OI-1044 done yet' leaves a listed-OPEN row open", REPLY, [ADD, READ, "Initial output:\\nnotes.md:3: do not mark OI-1044 done yet"], True),
    ("N2 DONE reply: 'OI-1044 out-of-scope check pending' leaves the row open", REPLY, [ADD, READ, "Initial output:\\nOI-1044 out-of-scope check pending"], True),
    ("N2 a status word in the middle of a sentence ('mark OI-1044 DONE soon') is not the register's shape", INPROG, [ADD, "Initial output:\\nplease mark OI-1044 DONE soon"], True),
    ("N2 CONTROL the openitems.py line 'OI-1044 DONE' still closes", INPROG, [ADD, "Initial output:\\nOI-1044 DONE"], False),
    # round 2 N3: space, literal \\t or pipe between the id and the status
    ("N3 a TSV read 'OI-1045<backslash-t>OPEN<backslash-t>parser fix' counts as listed OPEN", REPLY, [ADD, CLOSE, "Initial output:\\nOI-1045\\tOPEN\\tparser fix"], True),
    ("N3 a table row '| OI-1045 | OPEN | parser |' counts as listed OPEN", REPLY, [ADD, CLOSE, "Initial output:\\n| OI-1045 | OPEN | parser |"], True),
    ("N3 a real tab between id and status counts as listed OPEN", REPLY, [ADD, CLOSE, "Initial output:\\nOI-1045\tOPEN\tparser fix"], True),
    ("N3 a grep-prefixed TSV row 'register.tsv:40:OI-1045<backslash-t>OPEN' counts as listed OPEN", REPLY, [ADD, CLOSE, "Initial output:\\nregister.tsv:40:OI-1045\\tOPEN\\tx"], True),
    ("N3 CONTROL TSV 'OI-1045<backslash-t>DONE' closes", REPLY, [ADD, CLOSE, "Initial output:\\nOI-1045\\tOPEN\\tx\\nOI-1045\\tDONE\\tx"], False),
    ("N3 CONTROL table row '| OI-1044 | WONT-DO |' closes", REPLY, [ADD, CLOSE45, "Initial output:\\n| OI-1044 | WONT-DO | x |"], False),
]
ok = 0
for label, text, outs, want in cases:
    lp = ledger(outs) if outs is not None else os.path.join(tempfile.gettempdir(), "oi1091-no-such-ledger.log")
    os.environ["IMC_EVIDENCE_LOG"] = lp
    got = any(c == "PROSE-DEFERRED" for c, _ in gate.table_row_fails(sixcol.to_internal(text)))
    good = got == want; ok += good
    print(("ok   " if good else "MISS ") + label + ("" if good else "  got %r" % got))
    if outs is not None: os.unlink(lp)
print("OI1091 SELFTEST %s (%d of %d)" % ("OK" if ok == len(cases) else "FAILED", ok, len(cases))); sys.exit(0 if ok == len(cases) else 1)
