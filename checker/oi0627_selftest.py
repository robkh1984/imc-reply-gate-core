#!/usr/bin/env python3
"""oi0627_selftest.py (core serial 61, cluster B: OI-0627, OI-0640, OI-0550, OI-0655).

The pre-send review record <draft>.review (and the kept <draft>.reviewed copy) is written by the gate, never by the
session under review. Before serial 61 nothing in the gate wrote it: reviewpanel.py review printed the reviewer's findings
and stopped, and the only script that could write it, ledgerreview.py --record, was refused by preaction.py for want of a
stamp, so the drafting Claude was left to type the record and its hash itself (the audited party certifying its own audit,
which the auto-mode classifier then refused as Undermining Oversight).

Controls:
  A  preaction admits ledgerreview.py --print-prompt and --record as pipeline steps, and still refuses a look-alike
  B  reviewpanel.py review on a table draft (fake reviewer on PATH) writes <draft>.review and <draft>.reviewed itself,
     with a DRAFT line and the gate's own DRAFT-SHA256; this test writes neither file
  C  precheck.py, run on that draft, prints no REVIEW-RECORD, PRE-SEND-REVIEW or REC-NOT-SUPPORTED failure
     (without the record it prints REVIEW-RECORD: the control that this test can tell the two apart)
  F  one precheck.py run on a fresh draft runs the gate's reviewer, which writes the record, then passes the record checks
  D  a reviewer answer with no VERIFIED:/RECOMMENDATION-CHECK: line writes no record
  E  a draft edited after the review no longer matches a record that found findings (REVIEW-FINDINGS-UNREVIEWED)
Exit 0 = all pass."""
import importlib.util, json, os, re, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
CORE = os.path.dirname(HERE)
bad = 0


def check(name, ok, why=""):
    global bad
    bad += not ok
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else "  " + why))


# ---- A: preaction pipeline allowlist
os.environ["IMC_PREACTION_DIR"] = tempfile.mkdtemp()
sp = importlib.util.spec_from_file_location("pa", os.path.join(CORE, "hooks", "preaction.py"))
pa = importlib.util.module_from_spec(sp); sp.loader.exec_module(pa)
C = "/home/claude/.claude/imc-reply-gate-core/v61-0123456789ab"
LR = 'python3 "%s/checker/ledgerreview.py"' % C
for name, cmd, want in [
        ("A1 ledgerreview.py --record <draft> <answer> needs no stamp", LR + " --record /tmp/x/scratchpad/r.md /tmp/x/scratchpad/ans.txt", 0),
        ("A2 ledgerreview.py --print-prompt <draft> needs no stamp", LR + " --print-prompt /tmp/x/scratchpad/r.md", 0),
        ("A3 a redirect after --record is still refused", LR + " --record /tmp/x/r.md /tmp/x/a.txt > ~/.claude/x", 2),
        ("A4 a chained command after --record is still refused", LR + " --record /tmp/x/r.md /tmp/x/a.txt; rm -rf ~", 2),
        ("A5 the live reviewer run (no --record) is not a pipeline step", LR + " /tmp/x/r.md --evidence /tmp/e.log", 2),
        ("A6 a ledgerreview.py outside the core folders is refused", 'python3 /tmp/evil/ledgerreview.py --record /tmp/x/r.md /tmp/x/a.txt', 2),
        # review finding 1: command injection through the argument class (all returned 0 before)
        ("A7 --record with a $(...) in the draft path is refused", LR + " --record $(rm${IFS}-rf${IFS}~).md /tmp/a", 2),
        ("A8 --record with a backtick command is refused", LR + " --record /tmp/x/r.md `id`", 2),
        ("A9 --print-prompt with a backtick command is refused", LR + " --print-prompt `touch${IFS}/tmp/pwn`.md", 2),
        ("A10 --record on a draft outside /tmp and scratchpad is refused", LR + " --record /home/claude/.claude/CLAUDE.md /tmp/a.txt", 2),
        ("A11 --record with .. in the draft path is refused", LR + " --record /tmp/../root/x.md /tmp/a.txt", 2),
        ("A12 a tab between the arguments is refused", LR + " --record\t/tmp/x/r.md\t/tmp/a.txt", 2),
        ("A13 --record answer file with ${IFS} is refused", LR + " --record /tmp/x/r.md /tmp/a${IFS}b", 2),
        ("A14 precheck.py $(id) is refused (GATE_SCRIPT, same flaw on serial 60)", 'python3 "%s/checker/precheck.py" $(id)' % C, 2),
        ("A15 a $(...) in the home-folder segment is refused", 'python3 "/home/$(id)/.claude/imc-reply-gate-core/v61-0123456789ab/checker/precheck.py" /tmp/x/r.md', 2),
        ("A16 precheck.py on a legitimate draft path is still allowed", 'python3 "%s/checker/precheck.py" /tmp/x/scratchpad/draft.md' % C, 0),
        ("A17 precheck.py on a draft outside the draft folders is refused", 'python3 "%s/checker/precheck.py" /home/claude/.claude/CLAUDE.md' % C, 2),
        ("A18 --print-prompt on a legitimate draft is still allowed", LR + " --print-prompt /tmp/x/draft.md", 0),
        ("A19 --record on a legitimate draft and answer is still allowed", LR + " --record /tmp/x/draft.md /tmp/x/answer.txt", 0)]:
    got = pa.decide("Bash", {"command": cmd}, "s1")[0]
    check(name, got == want, "got %s want %s" % (got, want))

