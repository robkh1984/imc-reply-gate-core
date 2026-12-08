#!/usr/bin/env python3
"""OI-1034 control (core serial 61): a demotion-log line carries the session id even when the shell sets neither
CLAUDE_CODE_SESSION_ID nor CLAUDE_SESSION_ID (a Desktop Commander shell on the Mac). Serial 60 wrote '-' for those lines."""
import os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
SID = "0a1b2c3d-1111-4222-8333-444455556666"
ok = bad = 0
def chk(name, cond):
    global ok, bad
    print(("ok   " if cond else "FAIL ") + name); ok += bool(cond); bad += (not cond)

def run(home, env_extra=None, call="sixcol._log_demoted([('NOT-RUN-CLAIM', 'm')])"):
    env = {k: v for k, v in os.environ.items() if k not in ("CLAUDE_CODE_SESSION_ID", "CLAUDE_SESSION_ID", "REPLY_GATE_TRANSCRIPT")}
    env["HOME"] = home
    env.update(env_extra or {})
    # check=False (finding 16): a call the tree does not support (serial 60 has no session_id argument) must show up as a wrong
    # result below, not as a CalledProcessError that hides which control failed.
    subprocess.run([sys.executable, "-I", "-c", "import sys; sys.path.insert(0, %r); import sixcol; %s" % (HERE, call)],
                   env=env, check=False, capture_output=True)
    f = os.path.join(home, ".claude", "imc-reply-gate-demoted.tsv")
    return open(f).read().splitlines()[-1].split("\t") if os.path.exists(f) else []

def home_with_transcript(sid=SID):
    h = tempfile.mkdtemp()
    d = os.path.join(h, ".claude", "projects", "-home-user-work"); os.makedirs(d)
    open(os.path.join(d, sid + ".jsonl"), "w").write("{}\n")
    return h

row = run(home_with_transcript())
chk("no session env vars, transcript present: the log line carries the transcript's session id", len(row) > 2 and row[1] == SID)
def _col(r): return r[1] if len(r) > 1 else None
chk("no session env vars and no transcript: '-' (nothing to name)", _col(run(tempfile.mkdtemp())) == "-")
chk("CLAUDE_CODE_SESSION_ID still wins over the transcript", _col(run(home_with_transcript(), {"CLAUDE_CODE_SESSION_ID": "envid"})) == "envid")
chk("a session id passed by the caller (hook payload) wins", _col(run(home_with_transcript(), None, "sixcol._log_demoted([('X','m')], session_id='payload-id')")) == "payload-id")
# review finding 15: with several sessions' transcripts on disk, the newest one is a guess, not this session
import re
def home_two(newer_sid="ffffffff-9999-4999-8999-999999999999"):
    h = home_with_transcript()
    d = os.path.join(h, ".claude", "projects", "-home-user-other"); os.makedirs(d)
    p = os.path.join(d, newer_sid + ".jsonl"); open(p, "w").write("{}\n")
    os.utime(p, (4102444800, 4102444800))     # newest by far: another session's
    return h, newer_sid
h2, other = home_two()
guess = _col(run(h2))
chk("two sessions' transcripts, cwd bound to neither: the id is labelled inferred ('tx:<uuid>')", guess == "tx:" + other)
chk("two sessions' transcripts: the line is never filed under the bare id of another session", guess != other)
h3, _ = home_two()
bound = os.path.join(h3, "work", "proj"); os.makedirs(bound)
bd = os.path.join(h3, ".claude", "projects", re.sub(r"[^A-Za-z0-9]", "-", os.path.realpath(bound))); os.makedirs(bd)
open(os.path.join(bd, SID + ".jsonl"), "w").write("{}\n")
_env = {k: v for k, v in os.environ.items() if k not in ("CLAUDE_CODE_SESSION_ID", "CLAUDE_SESSION_ID", "REPLY_GATE_TRANSCRIPT")}; _env["HOME"] = h3
subprocess.run([sys.executable, "-I", "-c", "import sys; sys.path.insert(0, %r); import sixcol; sixcol._log_demoted([('X','m')])" % HERE], env=_env, cwd=bound, check=True, capture_output=True)
_f = os.path.join(h3, ".claude", "imc-reply-gate-demoted.tsv")
chk("two sessions' transcripts, cwd bound to one project folder: that project's session id, bare, not the newer foreign one",
    os.path.exists(_f) and open(_f).read().splitlines()[-1].split("\t")[1] == SID)
# review round 2 N12: two concurrent sessions in the SAME project folder: the newest transcript may be the sibling's
def _bound_run(extra_old_age):
    h = tempfile.mkdtemp()
    w = os.path.join(h, "work", "repo"); os.makedirs(w)
    d = os.path.join(h, ".claude", "projects", re.sub(r"[^A-Za-z0-9]", "-", os.path.realpath(w))); os.makedirs(d)
    mine_p = os.path.join(d, "mine-older.jsonl"); sib_p = os.path.join(d, "sibling-newer.jsonl")
    import time as _t
    open(mine_p, "w").write("{}\n"); open(sib_p, "w").write("{}\n")
    os.utime(mine_p, (_t.time() - extra_old_age, _t.time() - extra_old_age)); os.utime(sib_p, (_t.time(), _t.time()))
    e = {k: v for k, v in os.environ.items() if k not in ("CLAUDE_CODE_SESSION_ID", "CLAUDE_SESSION_ID", "REPLY_GATE_TRANSCRIPT")}; e["HOME"] = h
    subprocess.run([sys.executable, "-I", "-c", "import sys; sys.path.insert(0, %r); import sixcol; sixcol._log_demoted([('X','m')])" % HERE], env=e, cwd=w, check=False, capture_output=True)
    f = os.path.join(h, ".claude", "imc-reply-gate-demoted.tsv")
    return open(f).read().splitlines()[-1].split("\t")[1] if os.path.exists(f) else None
chk("N12 two transcripts modified within 24 hours in the cwd's own project folder: the id is labelled 'tx:' (a sibling may be newer)",
    (_bound_run(100) or "").startswith("tx:"))
chk("N12 CONTROL one recent transcript and one older than 24 hours in the project folder: the newest is filed bare", _bound_run(200000) == "sibling-newer")
print("OI-1034 SELFTEST %d of %d" % (ok, ok + bad)); sys.exit(1 if bad else 0)
