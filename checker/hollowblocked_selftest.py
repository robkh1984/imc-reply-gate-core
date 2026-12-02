#!/usr/bin/env python3
"""Serial 38 (O8 OI-0865): HOLLOW-BLOCKED refuses a BLOCKED: reason that only waits for time to pass.
Controls are the two lines Claude sent on 2026-12-02 plus real blockers that must still pass. Exit 0 = all pass."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "hooks"))
import gate
CASES = [
    ("O8 sent: missing until the scheduled run writes it", "BLOCKED: the 2026-12-03 report file is missing until the 07:33 PST scheduled run writes it; a one-shot check reads it at 07:50 PST (evidence.log L318).", True),
    ("O8 sent: missing until those days pass", "BLOCKED: gate log entries for 12-03 to 12-09 are missing until those days pass; the 12-09 check closes it (evidence.log L390).", True),
    ("O8 sent: missing until 12-03 to 12-05", "BLOCKED: the 3 scheduled report files are missing until 12-03 to 12-05; the 12-05 check closes the row (evidence.log L389).", True),
    ("waiting for the next scheduled run", "BLOCKED: waiting for the next scheduled run.", True),
    ("seven days must pass", "BLOCKED: seven days must pass before the window closes.", True),
    ("real: failed call", "BLOCKED: update_trigger returned needs_device_approval, so nothing changed.", False),
    ("real: Rob's decision", "BLOCKED: row 2 is Rob's decision (yes or no to the move).", False),
    ("real: refused until Rob approves", "BLOCKED: the push was refused until Rob approves the token scope.", False),
    ("real: missing credential", "BLOCKED: the API credential is missing from the endpoint file.", False),
]
fails = 0
for name, line, want_fail in CASES:
    got_fail = bool(gate.hollow_fails(line))
    ok = got_fail == want_fail
    fails += not ok
    print(("PASS " if ok else "FAIL ") + name + (" -> refused" if got_fail else " -> passes"))
print("hollowblocked_selftest: %d of %d pass" % (len(CASES) - fails, len(CASES)))
sys.exit(1 if fails else 0)
