"""End-to-end control for the task-report table waiver: pipes a transcript into `gate.py stop`.
O7 (Rob 2026-11-29, OI-0834): the 0.3.65 waiver (any prompt with "REPLY FORM" and "no table") is removed. The table is
waived only for a scheduled-trigger turn whose report carries "NEEDS ROB: none". Exit 0 = every case as expected."""
import json, os, subprocess, sys, tempfile, uuid
HERE = os.path.dirname(os.path.abspath(__file__))
GATE = os.path.join(HERE, "..", "hooks", "gate.py")
REPLY = ("CHECKED: python3 ~/Claude/Improving-my-Claude/bin/artifactcount.py, 07:34 PST. All three counts are ok. Exit code 0.\n"
         "Action: none; every count is below its ceiling.")
def run(first, reply=REPLY, scheduled=False):
    u = {"type": "user", "message": {"content": first}}
    if scheduled:
        u["origin"] = {"kind": "task-notification", "subkind": "scheduled-trigger"}
    entries = [u, {"type": "assistant", "message": {"content": [{"type": "text", "text": reply}]}}]
    with tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False) as f:
        f.write("\n".join(json.dumps(e) for e in entries) + "\n"); tp = f.name
    env = dict(os.environ, IMC_GATE_ALL="1")
    p = subprocess.run([sys.executable, GATE, "stop"], input=json.dumps({"session_id": "tf-selftest-" + uuid.uuid4().hex,
                       "transcript_path": tp, "last_assistant_message": reply}), capture_output=True, text=True, env=env, timeout=80)
    os.unlink(tp); return p.stderr + p.stdout
bad = 0
def chk(n, ok):
    global bad; bad += (not ok); print(("OK  " if ok else "BAD ") + n)
NONE = REPLY + "\nNEEDS ROB: none"
ITEM = REPLY + "\nNEEDS ROB: the Apps Script toggle at script.google.com/home/usersettings."
old_form = run("IMC_GATE_ALL Read-only check. REPLY FORM: no table, no question mark.")
plain = run("IMC_GATE_ALL Read-only check. Report the counts.")
sched_none = run("IMC_GATE_ALL Read-only check. REPLY FORM: shared form.", NONE, scheduled=True)
old_form_sched = run("IMC_GATE_ALL Read-only check. REPLY FORM: no table, no question mark.", scheduled=True)
sched_item = run("IMC_GATE_ALL Read-only check. REPLY FORM: shared form.", ITEM, scheduled=True)
WEEK0 = REPLY + "\nNEEDS ROB, WEEK OF 2026-11-29: 0 items"
WEEKN = REPLY + "\nNEEDS ROB, WEEK OF 2026-11-29: 2 items"
sched_week0 = run("IMC_GATE_ALL Read-only check. REPLY FORM: shared form.", WEEK0, scheduled=True)
sched_weekn = run("IMC_GATE_ALL Read-only check. REPLY FORM: shared form.", WEEKN, scheduled=True)
chat_none = run("IMC_GATE_ALL Read-only check. Report the counts.", NONE)
chk("O7 OI-0834 old 'REPLY FORM: no table' prompt no longer waives -> EVERY-REPLY-TABLE present", "EVERY-REPLY-TABLE" in old_form)
chk("O7 OI-0834 old 'REPLY FORM: no table' prompt in a scheduled-trigger turn -> EVERY-REPLY-TABLE present", "EVERY-REPLY-TABLE" in old_form_sched)
chk("CONTROL prompt without the form -> EVERY-REPLY-TABLE present", "EVERY-REPLY-TABLE" in plain)
chk("O7 scheduled task report with NEEDS ROB: none -> EVERY-REPLY-TABLE absent", "EVERY-REPLY-TABLE" not in sched_none)
chk("O7 scheduled task report naming an item for Rob, no table -> EVERY-REPLY-TABLE present", "EVERY-REPLY-TABLE" in sched_item)
chk("O7 non-scheduled reply with NEEDS ROB: none -> EVERY-REPLY-TABLE present", "EVERY-REPLY-TABLE" in chat_none)
chk("O7 2 TRIAGE digest form 'NEEDS ROB, WEEK OF <date>: 0 items' -> EVERY-REPLY-TABLE absent", "EVERY-REPLY-TABLE" not in sched_week0)
chk("O7 2 TRIAGE digest form with 2 items and no table -> EVERY-REPLY-TABLE present", "EVERY-REPLY-TABLE" in sched_weekn)
chk("MEASURED-LABEL absent for an unquoted python3 command with a path", "MEASURED-LABEL" not in sched_none)
print("TASKFORM SELFTEST OK" if not bad else "TASKFORM SELFTEST BAD %d" % bad); sys.exit(1 if bad else 0)
