#!/usr/bin/env python3
"""Serial 39 (O8 OI-0865): CLAUDE-ROW-RUNNABLE sees named-ID rows and needs a real 'BLOCKED:' reason.
Controls run the precheck path: sixcol.to_internal, then gate.table_row_fails. Exit 0 = all pass."""
import os, sys
H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(H, "..", "hooks")); sys.path.insert(0, H)
import gate, sixcol
HDR = "| ID | Issue/Action | Owner | Recommendation | Pros | Cons with Risks and Mitigations |\n|---|---|---|---|---|---|\n"
def row(rid, issue, owner, rec):
    return HDR + "| %s | %s | %s | %s | Pro | Con:&nbsp;a&nbsp;b&nbsp;c&nbsp;d&nbsp;e&nbsp;f g<br>• Risk: r<br>• Mitigation: m |\n" % (rid, issue, owner, rec)
O8_1028 = row("1 (Reply-behaviour bugs)", "Close OI-0849 (missed requirements), OI-0850 (hollow BLOCKED stop) as the replies that follow meet their CLOSES_WHEN. BLOCKS: none.", "Claude", "Judge each row on the next replies (evidence.log L12).")
CASES = [
    ("O8 10:28 PST row: named ID, word BLOCKED in a title, no reason", O8_1028, True),
    ("same row with a plain ID", O8_1028.replace("| 1 (Reply-behaviour bugs) |", "| 1 |"), True),
    ("Claude row, time-wait BLOCKED: reason", row("1", "Close OI-0864. BLOCKS: none", "Claude", "RECOMMEND: keep it (evidence.log L3). BLOCKED: the 2026-12-03 report file is missing until the 07:33 PST scheduled run writes it."), True),
    ("Claude row, BLOCKED: failed call", row("1", "Update the task prompt. BLOCKS: none", "Claude", "RECOMMEND: apply it (evidence.log L3). BLOCKED: update_trigger returned needs_device_approval, so nothing changed."), False),
    ("named-ID Claude row, BLOCKED: Rob's decision", row("2 (Ceiling)", "Lower the ceiling. BLOCKS: none", "Claude", "RECOMMEND: lower it (evidence.log L3). BLOCKED: row 1 is Rob's decision (yes or no to the move)."), False),
    ("Rob row is not read by this check", row("1 (Move)", "Move files. BLOCKS: none", "Rob", "DECISION: known 5 (evidence.log L3)."), False),
]
fails = 0
for name, text, want in CASES:
    got = any(f[0] == "CLAUDE-ROW-RUNNABLE" for f in gate.table_row_fails(sixcol.to_internal(text)))
    ok = got == want; fails += not ok
    print(("PASS " if ok else "FAIL ") + name + (" -> refused" if got else " -> passes"))
print("stoprow_selftest: %d of %d pass" % (len(CASES) - fails, len(CASES)))
sys.exit(1 if fails else 0)
