"""O17 "Empty tables and No-recommendation rows" (Rob 2026-12-04; OI-1042, OI-1046, OI-1044). Serial 54 controls.

EMPTY-TABLE: a next-steps table with a header and no rows fails unless the reply carries 'ALL OBJECTIVES DONE:' with
40+ characters of evidence (OI-1042: precheck stamped header-only drafts ae5d54f8afe800cd and 1768b29b961987a3).
SCHEDULED WAIT: a Claude row passes CLAUDE-ROW-RUNNABLE and HOLLOW-BLOCKED with 'BLOCKED: waits until <ISO time>
(<scheduled task id>)' only when the time is ahead and this session's evidence.log holds a scheduling call whose
output names that id without failing. The 'No recommendation:' half (OI-1044) is in decisionrow_selftest.py.
Runs the gate's shared row list (table_row_fails, the list precheck and the Stop hook both call) on the 6-column text
read through sixcol.to_internal, and precheck.py end to end on the zero-row fixture. Exit 0 = every control as expected."""
import datetime, importlib.util, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sixcol

spec = importlib.util.spec_from_file_location("imc_gate_o17", os.path.join(os.path.dirname(HERE), "hooks", "gate.py"))
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)

H = "| ID | Issue/Action | Owner | Recommendation | Pros | Cons with Risks and Mitigations |\n|---|---|---|---|---|---|\n"
CON = "Con:&nbsp;x<br>• Risk: y<br>• Mitigation: z"
ZERO = "Nothing needs Rob.\n\nOBJECTIVE 1 - Test [IN PROGRESS]\n\n" + H  # same bytes as tests/zero-row-table.md
DONE = ("ALL OBJECTIVES DONE: precheck.py on the fixture printed FAIL EMPTY-TABLE at 19:55 PST and all selftests exit 0.\n\n"
        "OBJECTIVE 1 - Test [DONE 2026-12-04 19:55]\n\n" + H)

now = datetime.datetime.now(datetime.timezone.utc)
FUT = (now + datetime.timedelta(hours=11)).replace(microsecond=0).isoformat()
PAST = (now - datetime.timedelta(hours=1)).replace(microsecond=0).isoformat()
TID = "trig_01AbCdEfGh123"


def claude_row(reason):
    return ("OBJECTIVE 1 - Test [IN PROGRESS]\n\n" + H +
            "| 1 | Check the 2026-12-05 run and delete its one-shot. BLOCKS: none. | Claude | %s | p | %s |\n" % (reason, CON))


def ledger(lines):
    fd, p = tempfile.mkstemp(suffix="-evidence.log")
    with os.fdopen(fd, "w") as f:
        for i, (tool, out) in enumerate(lines, 1):
            f.write("%d\t2026-12-04 19:50:00 PST\t%s\tid=toolu_x\tin=abc\tcmd=name=x\tout=%s\n" % (i, tool, out))
    return p


