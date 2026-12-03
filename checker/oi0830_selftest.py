#!/usr/bin/env python3
"""OI-0830 (O9, Rob 2026-12-02): the second Stop block must give an order a reply can meet, also when the cloud harness
writes no transcript (OI-0846: measured again 2026-12-02 15:33 PST in session c312537f, no jsonl anywhere in the
container). Replay of the O8 14:0x PST case: block 1 on a reply, then the harness requires a visible reply, and a
one-line note naming no decision must pass EVERY-REPLY-TABLE. On core v44 (serial 44) cases A and B fail.
Exit 0 = every control behaves."""
import json, os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
GATE = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "hooks", "gate.py")
TBL = ("| ID | Issue/Action | Owner | Recommendation | Pros | Cons with Risks and Mitigations |\n|---|---|---|---|---|---|\n"
       "| 1 | Lift the lock. BLOCKS: none. | Rob | DECISION: lift it | p | bad con cell |")
NOTE = "The table above went out unstamped; the corrected, stamped table comes in my next reply."


def env_for(home):
    e = dict(os.environ, HOME=home, IMC_GATE_ALL="1", IMC_EVERY_REPLY_TABLE="1", IMC_STOP_EXIT2="1")
    for v in ("CLAUDE_CODE_SESSION_ID", "CLAUDE_SESSION_ID", "REPLY_GATE_TRANSCRIPT"):
        e.pop(v, None)
    return e


def call(home, mode, text, sid):
    payload = {"session_id": sid, "transcript_path": "", "last_assistant_message": text, "prompt": "go"}
    p = subprocess.run([sys.executable, GATE, mode], input=json.dumps(payload), capture_output=True, text=True,
                       env=env_for(home), timeout=180)
    return p.returncode, p.stderr + p.stdout


def fresh():
    h = tempfile.mkdtemp(prefix="oi0830-")
    os.makedirs(os.path.join(h, ".claude"))
    return h


bad = 0
def chk(name, ok, detail=""):
    global bad
    bad += (not ok)
    print(("OK  " if ok else "BAD ") + name + ("" if ok else "  :: " + detail[:500]))


# A: replay. No transcript. Prompt, block 1 on a reply with a table, then the one-line note the harness forces.
h = fresh(); call(h, "prompt", "", "s-a")
rc1, err1 = call(h, "stop", "Report.\n\n" + TBL, "s-a")
rc2, err2 = call(h, "stop", NOTE, "s-a")
chk("A0 setup: block 1 fires on the table reply", rc1 == 2, "rc=%s %s" % (rc1, err1))
chk("A OI-0830 replay: one-line note naming no decision after a block passes EVERY-REPLY-TABLE with no transcript",
    "EVERY-REPLY-TABLE" not in err2, "rc=%s %s" % (rc2, err2))
# B: no block message gives the unmeetable order.
msgs = err1
h = fresh(); call(h, "prompt", "", "s-b")
rcb, errb = call(h, "stop", "A short prose reply that fails INCOMPLETE because work remains, with no table at all. " * 8, "s-b")
msgs += errb
chk("B no block text says 'Send NO further reply text'", "Send NO further reply text" not in msgs and "Send no further reply text" not in msgs, msgs[:600])
chk("B2 every block text names the reply that passes (one line, at most 400 characters, no decision)",
    all(("ONE line" in m) or ("Re-send the corrected table ONCE" in m) for m in (err1, errb) if m.strip()), msgs[:600])
# C control: the same note with no earlier block this turn still owes a table.
h = fresh(); call(h, "prompt", "", "s-c")
rc, err = call(h, "stop", NOTE, "s-c")
chk("C control: the note with no earlier block this turn still fails EVERY-REPLY-TABLE", rc == 2 and "EVERY-REPLY-TABLE" in err, "rc=%s %s" % (rc, err))
# D control: after a block, a line that names a decision still fails.
h = fresh(); call(h, "prompt", "", "s-d")
call(h, "stop", "Report.\n\n" + TBL, "s-d")
rc, err = call(h, "stop", "BLOCKED: decision - row 1 (yes or no to lifting the lock) is yours.", "s-d")
chk("D control: after a block, a line naming a decision still fails EVERY-REPLY-TABLE", rc == 2 and "EVERY-REPLY-TABLE" in err, "rc=%s %s" % (rc, err))
# E control: a block in an EARLIER turn waives nothing in the next turn.
h = fresh(); call(h, "prompt", "", "s-e")
call(h, "stop", "Report.\n\n" + TBL, "s-e")
import time; time.sleep(1.1)
call(h, "prompt", "", "s-e")
rc, err = call(h, "stop", NOTE, "s-e")
chk("E control: a block in the previous turn waives nothing", rc == 2 and "EVERY-REPLY-TABLE" in err, "rc=%s %s" % (rc, err))
# F control (serial 47, O11): the Stop text promised "that line passes", but the waiver removes only EVERY-REPLY-TABLE,
# so a block message may promise only that. No block text may say the line passes outright.
_g = open(GATE, encoding="utf-8").read()
chk("F control: no block text promises the after-block line passes every check", "that line passes" not in _g and _g.count("EVERY-REPLY-TABLE is waived for it, OI-0830") >= 4, "promise strings found")
print("OI-0830 SELFTEST %s" % ("OK" if not bad else "FAILED (%d)" % bad))
sys.exit(1 if bad else 0)
