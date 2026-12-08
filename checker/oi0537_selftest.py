#!/usr/bin/env python3
"""OI-0537 control (core serial 61): the gate's requirements are disclosed in one run, not one failure at a time.
(A) the first REVIEW-RECORD failure on a draft with no record names every record requirement (serial 60 named two);
(B) precheck.py --contract lists every check code with its file and line, REVIEW-RECORD among them;
(C) a record written by the documented route (the o2 fixtures' real ledgerreview records) passes REVIEW-RECORD first run."""
import os, re, shutil, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); FX = os.path.join(HERE, "fixtures_o2")
ok = bad = 0
def chk(name, cond):
    global ok, bad
    print(("ok   " if cond else "FAIL ") + name); ok += bool(cond); bad += (not cond)
def precheck(case, with_review):
    d = tempfile.mkdtemp(); home = tempfile.mkdtemp()
    shutil.copy(os.path.join(FX, "cases", case + ".md"), d)
    rv = os.path.join(FX, "reviews", case + ".md.review")
    if with_review and os.path.isfile(rv):
        shutil.copy(rv, d)
    env = dict(os.environ, HOME=home, IMC_PRECHECK_PANEL="0", REPLY_GATE_REPLAY="0",
               IMC_EVIDENCE_LOG=os.path.join(FX, "ledgerroot", "fx-o2", "evidence.log"))
    for v in ("CLAUDE_CODE_SESSION_ID", "CLAUDE_SESSION_ID", "IMC_PRESEND", "IMC_REPLYGATE"):
        env.pop(v, None)
    return subprocess.run([sys.executable, os.path.join(HERE, "precheck.py"), os.path.join(d, case + ".md")],
                          capture_output=True, text=True, env=env).stdout
out = precheck("V02", False)
rr = " ".join(re.findall(r"^FAIL  \[REVIEW-RECORD\] (.*)$", out, re.M))
chk("(A) V02 with no record fails REVIEW-RECORD", bool(rr))
for need in ("DRAFT-SHA256", "FINDINGS:", "VERIFIED:", "numbered finding", "ledgerreview.py --record"):
    chk("(A) the first REVIEW-RECORD message names %r" % need, need in rr)
c = subprocess.run([sys.executable, os.path.join(HERE, "precheck.py"), "--contract"], capture_output=True, text=True)
chk("(B) --contract exits 0", c.returncode == 0)
chk("(B) --contract lists over 100 codes, each with file:line", len(re.findall(r"^\[ \] [A-Z][A-Z0-9-]+  \(\S+\.py:\d+\)", c.stdout, re.M)) > 100)
chk("(B) --contract lists REVIEW-RECORD and prints the NO-SELFTEST count", "[ ] REVIEW-RECORD" in c.stdout and re.search(r"\d+ NO-SELFTEST", c.stdout))
chk("(B) precheck's FAIL line points at --contract", "--contract" in out)
good = precheck("V02", True)
chk("(C) V02 with its real ledgerreview record: no REVIEW-RECORD failure", "[REVIEW-RECORD]" not in good)
print("OI-0537 SELFTEST %d of %d" % (ok, ok + bad)); sys.exit(1 if bad else 0)