# ---- B..E: the gate writes the record
FIX = os.path.join(HERE, "fixtures_o1")
work = tempfile.mkdtemp(prefix="oi0627-")
evd = os.path.join(work, "ev"); os.makedirs(os.path.join(evd, "sess"))
shutil.copy(os.path.join(FIX, "evidence.log"), os.path.join(evd, "sess", "evidence.log"))
shutil.copy(os.path.join(FIX, "ledger-key.txt"), os.path.join(evd, "sess", ".key"))
home = os.path.join(work, "home"); os.makedirs(os.path.join(home, ".claude"))
TABLE = ("Status.\n\n| ID | Issue/Action | Owner | Recommendation | Pros | Cons with Risks and Mitigations |\n"
         "|---|---|---|---|---|---|\n| 1 (Merge) | Merge the fix | Claude | None | Pro: small. | Con: none. |\n")
REPLY = ("FINDINGS: 0\n\nRECOMMENDATION-CHECK: SUPPORTED, the only row recommends nothing and is owned by Claude.\n\n"
         "VERIFIED: nothing in evidence.log is cited by the draft. The draft's one row, 'Merge the fix', is owned by Claude and "
         "recommends nothing; the rubric passes a Claude-owned row that recommends nothing. No evidence.log line is cited, "
         "so there is no line to open, forge-check or chain-check, and ledger-verify.txt lists none against this draft.")
REPLY1 = ("FINDINGS: 1\n\n1. \"Merge the fix\" has no run behind it.\n\nRECOMMENDATION-CHECK: SUPPORTED, no cell recommends.\n\n"
          "VERIFIED: nothing cited by the draft, so no evidence.log line was opened; the one row, Merge the fix, cites none and "
          "recommends nothing, which the rubric passes for a Claude-owned row. ledger-verify.txt lists no bad line for it.")
NOVERIFY = "FINDINGS: 0\n\nRECOMMENDATION-CHECK: SUPPORTED."
fake = os.path.join(work, "bin"); os.makedirs(fake)


def fake_reviewer(result):
    p = os.path.join(fake, "claude")
    open(p, "w").write("#!/usr/bin/env python3\nimport json\nprint(json.dumps({'type': 'result', 'subtype': 'success', 'is_error': False, "
                       "'result': %r, 'total_cost_usd': 0.05}))\n" % result)
    os.chmod(p, 0o755)


env = dict(os.environ, PATH=fake + os.pathsep + os.environ["PATH"], IMC_EVIDENCE_DIR=evd, CLAUDE_CODE_SESSION_ID="sess",
           IMC_PANEL_SKIP_PROBE="1", HOME=home, IMC_PRECHECK_PANEL="0")