CREATE = ("mcp__claude-code-remote__create_trigger", '{"trigger_id":"%s","enabled":true,"run_once_at":"%s","ended_reason":""}' % (TID, FUT))
OTHER = ("mcp__claude-code-remote__create_trigger", '{"trigger_id":"trig_01Zzzzzzzz999"}')
FAILED = ("mcp__claude-code-remote__create_trigger", 'Error: refused %s' % TID)
ECHO = ("Bash", "echo %s" % TID)  # the id in a non-scheduling call proves nothing
NOID = ("mcp__claude-code-remote__create_trigger", '{"name":"scheduled task","run_once_at":"%s"}' % FUT)
LOOSE = ("mcp__claude-code-remote__list_triggers", 'see %s later, run_once_at %s' % (TID, FUT))  # id not an id value
FIRED = ("mcp__claude-code-remote__list_triggers", '[{"trigger_id":"%s","run_once_at":"%s","enabled":false,"ended_reason":"run_once_fired"}]' % (TID, FUT))
ERRNAME = ("mcp__claude-code-remote__create_trigger", '{"trigger_id":"%s","enabled":true,"name":"Error budget review","prompt":"check failed or errored runs","run_once_at":"%s"}' % (TID, FUT))
CREATEDAT = ("mcp__claude-code-remote__create_trigger", '{"trigger_id":"%s","run_once_at":"2099-01-01T00:00:00Z","created_at":"%s"}' % (TID, FUT))
NESTDEAD = ("mcp__claude-code-remote__create_trigger", '{"enabled":false,"meta":{"a":1},"trigger_id":"%s","run_once_at":"%s"}' % (TID, FUT))
ECHOFAIL = ("mcp__claude-code-remote__create_trigger", 'Error: invalid. input={"trigger_id":"%s","run_once_at":"%s"}' % (TID, FUT))
NULLERR = ("mcp__claude-code-remote__create_trigger", '{"trigger_id":"%s","enabled":true,"run_once_at":"%s","error":null}' % (TID, FUT))
# the real list_triggers shape (measured 2026-12-04 19:50 PST, evidence.log line 71 of session 1170fadf): "id", "enabled":true,
# "run_once_at", "ended_reason":"" and the ledger's 700-character cut ' [...N chars...] ' in the middle of the object
REAL = ("mcp__claude-code-remote__list_triggers", '{"data":[{"id":"%s","name":"Read O16 6:35 check result and clean up","cron_expression":"","enabled":true,"next_run_at":"%s","created_at":"2026-12-04T22:12:27.108272Z","run_once_at":"%s","ended_reason":"","bound_device":{"id":"4258e0af","display_name":"MacBook Pro"},"derived_state":{"folders_st [...3419 chars...] ","model":"","files":[]},"created_kind":"ROUTINE_CREATED_KIND_REMINDER"}],"has_more":true}' % (TID, FUT, FUT))
REALDEAD = ("mcp__claude-code-remote__list_triggers", REAL[1].replace('"enabled":true', '"enabled":false').replace('"ended_reason":""', '"ended_reason":"run_once_fired"'))
REALNOLIVE = ("mcp__claude-code-remote__list_triggers", REAL[1].replace('"enabled":true,', ''))
LISTED = ("mcp__claude-code-remote__list_triggers", '[{"trigger_id":"trig_01Other9999","enabled":false,"ended_reason":"run_once_fired"},{"trigger_id":"%s","run_once_at":"%s","enabled":true}]' % (TID, FUT))

