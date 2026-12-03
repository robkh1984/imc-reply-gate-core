#!/usr/bin/env python3
"""serial 48 (O11, OI-0979, Rob R465 2026-12-02 21:37 PST, row 3 choice b): precheck refuses a draft changed after a
review that had findings, until the changed draft is reviewed again. O11 reproduced the gap on serial 47: the record
with 1 finding gave REVIEW-FINDINGS-OPEN on the unedited draft and PRECHECK PASS after a one-phrase edit.
Cases: A unedited, 1 finding -> REVIEW-FINDINGS-OPEN; B edited, 1 finding -> REVIEW-FINDINGS-UNREVIEWED and no PASS;
C edited, 0 findings -> neither code (the review-once flow stays). Exit 0 = all pass."""
import hashlib, os, re, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
PRE = os.path.join(HERE, "precheck.py")
DRAFT = ("Two keys of a removed project hold verify.sh red; the row below asks Rob to rule.\n\n"
         "OBJECTIVE 1 - Fixture objective [IN PROGRESS]\n\n"
         "| ID | Issue/Action | Owner | Recommendation | Pros | Cons with Risks and Mitigations |\n"
         "|---|---|---|---|---|---|\n"
         "| 1 (fixture keys) | verify.sh fails on two stale keys. BLOCKS: none. | Rob | DECISION: Known: the uuid is absent "
         "from the live list (evidence.log L1). Unknown: whether the project was deleted; no run can measure it. Choices: "
         "(a) retire the keys; (b) keep them. Recommended: (a), because the keys cannot be recaptured (evidence.log L1). | "
         "verify.sh can go green. | Con:&nbsp;a&nbsp;retired&nbsp;key&nbsp;is&nbsp;no&nbsp;longer compared.<br>- Risk: edits go "
         "unwatched.<br>- Mitigation: projectscope reports a returning uuid. |\n")


def sha_of(path):
    t = open(path, encoding="utf-8").read()
    keep = [l for l in t.split("\n") if not re.match(r"^\s*\*{0,2}PRE-SEND REVIEW\*{0,2}\s*:", l, re.I) and not l.startswith("REPLYGATE")]
    return hashlib.sha256("\n".join(keep).encode("utf-8")).hexdigest()


def run(findings, edit):
    d = tempfile.mkdtemp(prefix="rb979-")
    dp = os.path.join(d, "d.md")
    open(dp, "w", encoding="utf-8").write(DRAFT)
    open(dp + ".reviewed", "w", encoding="utf-8").write(DRAFT)
    lines = ["DRAFT: d.md", "DRAFT-SHA256: " + sha_of(dp), "", "FINDINGS: %d" % findings, ""]
    lines += ["%d. \"a sentence\" has no evidence.log line behind it." % (i + 1) for i in range(findings)]
    lines += ["", "RECOMMENDATION-CHECK: SUPPORTED. Each cell cites a line that measures its basis; this is a fixture "
              "record padded past the minimum length the record check requires.", "",
              "VERIFIED: evidence.log L1. Fixture padding so the record exceeds four hundred bytes, as the R120c check "
              "requires of a real review record; it reviews no real draft."]
    open(dp + ".review", "w", encoding="utf-8").write("\n".join(lines) + "\n")
    if edit:
        open(dp, "w", encoding="utf-8").write(DRAFT.replace("hold verify.sh red", "keep verify.sh red"))
    env = dict(os.environ, HOME=d)
    p = subprocess.run([sys.executable, PRE, dp], capture_output=True, text=True, env=env, cwd=d, timeout=300)
    return p.stdout + p.stderr


bad = 0
def chk(name, cond):
    global bad
    print(("PASS " if cond else "FAIL ") + name)
    bad += not cond

a = run(1, False)
chk("A: unedited draft with 1 open finding -> REVIEW-FINDINGS-OPEN", "REVIEW-FINDINGS-OPEN" in a)
b = run(1, True)
chk("B: draft edited after a review with 1 finding -> REVIEW-FINDINGS-UNREVIEWED and no PRECHECK PASS",
    "REVIEW-FINDINGS-UNREVIEWED" in b and "PRECHECK PASS" not in b)
c = run(0, True)
chk("C: draft edited after a review with 0 findings -> neither code (review-once flow kept)",
    "REVIEW-FINDINGS-UNREVIEWED" not in c and "REVIEW-FINDINGS-OPEN" not in c)
print("reviewbind979_selftest: %d of 3 pass" % (3 - bad))
sys.exit(1 if bad else 0)