env.pop("REPLYCHECK_DRAFT", None)


def gate_review(draft):
    return subprocess.run([sys.executable, os.path.join(CORE, "hooks", "reviewpanel.py"), "review", draft],
                          capture_output=True, text=True, env=env, cwd=work, timeout=120)


def precheck_codes(draft, panel="0"):
    r = subprocess.run([sys.executable, os.path.join(HERE, "precheck.py"), draft], capture_output=True, text=True,
                       env=dict(env, IMC_PRECHECK_PANEL=panel), cwd=work, timeout=170)
    return set(re.findall(r"\b(REVIEW-RECORD|PRE-SEND-REVIEW|REC-NOT-SUPPORTED|REVIEW-FINDINGS-OPEN|REVIEW-FINDINGS-UNREVIEWED)\b", r.stdout + r.stderr))


draft = os.path.join(work, "reply.md"); open(draft, "w").write(TABLE)
check("C0 control: with no record precheck prints REVIEW-RECORD", "REVIEW-RECORD" in precheck_codes(draft))
fake_reviewer(REPLY)
r = gate_review(draft)
check("B1 reviewpanel.py review exits 0 on a clean review", r.returncode == 0, "rc %s %s" % (r.returncode, r.stdout[-200:]))
rec = open(draft + ".review").read() if os.path.isfile(draft + ".review") else ""
import hashlib
check("B2 the gate wrote <draft>.review with DRAFT and the reviewer's own output",
      rec.startswith("DRAFT: reply.md\n") and "RECOMMENDATION-CHECK: SUPPORTED" in rec and "FINDINGS: 0" in rec, rec[:80])
check("B3 the gate wrote DRAFT-SHA256 of the draft bytes", ("DRAFT-SHA256: " + hashlib.sha256(open(draft, "rb").read()).hexdigest()) in rec)
check("B4 the gate kept <draft>.reviewed equal to the reviewed bytes", os.path.isfile(draft + ".reviewed") and open(draft + ".reviewed").read() == TABLE)
check("C1 precheck on the gate-written record prints no review-record failure", not (precheck_codes(draft) & {"REVIEW-RECORD", "PRE-SEND-REVIEW", "REC-NOT-SUPPORTED"}),
      str(precheck_codes(draft)))
# a draft edited after a clean review still passes through the kept copy (the field's review-once flow); a findings review does not
open(draft, "w").write(TABLE.replace("Status.", "Status, edited."))
check("C2 a draft edited after a 0-finding review still passes on the kept .reviewed copy", "REVIEW-RECORD" not in precheck_codes(draft))
draft1 = os.path.join(work, "reply1.md"); open(draft1, "w").write(TABLE)
fake_reviewer(REPLY1)
r = gate_review(draft1)
check("B5 a panel review with findings exits 1 and writes NO record (0.3.30: panel findings warn only)", r.returncode == 1 and not os.path.exists(draft1 + ".review") and not os.path.exists(draft1 + ".reviewed"), "rc %s" % r.returncode)
# a findings record comes only from an Agent review recorded with ledgerreview.py --record (here: its writer, called as --record calls it)
sys.path.insert(0, HERE)
import ledgerreview as LRV
def findings_record(path):
    LRV.write_record(path, REPLY1.strip())
findings_record(draft1)
open(draft1, "w").write(TABLE.replace("Status.", "Status, fixed."))
check("E1 a draft edited after a findings review is refused (REVIEW-FINDINGS-UNREVIEWED)", "REVIEW-FINDINGS-UNREVIEWED" in precheck_codes(draft1), str(precheck_codes(draft1)))
draft2 = os.path.join(work, "reply2.md"); open(draft2, "w").write(TABLE)
fake_reviewer(NOVERIFY)
r = gate_review(draft2)
check("D1 an answer with no VERIFIED: line writes no record", not os.path.exists(draft2 + ".review") and "RECORD NOT WRITTEN" in r.stdout, r.stdout[-200:])

