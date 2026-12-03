#!/usr/bin/env python3
"""Serial 42 (O8 OI-0865 close-out): ledgerreview.py --record binds a reviewer answer to an Agent or SendMessage output
the evidence hook wrote. Controls run bind_ok on a throwaway ledger (verify=False). Exit 0 = all pass."""
import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ledgerreview as lr
REAL = ("FINDINGS: 1\n\n1. \"BLOCKED: the fire call failed (evidence.log L23).\" L23 is a git push that returned 403, not a fire call.\n\n"
        "RECOMMENDATION-CHECK: NOT SUPPORTED. Row 1 cites L23, a failed git push.\n\nVERIFIED: evidence.log L23.")
def esc(s): return s.replace("\\", "\\\\").replace("\t", "\\t").replace("\n", "\\n")
d = tempfile.mkdtemp(prefix="recordbind-")
DRAFT = os.path.join(d, "draft.md"); open(DRAFT, "w").write("draft v1\n")
EDITED = os.path.join(d, "edited.md"); open(EDITED, "w").write("draft v2, edited after review\n")
fx = tempfile.NamedTemporaryFile("w", suffix=".log", delete=False)
fx.write("1\t2026-12-02 14:40:14 PST\tAgent\tid=toolu_x\tin=000000000000\tcmd=model=sonnet prompt=Work in %s. The report file is draft.md there.\tout=" % d + esc(REAL) + "\tmac=0123456789abcdef\n")
fx.write("2\t2026-12-02 14:41:00 PST\tBash\tid=toolu_y\tin=000000000000\tcmd=command=cat\tout=" + esc("FINDINGS: 0\n\nRECOMMENDATION-CHECK: SUPPORTED") + "\tmac=0123456789abcdef\n")
fx.close()
CASES = [
    ("verbatim reviewer output is accepted", REAL, fx.name, True),
    ("whitespace-reflowed copy of the output is accepted", REAL.replace("\n\n", "\n"), fx.name, True),
    ("hand-written answer no reviewer gave is refused", "FINDINGS: 0\n\nRECOMMENDATION-CHECK: SUPPORTED, every cell passes.\n\nVERIFIED: L1.", fx.name, False),
    ("reviewer text with the verdict flipped is refused", REAL.replace("NOT SUPPORTED", "SUPPORTED"), fx.name, False),
    ("text that only a Bash output printed is refused", "FINDINGS: 0\n\nRECOMMENDATION-CHECK: SUPPORTED", fx.name, False),
    ("no evidence.log is refused", REAL, "/nonexistent/evidence.log", False),
]
import hashlib as _h
SHA1 = _h.sha256(open(DRAFT, "rb").read()).hexdigest()
fx2 = tempfile.NamedTemporaryFile("w", suffix=".log", delete=False)
fx2.write("1\t2026-12-02 14:40:14 PST\tAgent\tid=toolu_z\tin=000000000000\tcmd=model=sonnet prompt=Work in %s. The report file is draft.md there. DRAFT-SHA256: %s\tout=" % (d, SHA1) + esc(REAL) + "\tmac=0123456789abcdef\n")
fx2.close()
DCASES = [
    ("serial 43: verdict recorded against the draft the brief named", DRAFT, True),
    ("serial 43: the same verdict recorded against an edited draft is refused", EDITED, False),
]
bad = 0
for name, res, lp, want in CASES:
    ok, why = lr.bind_ok(res, lp, verify=False)
    good = ok == want; bad += not good
    print(("PASS " if good else "FAIL ") + name + " -> " + ("accepted" if ok else "refused: " + why[:70]))
for name, dr, want in DCASES:
    ok, why = lr.bind_ok(REAL, fx.name, verify=False, draft=dr)
    good = ok == want; bad += not good
    print(("PASS " if good else "FAIL ") + name + " -> " + ("accepted" if ok else "refused: " + why[:70]))
