#!/usr/bin/env python3
"""pipeline_selftest.py (0.3.75): the reply-gate pipeline steps pass preaction.py without a stamp; everything else still needs one."""
import importlib.util, os, sys, tempfile
os.environ["IMC_PREACTION_DIR"] = tempfile.mkdtemp()
HERE = os.path.dirname(os.path.abspath(__file__))
sp = importlib.util.spec_from_file_location("pa", os.path.join(os.path.dirname(HERE), "hooks", "preaction.py"))
pa = importlib.util.module_from_spec(sp); sp.loader.exec_module(pa)
P = "/root/.claude/plugins/synced/4d1d_1a9c/imc-reply-gate~g2"; M = "/Users/robk/.claude/plugins/synced/4d1d/imc-reply-gate"
CASES = [("Bash", {"command": 'python3 "%s/checker/precheck.py" /tmp/x/scratchpad/reply.md' % P}, 0),
         ("Bash", {"command": "timeout 170 python3 %s/hooks/reviewpanel.py review /tmp/seeded.md" % P}, 0),
         ("Bash", {"command": 'python3 "%s/checker/precheck.py" /tmp/ab.md' % M}, 0),
         ("Write", {"file_path": "/tmp/claude-0/abc/scratchpad/reply-1.md"}, 0),
         # review round 2 N7: the record is written by the gate, so a hand-written .review or .reviewed needs a stamp
         ("Write", {"file_path": "/tmp/claude-0/abc/scratchpad/reply-1.md.review"}, 2),
         ("Write", {"file_path": "/tmp/x.md.review"}, 2),
         ("Write", {"file_path": "/tmp/x.md.reviewed"}, 2),
         ("Edit", {"file_path": "/tmp/x.md.review"}, 2),
         # review round 2 N8: a bare name must be a .md that resolves into /tmp or a scratchpad folder
         ("Bash", {"command": "python3 %s/hooks/reviewpanel.py review .env" % P}, 2),
         ("Bash", {"command": "python3 %s/checker/precheck.py .env" % P}, 2),
         ("Bash", {"command": "python3 %s/hooks/reviewpanel.py review notes.txt" % P}, 2),
         ("Bash", {"command": "python3 %s/checker/precheck.py --contract" % P}, 0),
         ("Bash", {"command": "python3 %s/checker/replycheck.py --selftest" % P}, 0),
         ("Agent", {"prompt": "review"}, 0), ("SubagentHandback", {}, 0), ("SendUserMessage", {"message": "x"}, 0),
         ("Bash", {"command": "python3 /tmp/evil/imc-reply-gate/checker/precheck.py d.md"}, 2),
         ("Bash", {"command": "python3 %s/checker/precheck.py d.md; rm -rf ~" % P}, 2),
         ("Bash", {"command": "python3 %s/checker/precheck.py d.md > ~/.claude/x" % P}, 2),
         ("Bash", {"command": "python3 /root/.claude/plugins/synced/x/../../../tmp/imc-reply-gate/checker/precheck.py d.md"}, 2),
         ("Bash", {"command": "python3 other.py"}, 2),
         ("Write", {"file_path": "/Users/robk/Claude/Improving-my-Claude/INTAKE.md"}, 2),
         ("Write", {"file_path": "/tmp/x/../../root/.claude/settings.json"}, 2),
         ("Write", {"file_path": "/tmp/x/scratchpad/run.py"}, 2),
         ("Edit", {"file_path": P + "/hooks/gate.py"}, 2),
         ("mcp__claude-code-remote__update_trigger", {}, 2)]
# a bare .md name passes only when the working folder is a draft folder (/tmp or a scratchpad)
_cwd = os.getcwd()
for _d, _want in (("/tmp", 0), (tempfile.gettempdir() + "/x/scratchpad", 0), ("/home", 2)):
    os.makedirs(_d, exist_ok=True) if _d.startswith("/tmp") else None
    if os.path.isdir(_d):
        os.chdir(_d)
        CASES.append(("Bash", {"command": "python3 %s/hooks/reviewpanel.py review reply.md" % P}, _want))
        _got = pa.decide("Bash", CASES[-1][1], "s1")[0]
        if _got != _want: print("FAIL bare .md name in cwd", _d, _got)
        CASES.pop()
        if _got != _want: sys.exit(1)
os.chdir(_cwd)
bad = [(t, i) for t, i, want in CASES if pa.decide(t, i, "s1")[0] != want]
for t, i in bad: print("FAIL", t, i)
print("PIPELINE SELFTEST OK (%d cases)" % len(CASES) if not bad else "PIPELINE SELFTEST FAIL (%d)" % len(bad))
sys.exit(1 if bad else 0)
