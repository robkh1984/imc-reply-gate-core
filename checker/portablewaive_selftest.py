"""O10 serial 46 (OI-0819): the portable reply checker applies waivers.txt, and only in portable mode.
Exit 0 = every control classified as expected."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import replycheck as R
d = tempfile.mkdtemp(); open(os.path.join(d, "waivers.txt"), "w").write("# c\nTEST-FIELD\nOPEN-ROW-LINK\n")
def run(env, here, fails):
    f = list(fails); w = R._portable_waive(f, environ=env, here=here); return [c for c, _ in f], [c for c, _ in w]
F = [("TEST-FIELD", "x"), ("OPEN-ROW-LINK", "y"), ("DECISION-ROW", "z")]
cases = [
    ("portable mode: waived codes move to WAIVED, a real FAIL stays", run({"REPLYCHECK_PORTABLE": "1"}, d, F), (["DECISION-ROW"], ["TEST-FIELD", "OPEN-ROW-LINK"])),
    ("portable mode, only waived codes: no FAIL left (exit 0)", run({"REPLYCHECK_PORTABLE": "1"}, d, F[:2]), ([], ["TEST-FIELD", "OPEN-ROW-LINK"])),
    ("CONTROL not portable: nothing is waived", run({}, d, F), (["TEST-FIELD", "OPEN-ROW-LINK", "DECISION-ROW"], [])),
    ("CONTROL portable but no waivers.txt: nothing is waived", run({"REPLYCHECK_PORTABLE": "1"}, tempfile.mkdtemp(), F), (["TEST-FIELD", "OPEN-ROW-LINK", "DECISION-ROW"], [])),
    ("the core ships checker/waivers.txt beside replycheck.py", (os.path.isfile(os.path.join(HERE, "waivers.txt")),), (True,)),
]
bad = 0
for name, got, want in cases:
    ok = got == want; bad += 0 if ok else 1
    print(("ok   " if ok else "MISS ") + name + "  got=%r" % (got,))
print("PORTABLEWAIVE SELFTEST %s (%d of %d)" % ("OK" if not bad else "FAILED", len(cases) - bad, len(cases)))
sys.exit(1 if bad else 0)