# F: the one-command flow. precheck.py runs the gate's reviewer first, which writes the record, and then checks it: a fresh
# draft with no record passes the review-record checks on the FIRST precheck, with the session having written nothing.
draft3 = os.path.join(work, "reply3.md"); open(draft3, "w").write(TABLE)
fake_reviewer(REPLY)
c3 = precheck_codes(draft3, panel="1")
check("F1 one precheck run on a fresh draft writes the record and prints no review-record failure",
      os.path.isfile(draft3 + ".review") and not (c3 & {"REVIEW-RECORD", "PRE-SEND-REVIEW", "REC-NOT-SUPPORTED"}), str(c3))

# G (review finding 2): the panel runs on EVERY precheck now, so it must never turn a clean existing record into a blocking one
# and never replace the kept .reviewed copy. It writes only when no record exists or the record binds to neither the draft nor
# the kept copy.
def precheck_out(draft, panel="1"):
    r = subprocess.run([sys.executable, os.path.join(HERE, "precheck.py"), draft], capture_output=True, text=True,
                       env=dict(env, IMC_PRECHECK_PANEL=panel), cwd=work, timeout=170)
    return r.stdout + r.stderr


draft4 = os.path.join(work, "reply4.md"); open(draft4, "w").write(TABLE)
fake_reviewer(REPLY)
gate_review(draft4)                                   # a clean record, FINDINGS: 0
rec_before, kept_before = open(draft4 + ".review").read(), open(draft4 + ".reviewed").read()
fake_reviewer(REPLY1)                                 # a hostile panel: one finding on every draft
out = precheck_out(draft4)
check("G1 a hostile panel does not overwrite an existing clean record", open(draft4 + ".review").read() == rec_before and "FINDINGS: 0" in open(draft4 + ".review").read())
check("G2 a hostile panel does not turn a clean record into REVIEW-FINDINGS-OPEN", "REVIEW-FINDINGS-OPEN" not in out and "REVIEW-RECORD" not in out, out[-400:])
check("G3 the hostile panel's findings are still shown as a warning", "PANEL-FINDINGS" in out, out[-300:])
open(draft4, "w").write(TABLE.replace("Status.", "Status, edited."))     # edited after the clean review
out = precheck_out(draft4)
check("G4 .reviewed is never replaced by the edited draft on a re-run", open(draft4 + ".reviewed").read() == kept_before)
check("G5 a draft edited after a clean review still passes the record checks after the panel re-ran",
      not re.search(r"\b(REVIEW-RECORD|PRE-SEND-REVIEW|REVIEW-FINDINGS-OPEN)\b", out), out[-300:])
# 'fixed rows N': the record found 1 finding, the author fixed the row; the re-run panel must leave the kept copy the fix is checked against
draft5 = os.path.join(work, "reply5.md"); open(draft5, "w").write(TABLE)
findings_record(draft5)                               # an Agent review recorded 1 finding
fake_reviewer(REPLY)                                  # the panel reads the fixed draft and returns clean
kept5 = open(draft5 + ".reviewed").read()
open(draft5, "w").write(TABLE.replace("Merge the fix |", "Merge the fix, with its test |").replace("Status.", "Status.\n\nPRE-SEND REVIEW: independent reviewer returned 1 findings - 1 fixed; fixed rows 1."))
out = precheck_out(draft5)
check("G6 'fixed rows N' draft: the bytes the findings were found in are still kept (.reviewed.1) after the panel's clean record", open(draft5 + ".reviewed.1").read() == kept5)
check("G7 'fixed rows N' draft: no REVIEW-FIX-APPLIED failure and no REVIEW-FINDINGS-UNREVIEWED after precheck re-ran the panel",
      "REVIEW-FIX-APPLIED" not in out and "REVIEW-FINDINGS-UNREVIEWED" not in out, out[-400:])
