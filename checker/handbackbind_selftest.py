#!/usr/bin/env python3
"""Serial 53 control (O5 final measure 2026-12-04, OI-1017 / OI-1031: review record refuses SubagentHandback answers).
A reviewer's answer reaches the session as the input of a SubagentHandback call. hooks/ledger.py now keeps up to
20000+2000 characters of that input, and checker/ledgerreview.py bind_ok binds such a line only when the verdict is
visible and equal to the answer's, taking the draft binding from the next Agent launch's brief.
Cases: real verdict records; flipped verdict refused; an answer no reviewer gave refused; draft edited after review
refused; a handback cut the old way (300+100) refused because its verdict is not visible."""
import os, sys, tempfile, importlib.util
HERE = os.path.dirname(os.path.abspath(__file__)); CORE = os.path.dirname(HERE)
def load(name, p):
    sp = importlib.util.spec_from_file_location(name, p); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m
L = load("hb_ledger", os.path.join(CORE, "hooks", "ledger.py")); R = load("hb_lr", os.path.join(HERE, "ledgerreview.py"))
tmp = tempfile.mkdtemp(); L.DIR = tmp
rev = os.path.join(tmp, "rev"); os.makedirs(rev); open(os.path.join(rev, "final.md"), "w").write("draft v1\n")
dp = os.path.join(tmp, "final.md"); open(dp, "w").write("draft v1\n")
answer = ("FINDINGS: 1\n1. " + "x" * 3000 + "\nRECOMMENDATION-CHECK: SUPPORTED - every cell passes.\nVERIFIED: "
          + ", ".join("L%d" % k for k in range(1, 400)))
L.append("s1", "SubagentHandback", {"message": answer}, {"success": True}, "t1")
L.append("s1", "Agent", {"model": "sonnet", "prompt": "The folder %s/ holds the draft (final.md)" % rev}, "done", "t2")
lp = L.path("s1"); ok = bad = 0
def chk(name, got, want):
    global ok, bad
    r = got[0] == want; ok += r; bad += (not r); print(("ok   " if r else "FAIL ") + name + " | " + got[1][:100])
chk("real SUPPORTED verdict on a full handback records", R.bind_ok(answer, lp, draft=dp), True)
chk("flipped verdict is refused", R.bind_ok(answer.replace("CHECK: SUPPORTED", "CHECK: NOT SUPPORTED"), lp, draft=dp), False)
chk("an answer no reviewer gave is refused", R.bind_ok("FINDINGS: 0\nmade up RECOMMENDATION-CHECK: SUPPORTED", lp, draft=dp), False)
open(dp, "w").write("draft v2 edited\n")
chk("a draft edited after review is refused", R.bind_ok(answer, lp, draft=dp), False)
open(dp, "w").write("draft v1\n")
L.append("s2", "SubagentHandback", {"message": L.excerpt(answer, 300, 100)}, {"success": True}, "t3")
L.append("s2", "Agent", {"model": "sonnet", "prompt": "The folder %s/ holds the draft (final.md)" % rev}, "done", "t4")
chk("a handback cut the old way (verdict not visible) is refused", R.bind_ok(answer, L.path("s2"), draft=dp), False)
# real brief shapes (independent review 2026-12-04): a long path-first brief and a --print-prompt brief (~3900 chars,
# DRAFT-SHA256 at its end) must keep the draft binding after the ledger excerpt.
deep = os.path.join(tmp, "claude-0", "-home-claude", "8a1b1a68-147c-5ae2-8839-d06522b0c774", "scratchpad", "final-review")
os.makedirs(deep); open(os.path.join(deep, "final.md"), "w").write("draft v1\n")
long_brief = ("The brief is the file %s/prompt.txt - read it in full and follow it exactly. The folder %s/ holds the draft "
              "(final.md), evidence.log and ledger-verify.txt. Work read-only. Your final message must be your complete "
              "answer in the brief's format." % (deep, deep))
import hashlib as _h
pp_brief = ("FIXED REVIEWER RUBRIC " + "r" * 3700 + "\n\nDRAFT-SHA256: %s (the exact bytes of final.md under review)"
            % _h.sha256(b"draft v1\n").hexdigest())
for n, (label, brief) in enumerate((("a long path-first brief", long_brief), ("a --print-prompt brief", pp_brief))):
    sid = "s%d" % (3 + n)
    L.append(sid, "SubagentHandback", {"message": answer}, {"success": True}, "h%d" % n)
    L.append(sid, "Agent", {"model": "sonnet", "prompt": brief}, "done", "g%d" % n)
    chk(label + " keeps its draft binding", R.bind_ok(answer, L.path(sid), draft=dp), True)
# independent review 2026-12-04: a reviewer answer over 8 KB once broke the ledger chain (_last read only 8192 bytes),
# so the Agent line after it was FORGED and the record refused. A 15k-character answer must still verify and bind.
big = "FINDINGS: 0\n" + "z" * 15000 + "\nRECOMMENDATION-CHECK: SUPPORTED - every cell passes.\nVERIFIED: " + ", ".join("L%d" % k for k in range(1, 300))
L.append("s9", "SubagentHandback", {"message": big}, {"success": True}, "h9")
L.append("s9", "Agent", {"model": "sonnet", "prompt": long_brief}, "done", "g9")
chk("a 15k-character answer keeps the chain and binds", R.bind_ok(big, L.path("s9"), draft=dp), True)
n_lines, bad_lines = L.verify(L.path("s9"))
chk("the ledger after a 15k-character answer verifies", (not bad_lines, "%d lines, %d bad" % (n_lines, len(bad_lines))), True)
print("handbackbind_selftest: %d of %d pass" % (ok, ok + bad))
sys.exit(1 if bad else 0)
