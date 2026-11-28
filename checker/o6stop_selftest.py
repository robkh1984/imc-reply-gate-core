#!/usr/bin/env python3
"""O6 (Rob 2026-11-28; OI-0825, OI-0830): the Stop path and EVERY-REPLY-TABLE agree. Runs gate.py stop end to end on
fake transcripts in a throwaway HOME (pattern of corrwaiver_selftest.py). Measured live case: session fcf2c582,
2026-11-28 ~12:10 PST - block 1 said "Do NOT resend the table ... Send NO CORRECTION line", block 2 then failed the
one short line for EVERY-REPLY-TABLE. Exit 0 = every control behaves; against the pre-O6 gate.py cases A, F fail."""
import os as _o; _o.environ["IMC_STOP_EXIT2"] = "1"
import json, os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
GATE = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "hooks", "gate.py")
MARK = 'This session is attached to the Project **"Improving my Claude (Overall)"**'
TBL = ("| ID | Issue/Action | Owner | Recommendation | Pros | Cons with Risks and Mitigations |\n|---|---|---|---|---|---|\n"
       "| 1 | Lift the lock. BLOCKS: none. | Rob | DECISION: lift it | p | bad con cell |")
def U(u, c, **k): return dict({"type": "user", "uuid": u, "message": {"role": "user", "content": c}}, **k)
def A(u, t): return {"type": "assistant", "uuid": u, "message": {"role": "assistant", "content": [{"type": "text", "text": t}]}}
FB = U("fb1", "Stop hook feedback:\nimc-reply-gate blocked this reply (1 of 2 this turn).", isMeta=True)
def run(entries, text):
    home = tempfile.mkdtemp(prefix="o6stop-"); os.makedirs(os.path.join(home, ".claude"))
    tp = os.path.join(home, "t.jsonl")
    with open(tp, "w") as f:
        for e in entries: f.write(json.dumps(e) + "\n")
    env = dict(os.environ, HOME=home, IMC_GATE_ALL="1", IMC_EVERY_REPLY_TABLE="1")
    for v in ("CLAUDE_CODE_SESSION_ID", "CLAUDE_SESSION_ID"): env.pop(v, None)
    payload = json.dumps({"session_id": "o6selftest", "transcript_path": tp, "last_assistant_message": text})
    p = subprocess.run([sys.executable, GATE, "stop"], input=payload, capture_output=True, text=True, env=env, timeout=180)
    return p.returncode, p.stderr
bad = 0
def chk(name, ok, detail=""):
    global bad; bad += (not ok); print(("OK  " if ok else "BAD ") + name + ("" if ok else "  :: " + detail[:400]))
base = [U("u1", MARK + "\nplease fix"), A("a1", "Report.\n\n" + TBL)]
rc, err = run(base + [FB], "The table above is still the current state; its cell fixes and the stamp come with my next reply.")
chk("A OI-0830 live case: short line naming no decision after a block passes EVERY-REPLY-TABLE", "EVERY-REPLY-TABLE" not in err, "rc=%s %s" % (rc, err))
rc, err = run(base + [FB], "BLOCKED: decision - row 1 (yes or no to lifting the lock) is yours.")
chk("B a one-line BLOCKED: that names a decision after a block FAILS EVERY-REPLY-TABLE", rc == 2 and "EVERY-REPLY-TABLE" in err, "rc=%s %s" % (rc, err))
rc, err = run(base + [FB], "CORRECTION: row 1 needs your approval before I go on.")
chk("C a CORRECTION line that asks Rob to decide gets no waiver", rc == 2 and "EVERY-REPLY-TABLE" in err, "rc=%s %s" % (rc, err))
rc, err = run([U("u1", MARK + "\nplease fix")], "Waiting on your call for the classifier prompt (or an unstamped is fine).")
chk("D OI-0825: a table-less reply asking Rob to decide in prose FAILS at Stop", rc == 2 and ("PROSE-DECISION" in err or "EVERY-REPLY-TABLE" in err), "rc=%s %s" % (rc, err))
rc, err = run(base + [FB], "CORRECTION: row 1's owner is Claude, not Rob.")
chk("E control: a CORRECTION-only line naming no decision still passes", "EVERY-REPLY-TABLE" not in err, "rc=%s %s" % (rc, err))
rc, err = run([U("u1", MARK + "\nplease fix")], "Report.\n\n" + TBL)
chk("F a block on a reply with a table asks for ONE corrected re-send, not 'Do NOT resend'", rc == 2 and "Re-send the corrected table ONCE" in err and "Do NOT resend the table: one set" not in err, "rc=%s %s" % (rc, err))
print("O6 STOP SELFTEST %s" % ("OK" if not bad else "FAILED (%d)" % bad))
sys.exit(1 if bad else 0)