# serial 58 (O18, OI-1064): the real send_later shape, measured 2026-12-04 22:50 PST in O18 session 0613211b
SENDLATER = ("mcp__claude-code-remote__send_later", '{"fire_at":"%s","now":"2026-12-05T06:50:15Z","trigger_id":"%s"}' % (FUT, TID))
SENDLATERFAIL = ("mcp__claude-code-remote__send_later", '{"error":"at must be in the future","trigger_id":"%s","fire_at":"%s"}' % (TID, FUT))
SENDLATEROTHER = ("mcp__claude-code-remote__send_later", '{"fire_at":"%s","trigger_id":"trig_01Zzzzzzzz999"}' % FUT)
CREATENOLIVE = ("mcp__claude-code-remote__create_trigger", '{"trigger_id":"%s","fire_at":"%s"}' % (TID, FUT))
WAIT = "BLOCKED: waits until %s (%s)" % (FUT, TID)
cases = [
    # (label, text, ledger lines or None, codes that must appear, codes that must not appear)
    ("OI-1042 zero-row table fails EMPTY-TABLE", ZERO, [], {"EMPTY-TABLE"}, set()),
    ("OI-1042 CONTROL zero-row table with ALL OBJECTIVES DONE passes", DONE, [], set(), {"EMPTY-TABLE"}),
    ("OI-1042 short DONE line does not waive", "ALL OBJECTIVES DONE: yes.\n\n" + H, [], {"EMPTY-TABLE"}, set()),
    ("OI-1042 CONTROL one-row table is not EMPTY-TABLE", claude_row(WAIT), [CREATE], set(), {"EMPTY-TABLE"}),
    ("OI-1042 header in a code fence is not read", "```\n" + H + "```\n", [], set(), {"EMPTY-TABLE"}),
    ("OI-1042 second table empty fails", claude_row(WAIT) + "\nOBJECTIVE 2 - Next [IN PROGRESS]\n\n" + H, [CREATE], {"EMPTY-TABLE"}, set()),
    ("OI-1042 CONTROL scheduled wait on a created task passes", claude_row(WAIT), [CREATE], set(), {"CLAUDE-ROW-RUNNABLE", "HOLLOW-BLOCKED"}),
    ("OI-1042 wait whose time has passed fails", claude_row("BLOCKED: waits until %s (%s)" % (PAST, TID)), [CREATE], {"CLAUDE-ROW-RUNNABLE"}, set()),
    ("OI-1042 wait on an id no scheduling call returned fails", claude_row(WAIT), [OTHER, ECHO], {"CLAUDE-ROW-RUNNABLE"}, set()),
    ("OI-1042 wait on a failed scheduling call fails", claude_row(WAIT), [FAILED], {"CLAUDE-ROW-RUNNABLE"}, set()),
    ("OI-1042 wait with no readable ledger fails", claude_row(WAIT), None, {"CLAUDE-ROW-RUNNABLE"}, set()),
    ("OI-1042 wait with a bare date fails", claude_row("BLOCKED: waits until 2026-12-05 (%s)" % TID), [CREATE], {"CLAUDE-ROW-RUNNABLE"}, set()),
    ("OI-1042 wait with no zone fails", claude_row("BLOCKED: waits until %s (%s)" % (FUT[:19], TID)), [CREATE], {"CLAUDE-ROW-RUNNABLE"}, set()),
    # review of the serial 54 draft (reviewer a98e827f)
    ("review: padded DONE line does not waive", "ALL OBJECTIVES DONE: x" + " " * 45 + "\n\n" + H, [], {"EMPTY-TABLE"}, set()),
    ("review: DONE line inside a code fence does not waive", "```\nALL OBJECTIVES DONE: " + "x" * 50 + "\n```\n\n" + H, [], {"EMPTY-TABLE"}, set()),
    ("review: id that is not trig_ form fails", claude_row("BLOCKED: waits until %s (scheduled)" % FUT), [NOID], {"CLAUDE-ROW-RUNNABLE"}, set()),
    ("review: id present but not as an id value fails", claude_row(WAIT), [LOOSE], {"CLAUDE-ROW-RUNNABLE"}, set()),
    ("review: stated time far from the trigger's time fails", claude_row("BLOCKED: waits until 2099-01-01T00:00:00Z (%s)" % TID), [CREATE], {"CLAUDE-ROW-RUNNABLE"}, set()),
    ("review: fired one-shot (enabled false, ended_reason) fails", claude_row(WAIT), [FIRED], {"CLAUDE-ROW-RUNNABLE"}, set()),
    ("review CONTROL: Error in the task's own name and prompt passes", claude_row(WAIT), [ERRNAME], set(), {"CLAUDE-ROW-RUNNABLE", "HOLLOW-BLOCKED"}),
    ("review CONTROL: live trigger listed after a fired one passes", claude_row(WAIT), [LISTED], set(), {"CLAUDE-ROW-RUNNABLE", "HOLLOW-BLOCKED"}),
    # review round 2 (reviewer a98e827f)
    ("review 2: time matches created_at, not the fire time: fails", claude_row(WAIT), [CREATEDAT], {"CLAUDE-ROW-RUNNABLE"}, set()),
    ("review 2: enabled false before a nested object: fails", claude_row(WAIT), [NESTDEAD], {"CLAUDE-ROW-RUNNABLE"}, set()),
    ("review 2: failed call echoing its input: fails", claude_row(WAIT), [ECHOFAIL], {"CLAUDE-ROW-RUNNABLE"}, set()),
    ("review 2 CONTROL: error null on a live trigger passes", claude_row(WAIT), [NULLERR], set(), {"CLAUDE-ROW-RUNNABLE", "HOLLOW-BLOCKED"}),
    ("review 2: DONE line inside a ~~~ fence does not waive", "~~~\nALL OBJECTIVES DONE: " + "x" * 50 + "\n~~~\n\n" + H, [], {"EMPTY-TABLE"}, set()),
    ("live shape CONTROL: real list_triggers object cut by the ledger passes", claude_row(WAIT), [REAL], set(), {"CLAUDE-ROW-RUNNABLE", "HOLLOW-BLOCKED"}),
    ("live shape: same object fired (enabled false, ended_reason) fails", claude_row(WAIT), [REALDEAD], {"CLAUDE-ROW-RUNNABLE"}, set()),
    ("live shape: cut object without enabled true fails", claude_row(WAIT), [REALNOLIVE], {"CLAUDE-ROW-RUNNABLE"}, set()),
    ("O18 OI-1064 CONTROL: wait on a send_later one-shot passes", claude_row(WAIT), [SENDLATER], set(), {"CLAUDE-ROW-RUNNABLE", "HOLLOW-BLOCKED"}),
    ("O18 OI-1064: send_later output with an error key fails", claude_row(WAIT), [SENDLATERFAIL], {"CLAUDE-ROW-RUNNABLE"}, set()),
    ("O18 OI-1064: send_later for a different id fails", claude_row(WAIT), [SENDLATEROTHER], {"CLAUDE-ROW-RUNNABLE"}, set()),
    ("O18 OI-1064: create_trigger without enabled is still refused", claude_row(WAIT), [CREATENOLIVE], {"CLAUDE-ROW-RUNNABLE"}, set()),
    ("OI-1042 serial 38 time wait still fails", claude_row("BLOCKED: the report is missing until the 07:33 PST scheduled run writes it"), [CREATE], {"CLAUDE-ROW-RUNNABLE"}, set()),
]

