#!/usr/bin/env python3
"""Serials 39-40 (O8 OI-0865): CLAUDE-ROW-RUNNABLE reads named-ID rows, any Owner naming Claude, and accepts a
Claude row's BLOCKED: reason only when it names a Rob-owned row of the same table or cites an evidence.log line that
shows a failed call. Controls: the 2026-12-02 10:28, 12:5x and 13:3x rows and the twelve bypasses an independent
reviewer found against serial 39. Runs the precheck path: sixcol.to_internal, then gate.table_row_fails. Exit 0 = all pass."""
import os, sys, tempfile
H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(H, "..", "hooks")); sys.path.insert(0, H)
fx = tempfile.NamedTemporaryFile("w", suffix=".log", delete=False)
fx.write("1\t2026-12-02 10:00:00 PST\tBash\tcmd=ls\tout=ok listing\n"
         "2\t2026-12-02 10:01:00 PST\tmcp__claude-code-remote__update_trigger\tcmd=prompt\tout=status: needs_device_approval; nothing changed\n"
         "3\t2026-12-02 10:02:00 PST\tBash\tcmd=python3 x.py\tout=Traceback (most recent call last) rc=1\n")
fx.close()
os.environ["IMC_EVIDENCE_LOG"] = fx.name
import gate, sixcol
HDR = "| ID | Issue/Action | Owner | Recommendation | Pros | Cons with Risks and Mitigations |\n|---|---|---|---|---|---|\n"
CON = "Con:&nbsp;a&nbsp;b&nbsp;c&nbsp;d&nbsp;e&nbsp;f g<br>• Risk: r<br>• Mitigation: m"
def line(rid, issue, owner, rec, pros="Pro"):
    return "| %s | %s | %s | %s | %s | %s |\n" % (rid, issue, owner, rec, pros, CON)
def one(rid, issue, owner, rec, pros="Pro"):
    return HDR + line(rid, issue, owner, rec, pros)
REC = "RECOMMEND: keep it (evidence.log L1). "
O8_1028 = one("1 (Reply-behaviour bugs)", "Close OI-0849 (missed requirements), OI-0850 (hollow BLOCKED stop) as the replies that follow meet their CLOSES_WHEN. BLOCKS: none.", "Claude", "Judge each row on the next replies (evidence.log L1).")
GAPS = [
    "BLOCKED: pending the next run.",
    "BLOCKED: awaiting tomorrow's report.",
    "BLOCKED: needs Rob to see it first.",
    "BLOCKED: tomorrow's report is missing.",
    "BLOCKED: the next scheduled run is not available yet.",
    "BLOCKED: the report file is missing until the 07:33 PST run writes it; the last read returned an empty file.",
    "BLOCKED: the report file is missing until the 07:33 PST run writes it, which Rob reads.",
    "BLOCKED: Rob will decide whether the 12-03 run counts.",
    "BLOCKED: failed to get tomorrow's report because it does not exist today.",
    "BLOCKED: the 2026-12-03 report file is missing until the 07:33 PST scheduled run writes it.",
    "BLOCKED: the listing returned ok (evidence.log L1).",
]
CASES = [("O8 10:28 PST row: named ID, word BLOCKED in a title, no reason", O8_1028, True),
         ("same row with a plain ID", O8_1028.replace("| 1 (Reply-behaviour bugs) |", "| 1 |"), True)]
CASES += [("reviewer gap: " + g[9:60], one("1", "Close OI-0864. BLOCKS: none", "Claude", REC + g), True) for g in GAPS]
CASES += [
    ("reviewer gap: Owner 'Claude (me)', no BLOCKED", one("1", "Close OI-0864. BLOCKS: none", "Claude (me)", REC), True),
    ("reviewer gap: Owner '**Claude**', no BLOCKED", one("1", "Close OI-0864. BLOCKS: none", "**Claude**", REC), True),
    ("reviewer gap: Owner 'Claude and Rob', no BLOCKED", one("1", "Close OI-0864. BLOCKS: none", "Claude and Rob", REC), True),
    ("reviewer gap: Recommendation 'None' with the work in Issue", one("1", "Close OI-0864 after the run. BLOCKS: none", "Claude", "None"), True),
    ("reviewer gap: 'waiting on row 2' where row 2 is Claude's", HDR + line("1", "A. BLOCKS: none", "Claude", REC + "BLOCKED: waiting on row 2.") + line("2", "B. BLOCKS: none", "Claude", REC + "BLOCKED: row 1 is Rob's decision."), True),
    ("reviewer gap 12: Rob in the Pros cell", one("1", "Close OI-0864. BLOCKS: none", "Claude", REC + "BLOCKED: the report file is missing until the run writes it.", pros="Removes the daily Rob row"), True),
    ("v40 review gap 3: waits on a Rob row that is not a DECISION", HDR + line("1", "A. BLOCKS: none", "Claude", REC + "BLOCKED: row 2 is Rob's decision.") + line("2", "Review the doc. BLOCKS: none", "Rob", "Read it (evidence.log L1)."), True),
    ("v40 review gap 4: BLOCKED: only in the Pros cell", one("1", "Close OI-0864. BLOCKS: none", "Claude", REC, pros="BLOCKED: update_trigger failed (evidence.log L2)."), True),
    ("v40 review gap 5: Owner 'Assistant'", one("1", "Close OI-0864. BLOCKS: none", "Assistant", REC), True),
    ("v40 review gap 5: Owner 'Cl aude'", one("1", "Close OI-0864. BLOCKS: none", "Cl aude", REC), True),
    ("v40 review gap 5: Owner with a zero-width space", one("1", "Close OI-0864. BLOCKS: none", "Cl\u200baude", REC), True),
    ("v40 review gap 7: non-numeric ID", one("A", "Close OI-0864. BLOCKS: none", "Claude", REC), True),
    ("real: cites a failed update_trigger line", one("1", "Update the prompt. BLOCKS: none", "Claude", REC + "BLOCKED: update_trigger returned needs_device_approval (evidence.log L2)."), False),
    ("real: cites a Traceback line", one("1", "Fix x.py. BLOCKS: none", "Claude", REC + "BLOCKED: x.py raised (evidence.log L3)."), False),
    ("real: named-ID Claude row behind a Rob-owned row", HDR + line("1 (Move)", "Move files. BLOCKS: row 2", "Rob", "DECISION: known 5 (evidence.log L1). Recommended: (a) (evidence.log L1).") + line("2 (Ceiling)", "Lower the ceiling. BLOCKS: none", "Claude", REC + "BLOCKED: row 1 is Rob's decision (yes or no to the move)."), False),
    ("Rob-only row is not read by this check", one("1 (Move)", "Move files. BLOCKS: none", "Rob", "DECISION: known 5 (evidence.log L1)."), False),
]
fails = 0
for name, text, want in CASES:
    got = any(f[0] in ("CLAUDE-ROW-RUNNABLE", "ROW-ID", "ROW-OWNER") for f in gate.table_row_fails(sixcol.to_internal(text)))
    ok = got == want; fails += not ok
    print(("PASS " if ok else "FAIL ") + name + (" -> refused" if got else " -> passes"))
os.unlink(fx.name)
print("stoprow_selftest: %d of %d pass" % (len(CASES) - fails, len(CASES)))
sys.exit(1 if fails else 0)