ok, why = lr.bind_ok(REAL, fx2.name, verify=False, draft=DRAFT); good = ok; bad += not good; n_extra = 2
print(("PASS " if good else "FAIL ") + "serial 44: brief's DRAFT-SHA256 equals the draft -> " + ("accepted" if ok else "refused"))
open(DRAFT, "w").write("draft v1 edited in place after review\n")
ok, why = lr.bind_ok(REAL, fx2.name, verify=False, draft=DRAFT); good = not ok; bad += not good
print(("PASS " if good else "FAIL ") + "serial 44: in-place edit after review is refused -> " + ("accepted" if ok else "refused"))
os.unlink(fx2.name)
# serial 47 (O11 OI-0973): an async reviewer. The Agent launch returns only its agentId; its verdict reaches the session
# as a notification, so the session sends the agent a SendMessage asking it to repeat its answer verbatim.
open(DRAFT, "w").write("draft v3 reviewed by an async agent\n")
SHA3 = _h.sha256(open(DRAFT, "rb").read()).hexdigest()
fx3 = tempfile.NamedTemporaryFile("w", suffix=".log", delete=False)
fx3.write("1\t2026-12-02 20:40:00 PST\tAgent\tid=toolu_a\tin=000000000000\tcmd=model=sonnet subagent_type=default prompt=Work in %s. The report file is draft.md there. DRAFT-SHA256: %s\tout=" % (d, SHA3) + esc("Async agent launched successfully.\n{\"agentId\": \"a9f00ddba11c0ffee\"}") + "\tmac=0123456789abcdef\n")
fx3.write("2\t2026-12-02 20:41:00 PST\tSendMessage\tid=toolu_b\tin=000000000000\tcmd=to=a9f00ddba11c0ffee message=Repeat your final answer verbatim. DRAFT-SHA256: %s\tout=" % ("0" * 64) + esc('{"inlineHandback": {"content": [{"text": "' + REAL + '"}]}}') + "\tmac=0123456789abcdef\n")
fx3.write("3\t2026-12-02 20:42:00 PST\tSendMessage\tid=toolu_c\tin=000000000000\tcmd=message=Repeat it. The report file is %s\tout=" % DRAFT + esc(REAL.replace("L23 is", "L23 really is")) + "\tmac=0123456789abcdef\n")
fx3.close()
ok, why = lr.bind_ok(REAL, fx3.name, verify=False, draft=DRAFT); good = ok; bad += not good; n_extra += 1
print(("PASS " if good else "FAIL ") + "serial 47: async reviewer's verdict repeated over SendMessage binds to the launch brief -> " + ("accepted" if ok else "refused: " + why[:90]))
open(DRAFT, "w").write("draft v3 edited after the async review\n")
ok, why = lr.bind_ok(REAL, fx3.name, verify=False, draft=DRAFT); good = not ok; bad += not good; n_extra += 1
print(("PASS " if good else "FAIL ") + "serial 47: the same SendMessage verdict against an edited draft is refused (the session's own DRAFT-SHA256 in its message is ignored) -> " + ("accepted" if ok else "refused"))
_alt = REAL.replace("L23 is", "L23 really is")
ok, why = lr.bind_ok(_alt, fx3.name, verify=False, draft=DRAFT); good = not ok; bad += not good; n_extra += 1
print(("PASS " if good else "FAIL ") + "serial 47: a SendMessage line with no to= cannot bind by naming the draft in its own text -> " + ("accepted" if ok else "refused"))
os.unlink(fx3.name)
# serial 49 (O12 OI-0986): the live SendMessage shape, as evidence.log line 287 of session 670cc1a7 recorded it on
# 2026-12-03: the tool output is real JSON (json.dumps), so the reviewer's newlines and quotes are JSON escapes, and an
# app marker block comes first. Serial 47's fixture put raw newlines inside the JSON, which the live tool never does.
import json as _j
REALQ = REAL.replace("L23 is a git push", "L23 is a \"git push\"")
open(DRAFT, "w").write("draft v4 reviewed by an async agent, live handback shape\n")
SHA4 = _h.sha256(open(DRAFT, "rb").read()).hexdigest()
_hb = _j.dumps({"inlineHandback": {"content": [{"text": "<tools-used-before-summary>ReadMcpResourceTool</tools-used-before-summary>\n", "type": "text"}, {"text": REALQ, "type": "text"}]}})
fx4 = tempfile.NamedTemporaryFile("w", suffix=".log", delete=False)
fx4.write("1\t2026-12-03 10:19:00 PST\tAgent\tid=toolu_d\tin=000000000000\tcmd=model=sonnet prompt=Work in %s. The report file is draft.md there. DRAFT-SHA256: %s\tout=" % (d, SHA4) + esc("Async agent launched successfully.\n{\"agentId\": \"a4c4d2f0d95528f59\"}") + "\tmac=0123456789abcdef\n")
fx4.write("2\t2026-12-03 10:20:44 PST\tSendMessage\tid=toolu_e\tin=6713a0b407c4\tcmd=to=a4c4d2f0d95528f59 message=Repeat your final answer verbatim\tout=" + esc(_hb) + "\tmac=0123456789abcdef\n")
fx4.close()
ok, why = lr.bind_ok(REALQ, fx4.name, verify=False, draft=DRAFT); good = ok; bad += not good; n_extra += 1
print(("PASS " if good else "FAIL ") + "serial 49: live inlineHandback JSON (escaped newlines and quotes, marker block first) binds -> " + ("accepted" if ok else "refused: " + why[:90]))
ok, why = lr.bind_ok(REALQ.replace("NOT SUPPORTED", "SUPPORTED"), fx4.name, verify=False, draft=DRAFT); good = not ok; bad += not good; n_extra += 1
print(("PASS " if good else "FAIL ") + "serial 49: live handback with the verdict flipped is refused -> " + ("accepted" if ok else "refused"))
ok, why = lr.bind_ok("ReadMcpResourceTool", fx4.name, verify=False, draft=DRAFT); good = not ok; bad += not good; n_extra += 1
print(("PASS " if good else "FAIL ") + "serial 49: the app marker block alone does not bind -> " + ("accepted" if ok else "refused"))
# serial 49: hooks/ledger.py excerpt() keeps the first 700 and last 300 characters of a long output, so the recorded
# JSON is cut mid-string (live line 287 was 1,817 characters, cut at 700) and is never valid JSON.
LONG = REALQ + "\n\n" + "Row detail. " * 120
_hb2 = _j.dumps({"inlineHandback": {"content": [{"text": "<tools-used-before-summary>ReadMcpResourceTool</tools-used-before-summary>\n", "type": "text"}, {"text": LONG, "type": "text"}], "message": "Resumed agent."}})
_cut = _hb2[:700] + " [...%d chars...] " % (len(_hb2) - 1000) + _hb2[-300:]
fx5 = tempfile.NamedTemporaryFile("w", suffix=".log", delete=False)
fx5.write("1\t2026-12-03 10:19:00 PST\tAgent\tid=toolu_f\tin=000000000000\tcmd=model=sonnet prompt=Work in %s. The report file is draft.md there. DRAFT-SHA256: %s\tout=" % (d, SHA4) + esc("Async agent launched successfully.\n{\"agentId\": \"a4c4d2f0d95528f59\"}") + "\tmac=0123456789abcdef\n")
fx5.write("2\t2026-12-03 10:20:44 PST\tSendMessage\tid=toolu_g\tin=6713a0b407c4\tcmd=to=a4c4d2f0d95528f59 message=Repeat your final answer verbatim\tout=" + esc(_cut) + "\tmac=0123456789abcdef\n")
fx5.close()
ok, why = lr.bind_ok(LONG, fx5.name, verify=False, draft=DRAFT); good = ok; bad += not good; n_extra += 1
print(("PASS " if good else "FAIL ") + "serial 49: live handback cut by the ledger's 700+300 excerpt still binds -> " + ("accepted" if ok else "refused: " + why[:90]))
os.unlink(fx5.name)
os.unlink(fx4.name)
os.unlink(fx.name)
print("recordbind_selftest: %d of %d pass" % (len(CASES) + len(DCASES) + n_extra - bad, len(CASES) + len(DCASES) + n_extra))
sys.exit(1 if bad else 0)
