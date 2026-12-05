#!/usr/bin/env python3
"""refusallog.py - imc-reply-gate core serial 58 (O18, OI-1062): a call refused by one of the gate's own PreToolUse
hooks leaves an evidence.log line.

WHY. Claude Code 2.1.337 sends PermissionDenied only for auto-mode classifier refusals (decisionReason.classifier
"auto-mode"); a hook refusal (decisionReason.type "hook") fires neither PermissionDenied nor PostToolUseFailure. So
until serial 58 the gate's own refusals - a missing pre-action stamp, the ledger guard, the delete guard, the agent
guard - left no line, measured 2026-12-04 in O18 session 0613211b (no line for the 22:15:15 PST stamp refusal).

HOW. Each refusing hook's entry point runs its main function through run(name, fn). run() buffers stdin so the hook
still reads it, copies everything the hook writes to stderr, and, when the hook ends with exit code 2 on a PreToolUse
payload, appends one ledger line through ledger.append: the tool and tool_use_id from the payload, and out= opening
"PreToolUseRefused (<hook name>): " with the first 2000 characters of the refusal text. It never changes the hook's
exit code or output, and any failure of its own is swallowed, so a logging fault cannot block or unblock a call.

    python3 refusallog.py --selftest
"""
import io, json, os, sys

MAX_TEXT = 2000


class _Tee(io.TextIOBase):
    def __init__(self, real):
        self.real, self.buf = real, io.StringIO()

    def write(self, s):
        try:
            self.buf.write(s)
        except Exception:
            pass
        return self.real.write(s)

    def flush(self):
        try:
            self.real.flush()
        except Exception:
            pass


def _record(name, raw, text):
    try:
        d = json.loads(raw) if raw.strip() else {}
        if not isinstance(d, dict) or d.get("hook_event_name") not in ("PreToolUse", None) or not d.get("tool_name"):
            return
        if d.get("hook_event_name") is None and "tool_response" in d:
            return
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import ledger
        msg = " ".join((text or "").split())[:MAX_TEXT] or "(no refusal text)"
        ledger.append(d.get("session_id") or os.environ.get("CLAUDE_SESSION_ID") or "", d.get("tool_name", ""),
                      d.get("tool_input"), "PreToolUseRefused (%s): %s" % (name, msg), d.get("tool_use_id", ""))
    except Exception:
        pass


def run(name, fn):
    """Run a hook's main function; log a PreToolUse refusal (exit 2) to the ledger. Returns or re-raises as fn did."""
    # review of serial 58 (a44ad9ab): a --selftest run, or a terminal stdin, is not a hook call; reading stdin there
    # blocked agentguard, intakeguard, editlogguard and guardguard --selftest on an open pipe. Run them untouched.
    try:
        if "--selftest" in sys.argv[1:] or sys.stdin.isatty():
            return fn()
    except SystemExit:
        raise
    except Exception:
        pass
    try:
        raw = sys.stdin.read()
    except Exception:
        raw = ""
    old_in, old_err = sys.stdin, sys.stderr
    sys.stdin = io.StringIO(raw)
    tee = _Tee(old_err)
    sys.stderr = tee
    code = 0
    try:
        code = fn()
        return code
    except SystemExit as e:
        code = e.code if isinstance(e.code, int) else (0 if e.code is None else 1)
        raise
    finally:
        sys.stdin, sys.stderr = old_in, old_err
        if code == 2:
            _record(name, raw, tee.buf.getvalue())


def selftest():
    import tempfile
    os.environ["IMC_EVIDENCE_DIR"] = tempfile.mkdtemp()
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import importlib, ledger
    ledger.DIR = os.environ["IMC_EVIDENCE_DIR"]
    res = []

    def t(label, got, want):
        res.append(got == want)
        print(("  ok    " if got == want else "  BAD   ") + label + ("" if got == want else "  got %r want %r" % (got, want)))

    def drive(payload, fn, name="testguard"):
        old, old_argv = sys.stdin, sys.argv
        sys.stdin = io.StringIO(json.dumps(payload))
        sys.argv = ["hook"]  # a hook call, not this selftest's own --selftest argv
        rc = None
        try:
            rc = run(name, fn)
        except SystemExit as e:
            rc = ("exit", e.code)
        finally:
            sys.stdin, sys.argv = old, old_argv
        lp = ledger.path(payload.get("session_id", ""))
        lines = open(lp).read().splitlines() if os.path.exists(lp) else []
        return rc, lines

    def refuse():
        json.load(sys.stdin)
        print("imc-reply-gate TEST: refused because no stamp", file=sys.stderr)
        return 2

    def refuse_exit():
        json.load(sys.stdin)
        sys.stderr.write("imc-reply-gate TEST: blocked via sys.exit\n")
        sys.exit(2)

    def allow():
        json.load(sys.stdin)
        return 0

    p = {"session_id": "rl-1", "hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": "ls"}, "tool_use_id": "toolu_R1"}
    rc, lines = drive(p, refuse, "preaction")
    t("a refusing hook keeps its exit code 2", rc, 2)
    t("a refusal writes one ledger line", len(lines), 1)
    t("the line names the tool", lines[0].split("\t")[2] if lines else None, "Bash")
    t("the line names the hook and the refusal text", bool(lines) and "out=PreToolUseRefused (preaction): imc-reply-gate TEST: refused because no stamp" in lines[0], True)
    rc, lines = drive(dict(p, session_id="rl-2", tool_use_id="toolu_R2"), refuse_exit, "gate")
    t("a sys.exit(2) refusal is still raised", rc, ("exit", 2))
    t("a sys.exit(2) refusal writes a line", bool(lines) and "PreToolUseRefused (gate): imc-reply-gate TEST: blocked via sys.exit" in lines[-1], True)
    rc, lines = drive(dict(p, session_id="rl-3"), allow)
    t("an allowed call writes no line", (rc, lines), (0, []))
    rc, lines = drive({"session_id": "rl-4", "hook_event_name": "Stop"}, refuse)
    t("a non-PreToolUse exit 2 writes no line", lines, [])
    sys.argv, _sa = ["hook", "--selftest"], sys.argv
    old_in = sys.stdin
    sys.stdin = io.StringIO("")
    try:
        rcs = run("testguard", lambda: 0)
    finally:
        sys.argv, sys.stdin = _sa, old_in
    t("review a44ad9ab: a --selftest run skips stdin buffering and returns as is", rcs, 0)
    t("the refusal ledger verifies clean", ledger.verify(ledger.path("rl-1"))[1], [])
    print("ALL CONTROLS PASSED" if all(res) else "A CONTROL FAILED")
    return all(res)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(0 if selftest() else 1)
    print(__doc__)
    sys.exit(1)