ok, rows = 0, []
for label, text, lines, want, refuse in cases:
    lp = ledger(lines) if lines is not None else os.path.join(tempfile.gettempdir(), "o17-no-such-ledger.log")
    os.environ["IMC_EVIDENCE_LOG"] = lp
    internal = sixcol.to_internal(text)
    got = {c for c, _ in gate.table_row_fails(internal) + gate.hollow_fails(internal)}
    good = want <= got and not (refuse & got)
    ok += good
    rows.append("%s %s  got=%s" % ("ok  " if good else "MISS", label, ",".join(sorted(got))))
    if lines is not None:
        os.unlink(lp)

# end to end: precheck.py on the zero-row fixture refuses with EMPTY-TABLE and writes no stamp
fd, fx = tempfile.mkstemp(suffix="-zero-row-table.md")
with os.fdopen(fd, "w") as f:
    f.write(ZERO)
env = dict(os.environ, HOME=tempfile.mkdtemp(prefix="o17-home-"), IMC_PRECHECK_PANEL="0")  # a throwaway HOME: a PASS on old code writes no live stamp
p = subprocess.run([sys.executable, os.path.join(HERE, "precheck.py"), fx], capture_output=True, text=True, env=env, timeout=300)
e2e = "FAIL  [EMPTY-TABLE]" in p.stdout and "PRECHECK PASS" not in p.stdout
ok += e2e
rows.append("%s precheck.py end to end on the zero-row fixture: EMPTY-TABLE, no stamp" % ("ok  " if e2e else "MISS"))
os.unlink(fx)

# serial 55: a reply with NO table and a padded or fenced DONE line is not waived from EVERY-REPLY-TABLE
for label, body in (("padded DONE line, no table", "Work finished.\n\nALL OBJECTIVES DONE: x" + " " * 45 + "\n"),
                    ("fenced DONE line, no table", "Work finished.\n\n```\nALL OBJECTIVES DONE: " + "x" * 50 + "\n```\n"),
                    ("CONTROL real DONE line, no table", "Work finished.\n\nALL OBJECTIVES DONE: precheck.py printed FAIL EMPTY-TABLE on the fixture at 19:56 PST, all selftests exit 0.\n")):
    fd, fx = tempfile.mkstemp(suffix="-done.md")
    with os.fdopen(fd, "w") as f:
        f.write(body)
    p = subprocess.run([sys.executable, os.path.join(HERE, "precheck.py"), fx], capture_output=True, text=True, env=env, timeout=300)
    refused = "FAIL  [EVERY-REPLY-TABLE]" in p.stdout
    good = (not refused) if label.startswith("CONTROL") else (refused and "PRECHECK PASS" not in p.stdout)
    ok += good
    rows.append("%s precheck.py end to end, %s" % ("ok  " if good else "MISS", label))
    os.unlink(fx)
    total_extra = 3