# a stale record (binds to neither the draft nor the kept copy) is still replaced: a fresh panel run on a changed draft records
draft6 = os.path.join(work, "reply6.md"); open(draft6, "w").write(TABLE)
fake_reviewer(REPLY); gate_review(draft6)
open(draft6, "w").write(TABLE.replace("Status.", "Status, again.")); open(draft6 + ".reviewed", "w").write("something else\n")
fake_reviewer(REPLY1); precheck_out(draft6)
check("G8a a stale record is NOT replaced by a hostile panel's findings (warn only)", "FINDINGS: 0" in open(draft6 + ".review").read())
fake_reviewer(REPLY); precheck_out(draft6)
check("G8b a stale record is rewritten by a clean panel review of the current draft", open(draft6 + ".reviewed").read() == open(draft6).read())

# S (review round 2, N6): a findings record (Agent review) that binds only to the kept .reviewed copy, then the author fixes the row
draft7 = os.path.join(work, "reply7.md"); open(draft7, "w").write(TABLE)
findings_record(draft7); old7 = open(draft7 + ".reviewed").read()
FIXED7 = TABLE.replace("Merge the fix |", "Merge the fix, with its test |").replace("Status.", "Status.\n\nPRE-SEND REVIEW: independent reviewer returned 1 findings - 1 fixed; fixed rows 1.")
open(draft7, "w").write(FIXED7)
fake_reviewer(REPLY1); out = precheck_out(draft7)
check("S1 a hostile panel on the fixed draft leaves the findings record (still REVIEW-FINDINGS-UNREVIEWED: nobody read the fix)", "REVIEW-FINDINGS-UNREVIEWED" in out and "FINDINGS: 1" in open(draft7 + ".review").read(), out[-300:])
fake_reviewer(REPLY); out = precheck_out(draft7)
check("S2 a clean panel review of the fixed draft writes the new record (no REVIEW-FINDINGS-UNREVIEWED, no REVIEW-FINDINGS-OPEN)",
      "REVIEW-FINDINGS-UNREVIEWED" not in out and "REVIEW-FINDINGS-OPEN" not in out and "FINDINGS: 0" in open(draft7 + ".review").read(), out[-400:])
check("S2b the old kept copy moved to .reviewed.1 and 'fixed rows 1' still passes REVIEW-FIX-APPLIED",
      os.path.isfile(draft7 + ".reviewed.1") and open(draft7 + ".reviewed.1").read() == old7 and "REVIEW-FIX-APPLIED" not in out, out[-400:])
check("S2c the record names the current bytes of the fixed draft", ("DRAFT-SHA256: " + hashlib.sha256(open(draft7, "rb").read()).hexdigest()) in open(draft7 + ".review").read() or open(draft7 + ".reviewed").read() == FIXED7)
# N8: the gate writes a record only next to a .md draft, never a copy of another file (a secrets file) beside it
open(os.path.join(work, ".env"), "w").write("API_KEY=sk-secret\n")
fake_reviewer(REPLY)
r = subprocess.run([sys.executable, os.path.join(CORE, "hooks", "reviewpanel.py"), "review", ".env"], capture_output=True, text=True, env=env, cwd=work, timeout=120)
check("N8 reviewpanel review .env writes no .env.review and no .env.reviewed copy",
      not os.path.exists(os.path.join(work, ".env.review")) and not os.path.exists(os.path.join(work, ".env.reviewed")) and "RECORD NOT WRITTEN" in r.stdout, r.stdout[-200:])
# S3: on a fresh draft with no record a hostile panel writes no record, and precheck only warns
draft8 = os.path.join(work, "reply8.md"); open(draft8, "w").write(TABLE)
fake_reviewer(REPLY1); out = precheck_out(draft8)
check("S3 a hostile panel on a fresh draft writes no record and prints PANEL-FINDINGS as a warning", not os.path.exists(draft8 + ".review") and "PANEL-FINDINGS" in out and "REVIEW-FINDINGS-OPEN" not in out, out[-300:])

print("OI-0627 SELFTEST %s" % ("OK" if not bad else "FAIL (%d)" % bad))
sys.exit(1 if bad else 0)
