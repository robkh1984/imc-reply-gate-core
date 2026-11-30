#!/usr/bin/env python3
"""O7 OI-0838 (Rob 2026-11-29 09:0x PST, "WHY DID YOU STOP THIS REPLY (vs implementing your action item, then stopping
it)???"): the 2026-11-29 06:07 PST run of "Memory: daily live check, all projects (no project)" ended with row 8, owner
Claude, undone. A scheduled task report whose table has a Claude-owned row is refused (TASK-CLAUDE-ROW) at Stop;
a chat reply with a Claude row is not. Exit 0 = every case as expected; against serial 35 case A fails."""
import json, os, subprocess, sys, tempfile, uuid, importlib.util
HERE = os.path.dirname(os.path.abspath(__file__))
GATE = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "hooks", "gate.py")
HDR = "| ID | Issue/Action | Owner | Recommendation | Pros | Cons with Risks and Mitigations |\n|---|---|---|---|---|---|\n"
ROW8 = ("| 8 | Re-read the small files singly, grep counts on the Mac, fix the table form, rerun the review. | Claude | "
        "Do it next run. | p | Con:&nbsp;a&nbsp;b&nbsp;c&nbsp;d&nbsp;e&nbsp;f.<br>• Risk: r.<br>• Mitigation: m. |")
ROB1 = ("| 1 | Toggle the Apps Script API at script.google.com/home/usersettings so clasp push works. | Rob | DECISION: Known: k "
        "(evidence.log L1). Unknown: u. Choices: yes or no. Recommended: yes (evidence.log L1). | p | "
        "Con:&nbsp;a&nbsp;b&nbsp;c&nbsp;d&nbsp;e&nbsp;f.<br>• Risk: r.<br>• Mitigation: m. |")
def run(reply, scheduled):
    u = {"type": "user", "message": {"content": "IMC_GATE_ALL daily check"}}
    if scheduled:
        u["origin"] = {"kind": "task-notification", "subkind": "scheduled-trigger"}
    entries = [u, {"type": "assistant", "message": {"content": [{"type": "text", "text": reply}]}}]
    with tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False) as f:
        f.write("\n".join(json.dumps(e) for e in entries) + "\n"); tp = f.name
    p = subprocess.run([sys.executable, GATE, "stop"], input=json.dumps({"session_id": "tcr-" + uuid.uuid4().hex,
                       "transcript_path": tp, "last_assistant_message": reply}), capture_output=True, text=True,
                       env=dict(os.environ, IMC_GATE_ALL="1"), timeout=120)
    os.unlink(tp); return p.stderr + p.stdout
bad = 0
def chk(n, ok, d=""):
    global bad; bad += (not ok); print(("OK  " if ok else "BAD ") + n + ("" if ok else "  :: " + d[:300]))
body = "Report.\nNEEDS ROB: row 1\n\nOBJECTIVE 1 - Daily live memory check [IN PROGRESS]\n\n" + HDR
a = run(body + ROB1 + "\n" + ROW8, True)
chk("A OI-0838 live case: scheduled report with a Claude-owned row -> TASK-CLAUDE-ROW", "TASK-CLAUDE-ROW" in a, a)
b = run(body + ROB1, True)
chk("B control: scheduled report with only Rob rows -> no TASK-CLAUDE-ROW", "TASK-CLAUDE-ROW" not in b, b)
c = run(body + ROB1 + "\n" + ROW8, False)
chk("C control: chat reply with a Claude row -> no TASK-CLAUDE-ROW", "TASK-CLAUDE-ROW" not in c, c)
spec = importlib.util.spec_from_file_location("g", GATE); g = importlib.util.module_from_spec(spec); spec.loader.exec_module(g)
chk("D claude_rows finds row 8 only", getattr(g, "claude_rows", lambda t: None)(body + ROB1 + "\n" + ROW8) == ["8"])
print("TASKCLAUDEROW SELFTEST %s" % ("OK" if not bad else "FAILED (%d)" % bad))
sys.exit(1 if bad else 0)
