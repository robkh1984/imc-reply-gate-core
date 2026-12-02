#!/usr/bin/env python3
"""OI-0846 (Rob 2026-11-29 21:41 PST, "WHY DID YOU STOP??? File this as a bug."): in cloud session f03b8897 the Stop
payload carried transcript_path "" and no transcript existed, so the gate could not see the stamped SendUserMessage
table delivered that turn and blocked the closing line twice for EVERY-REPLY-TABLE. Runs gate.py prompt, pretool and
stop end to end with an empty transcript_path in a throwaway HOME. Exit 0 = every control behaves; against serial 34
case A fails (and case D: every turn shares the key transcript-unreadable)."""
import json, os, subprocess, sys, tempfile, importlib.util
HERE = os.path.dirname(os.path.abspath(__file__))
GATE = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "hooks", "gate.py")
TBL = ("Status: the shared form is live in all 13 prompts.\n\nOBJECTIVE 1 - Test objective [IN PROGRESS]\n\n"
       "| ID | Issue/Action | Owner | Recommendation | Pros | Cons with Risks and Mitigations |\n|---|---|---|---|---|---|\n"
       "| 1 | Push the core release. | Claude | RECOMMEND: push it once access is granted (evidence.log L13). BLOCKED: the push was denied with error 403 (evidence.log L13). | The push is the release. | Con:&nbsp;one&nbsp;run&nbsp;may&nbsp;not&nbsp;produce&nbsp;a&nbsp;table.<br>- Risk: none.<br>- Mitigation: rerun. |")
CLOSE = "Sent the table above; nothing else is waiting on you."
bad = 0
def chk(name, ok, detail=""):
    global bad; bad += (not ok); print(("OK  " if ok else "BAD ") + name + ("" if ok else "  :: " + detail[:500]))
def home():
    h = tempfile.mkdtemp(prefix="stopsend-"); os.makedirs(os.path.join(h, ".claude")); return h
def env(h):
    e = dict(os.environ, HOME=h, IMC_GATE_ALL="1", IMC_EVERY_REPLY_TABLE="1", IMC_STOP_EXIT2="1")
    for v in ("CLAUDE_CODE_SESSION_ID", "CLAUDE_SESSION_ID", "REPLY_GATE_TRANSCRIPT"): e.pop(v, None)
    e["IMC_EVIDENCE_LOG"] = os.path.join(HERE, "fixtures_o2", "ledgerroot", "fx-o2", "evidence.log")  # serial 40: the Claude row cites a failed call
    e["CLAUDE_CODE_SESSION_ID"] = "stopsend"  # own id with no jsonl: find_transcript() returns None, as in f03b8897
    return e
def run(h, mode, payload):
    p = subprocess.run([sys.executable, GATE, mode], input=json.dumps(dict({"session_id": "stopsend", "transcript_path": ""}, **payload)),
                       capture_output=True, text=True, env=env(h), timeout=180)
    return p.returncode, p.stdout + p.stderr
def stamp(h, text):
    old = os.environ.get("HOME"); os.environ["HOME"] = h
    try:
        spec = importlib.util.spec_from_file_location("gate_ss", GATE); g = importlib.util.module_from_spec(spec); spec.loader.exec_module(g)
        with open(g.PRECHECKED, "a") as f: f.write(g.norm_sha(text) + "\tselftest\t/nonexistent\n")
    finally:
        os.environ["HOME"] = old
# A: prompt -> stamped SendUserMessage table allowed -> short closing line passes
h = home(); stamp(h, TBL)
run(h, "prompt", {"prompt": "go"})
rc, out = run(h, "pretool", {"tool_name": "SendUserMessage", "tool_input": {"message": TBL}})
chk("A0 pretool allows the stamped table", rc == 0, "rc=%s %s" % (rc, out))
rc, out = run(h, "stop", {"last_assistant_message": CLOSE})
chk("A OI-0846 live case: closing line after a delivered stamped table passes with no transcript", "EVERY-REPLY-TABLE" not in out, "rc=%s %s" % (rc, out))
# B: a new prompt starts a new turn; the old table no longer waives
run(h, "prompt", {"prompt": "next"})
rc, out = run(h, "stop", {"last_assistant_message": CLOSE + " Then I kept working on several further items and wrote them up here at some length so it is not a short line."})
chk("B control: a new turn with no table sent still FAILS EVERY-REPLY-TABLE", rc == 2 and "EVERY-REPLY-TABLE" in out, "rc=%s %s" % (rc, out))
# C: no prompt record, no table sent: still blocks
h2 = home()
rc, out = run(h2, "stop", {"last_assistant_message": CLOSE + " Then I kept working on several further items and wrote them up here at some length so it is not a short line."})
chk("C control: no transcript and no sent table FAILS EVERY-REPLY-TABLE", rc == 2 and "EVERY-REPLY-TABLE" in out, "rc=%s %s" % (rc, out))
# D: the turn key comes from the prompt time, so the block cap resets per turn
st = json.load(open(os.path.join(h, ".claude", "imc-reply-gate.state.json")))["sessions"].get("stopsend", {})
chk("D turn key is per prompt, not the shared 'transcript-unreadable'", str(st.get("turn", "")).startswith("prompt-"), json.dumps(st)[:300])
print("STOPSEND SELFTEST %s" % ("OK" if not bad else "FAILED (%d)" % bad))
sys.exit(1 if bad else 0)