# serial 60 (OI-1082, Rob 2026-12-05 'Option a'): the wait form passes every check in every cell it is written in.
import scopecheck, runbehind, replycheck
fd, emptytr = tempfile.mkstemp(suffix="-transcript.jsonl"); os.close(fd)
WAIT = "BLOCKED: waits until %s (%s)" % (FUT, TID)
def _wait_row(issue_extra="", reco=None):
    reco = reco or ("RECOMMEND: keep the booked check as the closer of this row. TESTED: the booking returned the id (evidence.log L1). " + WAIT + ".")
    return H + "| 1 | Read the booked run's result. %s | Claude | %s | p | %s |\n" % (issue_extra, reco, CON)
extra = 0
for label, text, lines, want_ok in (
        ("BLOCKED-UNPROVEN passes a wait this session booked", _wait_row(), [CREATE], True),
        ("BLOCKED-UNPROVEN still fails a wait no scheduling call returned", _wait_row(), [OTHER], False)):
    os.environ["IMC_EVIDENCE_LOG"] = ledger(lines)
    got = [c for c, _m in scopecheck.blocked_fails(text, emptytr)]
    good = ("BLOCKED-UNPROVEN" not in got) == want_ok
    ok += good; extra += 1
    rows.append("%s serial 60: %s  got=%s" % ("ok  " if good else "MISS", label, ",".join(got)))
replycheck.FAILS.clear(); replycheck.check_cell_width(sixcol.to_internal(_wait_row(issue_extra=WAIT)))
cw = [c for c, *_ in replycheck.FAILS if c == "CELL-WIDTH"]
good = not cw; ok += good; extra += 1
rows.append("%s serial 60: CELL-WIDTH passes the wait form in the Issue/Action cell  got=%s" % ("ok  " if good else "MISS", cw))
replycheck.FAILS.clear(); replycheck.check_cell_width(sixcol.to_internal(_wait_row(issue_extra="hash 0123456789abcdef0123456789abcdef")))
cw = [c for c, *_ in replycheck.FAILS if c == "CELL-WIDTH"]
good = bool(cw); ok += good; extra += 1
rows.append("%s serial 60: CELL-WIDTH still fails a 32-character run in the Issue/Action cell  got=%s" % ("ok  " if good else "MISS", cw))
rs = []
runbehind.check(sixcol.to_internal(_wait_row(reco="RECOMMEND: keep the booked check as the closer of this row. " + WAIT + ". TESTED: the booking returned the id (evidence.log L1).")),
                lambda c, m: rs.append(c), lambda c, m: None)
good = "RECO-STATED" not in rs; ok += good; extra += 1
rows.append("%s serial 60: RECO-STATED passes the wait form before the citation  got=%s" % ("ok  " if good else "MISS", rs))
rs = []
runbehind.check(sixcol.to_internal(_wait_row(reco="RECOMMEND: keep the booked check at 07:13 PST as the closer. TESTED: booked (evidence.log L1).")),
                lambda c, m: rs.append(c), lambda c, m: None)
good = "RECO-STATED" in rs; ok += good; extra += 1
rows.append("%s serial 60: RECO-STATED still fails a clock time in the advice itself  got=%s" % ("ok  " if good else "MISS", rs))
os.unlink(emptytr)
print("\n".join(rows))
total = len(cases) + 1 + 3 + extra
print("O17 SELFTEST %s (%d of %d)" % ("OK" if ok == total else "FAILED", ok, total))
sys.exit(0 if ok == total else 1)
