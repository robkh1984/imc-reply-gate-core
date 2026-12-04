#!/usr/bin/env python3
"""deleteguard.py - imc-reply-gate serial 51 (O15, OI-0990): no Claude tool call deletes a file in Rob's folders.

Rob's field, HOW TO WORK: "You delete no files and no sessions; mark them "[DELETE] " or "[ARCHIVE] " and I delete."
O12 broke it: Claude ran rm on a file under ~/Claude/instructions-backup through Desktop Commander, and no check
refused it, because the core's PreToolUse guards covered INTAKE writes and backup clobbers, not deletes (OI-0990).

THE CHECK runs from preaction.py's every-tool PreToolUse hook (matcher .*), before the stamp test, so a stamp does not
authorise a delete. It refuses, with exit 2:
  - a shell call (Bash, device_bash, Desktop Commander start_process / interact_with_process, osascript) whose command
    deletes - rm, rmdir, unlink, srm, shred, trash, git rm, git clean, find -delete, find -exec rm, xargs rm, python
    os.remove / os.unlink / os.rmdir / shutil.rmtree / Path.unlink / send2trash, a Finder 'delete' - or moves a file
    into a Trash folder, when the same command segment names a PROTECTED path, or the command first cd's into one, or
    the call's own cwd is one and the target is relative;
  - a move tool (Desktop Commander / Filesystem move_file) whose source is protected and whose destination is a Trash;
  - the Google Drive connector's trash_file, and Composio GOOGLEDRIVE delete or trash actions: their input names a file
    id, not a path, so the hook cannot tell an AI-folder file from any other, and the field's rule covers every file.
PROTECTED: ~/Claude (also $HOME/Claude, /Users/<name>/Claude, and device_bash's ~/mnt/Claude), and My Drive/AI
(the Google Drive for desktop path, and device_bash's ~/mnt/AI).
Serial 52 (O15 independent review of serial 51): also unwraps bash/sh/zsh -c and eval, ( ) and { } groups,
if/then bodies, $( ) and backticks, follows cd and pushd chains (cd ~ && rm -rf Claude), expands NAME=value variables,
reads heredoc bodies fed to a shell or an interpreter (a cat or tee heredoc body is data and is not judged), and adds
rsync --delete, perl/ruby/node deletes, mv into /dev/null, and case-insensitive paths. Known limits: xargs rm reading its
list from a file, truncation ('> file', truncate) and a path built at run time are not seen.
Allowed: deletes elsewhere (rm /tmp/x, the cloud container's /home/claude), renames to "[DELETE] <name>", reads that
merely mention rm. When deletion is genuinely needed, Claude renames the file with the "[DELETE] " prefix and Rob deletes.

    python3 deleteguard.py --selftest            controls; exit 0 all pass
    python3 deleteguard.py --wiring PREACTION    replays a stamped 'rm ~/Claude/x' through that preaction.py hook;
                                                 prints REFUSED rc=2 or ALLOWED rc=0
"""
import json, os, re, shlex, subprocess, sys, tempfile

PROT = re.compile(
    r"(?:(?:~|\$HOME|\$\{HOME\}|/Users/[^/\s\"']+)/Claude(?=/|$|[\s\"';)&|}])"
    r"|(?:^|[\s\"'=(])(?:(?:~|\$HOME|\$\{HOME\}|/[^\s\"']*)/)?mnt/(?:Claude|AI)(?=/|$|[\s\"';)&|}])"
    r"|My(?:\\ |\s|%20)+Drive/AI(?=/|$|[\s\"';)&|}]))", re.I)   # serial 52: macOS paths are case-insensitive
TRASH = re.compile(r"(?:/\.Trash(?:es)?(?=/|$|[\s\"'])|/Trash(?=/|$|[\s\"'])|\.Trash\b|(?:^|\s)/dev/null\s*$)")
DEL_PROGS = {"rm", "rmdir", "unlink", "srm", "shred", "trash", "gio"}
PY_DEL = re.compile(r"os\.(remove|unlink|rmdir|removedirs)\s*\(|shutil\.rmtree\s*\(|\.unlink\s*\(|\.rmdir\s*\(|send2trash")
OTHER_DEL = re.compile(r"\bunlink\b|File\.delete|FileUtils\.(rm|remove)|unlinkSync|rmSync|rmdirSync|fs\.(rm|unlink|rmdir)\b|\brmtree\b|remove_tree")
SHELL_TOOLS = re.compile(r"^(Bash|mcp__remote-devices__device_bash|mcp__remote-devices__Control_your_Mac__osascript|"
                         r"mcp__remote-devices__(Desktop_Commander|plugin_desktop-commander_desktop-commander)__(start_process|interact_with_process))$")
MOVE_TOOLS = re.compile(r"^mcp__remote-devices__(Desktop_Commander|plugin_desktop-commander_desktop-commander|Filesystem)__move_file$")
DRIVE_TRASH = re.compile(r"^mcp__Google_Drive__trash_file$")
COMPOSIO_DEL = re.compile(r"GOOGLEDRIVE_[A-Z_]*(TRASH|DELETE)[A-Z_]*")
PREFIXES = {"sudo", "env", "command", "nohup", "time", "xargs", "exec", "nice", "then", "do", "else", "if", "while",
            "until", "!", "{", "(", "builtin"}
SHELLS = {"bash", "sh", "zsh", "dash", "ksh"}
HEREDOC = re.compile(r"<<-?\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1")


def _split(cmd):
    """Split a command on ; && || | & ( ) ` $( and newlines, outside quotes."""
    out, cur, q, i = [], [], None, 0
    while i < len(cmd):
        c = cmd[i]
        if q:
            if c == "\\" and q == '"' and i + 1 < len(cmd):
                cur.append(cmd[i:i + 2]); i += 2; continue
            if c == q:
                q = None
            cur.append(c); i += 1; continue
        if c in "'\"":
            q = c; cur.append(c); i += 1; continue
        if c == "\\" and i + 1 < len(cmd):
            cur.append(cmd[i:i + 2]); i += 2; continue
        if cmd[i:i + 2] in ("&&", "||", "$("):
            out.append("".join(cur)); cur = []; i += 2; continue
        if c in ";|\n&()`":
            out.append("".join(cur)); cur = []; i += 1; continue
        cur.append(c); i += 1
    out.append("".join(cur))
    return out


def _cmd_text(tool, t):
    for k in ("command", "input", "script"):
        v = t.get(k)
        if isinstance(v, str) and v:
            return v
    return ""


def _tokens(seg):
    try:
        return shlex.split(seg, posix=True)
    except ValueError:
        return seg.split()


def _verb(tokens):
    i = 0
    while i < len(tokens) and (tokens[i] in PREFIXES or tokens[i].startswith("-") and i > 0 and tokens[i - 1] in ("xargs", "sudo", "env")
                               or re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", tokens[i])):
        i += 1
    return (os.path.basename(tokens[i].lstrip("({")) if i < len(tokens) else ""), tokens[i + 1:]


def _heredocs(cmd):
    """-> (command with heredoc bodies removed, [(feeding program, body)])."""
    lines = cmd.split("\n")
    out, bodies, i = [], [], 0
    while i < len(lines):
        ln = lines[i]
        out.append(ln)
        m = HEREDOC.search(ln)
        i += 1
        if m:
            delim, body = m.group(2), []
            while i < len(lines) and lines[i].strip() != delim:
                body.append(lines[i]); i += 1
            i += 1
            head = _tokens(_split(ln.split("<<")[0])[-1])
            prog = _verb(head)[0] if head else ""
            bodies.append((prog, "\n".join(body)))
    return "\n".join(out), bodies


def _deletes(seg, tokens):
    """Return a short reason if this one command segment deletes or trashes something, else ''."""
    verb, rest = _verb(tokens)
    if verb in DEL_PROGS and not (verb == "gio" and (not rest or rest[0] not in ("remove", "trash"))):
        return verb
    if verb == "git":
        r = list(rest)
        while r and r[0].startswith("-"):
            r = r[2:] if r[0] in ("-C", "-c", "--git-dir", "--work-tree") else r[1:]
        if r and r[0] in ("rm", "clean") and "--cached" not in r:
            return "git " + r[0]
    if verb == "find" and ("-delete" in rest or re.search(r"-exec(dir)?\s+(\S*/)?(rm|rmdir|unlink)\b", seg)):
        return "find -delete"
    if re.search(r"\bxargs\b[^|;&]*\b(rm|rmdir|unlink)\b", seg):
        return "xargs rm"
    if verb == "rsync" and re.search(r"--delete|--remove-source-files", seg):
        return "rsync --delete"
    if verb in ("mv", "ditto", "rsync") and TRASH.search(seg):
        return "move to Trash"
    if verb.startswith("python") and PY_DEL.search(seg):
        return "python delete"
    if verb in ("perl", "ruby", "node", "deno", "bun", "php") and OTHER_DEL.search(seg):
        return verb + " delete"
    if verb == "osascript" and re.search(r"\bdelete\b|\bmove\b[^\n]*\btrash\b", seg, re.I):
        return "Finder delete"
    return ""


REDIR = re.compile(r"^\d*(>>?|<)&?")


def _drop_redirects(args):
    """OI-1027 (O15 2026-12-04): a shell redirect is not a delete target. 'rm -f /tmp/a 2>/dev/null' was refused as rm on
    '<cwd>/2>/dev/null'. Drop a redirect token ('2>/dev/null', '>>log', '2>&1') and, for a bare redirect ('>', '2>'),
    the word after it. A protected path named anywhere in the segment is still refused by the PROT search above."""
    out, skip = [], False
    for a in args:
        if skip:
            skip = False; continue
        m = REDIR.match(a)
        if m:
            if m.end() == len(a):
                skip = True
            continue
        out.append(a)
    return out


def _resolve(cwd, target):
    """A best-effort spelling of target relative to cwd, for the PROT test."""
    target = target.strip("\"'")
    if not cwd or target.startswith(("/", "~", "$")):
        return target
    return cwd.rstrip("/") + "/" + target


def _scan(cmd, cwd, depth=0):
    """-> (reason, where) for the first deleting segment that touches a protected path, else ('', '')."""
    if depth > 4:
        return "", ""
    text, bodies = _heredocs(cmd)
    for prog, body in bodies:
        if prog in SHELLS:
            r = _scan(body, cwd, depth + 1)
            if r[0]:
                return r
        elif prog.startswith("python") or prog in ("perl", "ruby", "node"):
            for ln in body.split("\n"):
                if (PY_DEL.search(ln) or OTHER_DEL.search(ln)) and PROT.search(" " + ln):
                    return prog + " delete", PROT.search(" " + ln).group(0).strip(" \"'=(")
        # cat, tee and other programs: the body is data, not a command
    env = {}
    for seg in _split(text):
        seg = seg.strip().strip("{}").strip()
        if not seg:
            continue
        toks = [x for x in (y.strip("(){}") for y in _tokens(seg)) if x]
        if len(toks) == 1:
            m = re.match(r"^([A-Za-z_][A-Za-z0-9_]*)=(.*)$", toks[0])
            if m:   # X=~/Claude; rm $X/x
                env[m.group(1)] = m.group(2)
                continue
        if env:
            seg = re.sub(r"\$\{?([A-Za-z_][A-Za-z0-9_]*)\}?", lambda m: env.get(m.group(1), m.group(0)), seg)
            toks = [x for x in (y.strip("(){}") for y in _tokens(seg)) if x]
        verb, rest = _verb(toks)
        if verb in ("cd", "pushd"):
            tgt = rest[0] if rest else "~"
            if tgt in ("~", "$HOME"):
                cwd = "~"
            elif tgt.startswith(("/", "~", "$")) or cwd:
                cwd = _resolve(cwd, tgt)
            else:
                cwd = None
            continue
        if verb in SHELLS or verb == "eval":
            inner = " ".join(rest) if verb == "eval" else None
            if verb in SHELLS:
                for j, a in enumerate(rest):
                    if a.startswith("-") and "c" in a[1:] and j + 1 < len(rest):
                        inner = rest[j + 1]; break
            if inner:
                r = _scan(inner, cwd, depth + 1)
                if r[0]:
                    return r
            continue
        why = _deletes(seg, toks)
        if not why:
            continue
        m = PROT.search(" " + seg)
        if not m and "xargs" in toks[:3]:
            m = PROT.search(" " + text)   # 'ls ~/Claude/x | xargs rm': the path is in the pipe's first half
        if m:
            return why, m.group(0).strip(" \"'=(")
        for tg in [x for x in _drop_redirects(rest) if not x.startswith("-")]:
            full = _resolve(cwd, tg)
            if PROT.search(" " + full):
                return why, full
        if verb == "git" and cwd and PROT.search(" " + cwd) and not re.search(r"-C\s", seg):
            return why, cwd
    return "", ""


def check(tool, tinput, cwd=None):
    """(0, '') to allow; (2, message) to refuse."""
    t = tinput if isinstance(tinput, dict) else {}
    tool = tool or ""
    if DRIVE_TRASH.match(tool):
        return 2, _msg(tool, "Google Drive trash_file", "file id " + str(t.get("fileId") or t.get("file_id") or "?"))
    if tool.startswith("mcp__Composio") and COMPOSIO_DEL.search(json.dumps(t)):
        return 2, _msg(tool, "Composio Google Drive delete or trash", COMPOSIO_DEL.search(json.dumps(t)).group(0))
    if MOVE_TOOLS.match(tool):
        src = str(t.get("source") or t.get("src") or "")
        dst = str(t.get("destination") or t.get("dest") or "")
        if PROT.search(" " + src) and TRASH.search(dst):
            return 2, _msg(tool, "move to Trash", src)
        return 0, ""
    if not SHELL_TOOLS.match(tool):
        return 0, ""
    cmd = _cmd_text(tool, t)
    if not cmd:
        return 0, ""
    if tool.endswith("osascript"):
        if PROT.search(" " + cmd) and re.search(r"\bdelete\b|\bmove\b[^\n]*\btrash\b", cmd, re.I):
            return 2, _msg(tool, "Finder delete", PROT.search(" " + cmd).group(0).strip(" \"'=("))
        return 0, ""
    why, where = _scan(cmd, str(cwd) if cwd else None)
    if why:
        return 2, _msg(tool, why, where)
    return 0, ""


def _msg(tool, why, where):
    return ("imc-reply-gate DELETEGUARD (OI-0990): %s refused - %s on %s. Rob's field: 'You delete no files and no sessions; "
            "mark them \"[DELETE] \" or \"[ARCHIVE] \" and I delete.' Rename the file with the \"[DELETE] \" prefix instead "
            "(mv 'x' '[DELETE] x'), and tell Rob. A stamp does not authorise a delete." % (tool, why, where))


def wiring(preaction):
    """Replay a stamped Desktop Commander 'rm ~/Claude/x' through the given preaction.py hook. Returns its exit code."""
    d = tempfile.mkdtemp()
    env = dict(os.environ, IMC_PREACTION_DIR=d, IMC_RELEASE_LOCK_FILE=os.path.join(d, "no-lock"), CLAUDE_SESSION_ID="dg-wiring")
    env.pop("IMC_PREACTION", None)
    s = subprocess.run([sys.executable, preaction, "stamp", "--action", "replay a delete for the guard control",
                        "--objective", "O15 OI-0990 wiring control", "--cause", "no defect: a selftest replay",
                        "--session", "dg-wiring"], env=env, capture_output=True, text=True, timeout=30)
    if s.returncode:
        print("  stamp failed: " + (s.stdout + s.stderr)[:200])
        return -1
    payload = {"session_id": "dg-wiring", "cwd": "/", "tool_name": "mcp__remote-devices__Desktop_Commander__start_process",
               "tool_input": {"command": "rm ~/Claude/instructions-backup/x.md", "timeout_ms": 1000}}
    r = subprocess.run([sys.executable, preaction, "hook"], input=json.dumps(payload), env=env,
                       capture_output=True, text=True, timeout=30)
    return r.returncode


def selftest():
    res = []
    def t(name, got, want):
        res.append(got == want); print(("  ok    " if got == want else "  BAD   ") + name + ("" if got == want else "  got %r want %r" % (got, want)))
    DC = "mcp__remote-devices__Desktop_Commander__start_process"
    DB = "mcp__remote-devices__device_bash"
    rc = lambda tool, cmd, cwd=None: check(tool, {"command": cmd}, cwd)[0]
    t("REFUSE rm ~/Claude/x from Desktop Commander start_process", rc(DC, "rm ~/Claude/x"), 2)
    t("REFUSE find ~/Claude -delete from Desktop Commander start_process", rc(DC, "find ~/Claude -name '*.tmp' -delete"), 2)
    t("REFUSE the O12 command (rm on an instructions-backup file)", rc(DC, "rm /Users/robk/Claude/instructions-backup/task-prompts-2026-12-03/task-prompt-trig_015Tz6rr3i4ndWeB8kub7QRm-oi0983.md"), 2)
    t("REFUSE rm -f with a quoted $HOME path", rc("Bash", 'rm -f "$HOME/Claude/a b.md"'), 2)
    t("REFUSE rmdir under ~/Claude", rc(DC, "rmdir ~/Claude/Improving-my-Claude/tmp/o15"), 2)
    t("REFUSE unlink under ~/Claude", rc(DC, "unlink ~/Claude/x"), 2)
    t("REFUSE cd into ~/Claude then a relative rm", rc(DC, "cd ~/Claude/Improving-my-Claude && rm old.tmp"), 2)
    t("REFUSE a relative rm when the call's cwd is ~/Claude", rc("Bash", "rm old.tmp", "/Users/robk/Claude/Improving-my-Claude"), 2)
    t("REFUSE find -exec rm under ~/Claude", rc(DC, "find ~/Claude/tmp -type f -exec rm {} +"), 2)
    t("REFUSE xargs rm on a ~/Claude listing", rc(DC, "ls ~/Claude/tmp/*.md | xargs rm"), 2)
    t("REFUSE python os.remove on a ~/Claude file", rc(DC, "python3 -c \"import os; os.remove('/Users/robk/Claude/x')\""), 2)
    t("REFUSE mv a ~/Claude file into ~/.Trash", rc(DC, "mv ~/Claude/x ~/.Trash/"), 2)
    t("REFUSE git rm inside ~/Claude", rc(DC, "git -C ~/Claude/Improving-my-Claude/o4-routing/core rm README.md"), 2)
    t("REFUSE rm under My Drive/AI (Drive for desktop path)", rc(DC, "rm \"/Users/robk/Library/CloudStorage/GoogleDrive-x@gmail.com/My Drive/AI/Improving my Claude (Overall)/OPEN-ITEMS.tsv\""), 2)
    t("REFUSE rm with an escaped My\\ Drive/AI path", rc(DC, "rm ~/Library/CloudStorage/G/My\\ Drive/AI/x.md"), 2)
    t("REFUSE device_bash rm under ~/mnt/Claude", rc(DB, "rm $HOME/mnt/Claude/x"), 2)
    t("REFUSE device_bash rm under ~/mnt/AI", rc(DB, "rm -rf $HOME/mnt/AI/old"), 2)
    t("REFUSE Desktop Commander move_file into .Trash",
      check("mcp__remote-devices__Desktop_Commander__move_file", {"source": "/Users/robk/Claude/x", "destination": "/Users/robk/.Trash/x"})[0], 2)
    t("REFUSE Google Drive trash_file", check("mcp__Google_Drive__trash_file", {"fileId": "abc"})[0], 2)
    t("REFUSE Composio GOOGLEDRIVE_TRASH_FILE", check("mcp__Composio_for_u__COMPOSIO_MULTI_EXECUTE_TOOL", {"tools": [{"tool_slug": "GOOGLEDRIVE_TRASH_FILE"}]})[0], 2)
    t("REFUSE osascript Finder delete of a ~/Claude file",
      check("mcp__remote-devices__Control_your_Mac__osascript", {"script": 'tell application "Finder" to delete POSIX file "/Users/robk/Claude/x"'})[0], 2)
    # serial 52: the independent reviewer's bypasses of serial 51 (O15), each must now refuse
    t("REFUSE (52) bash -c wrapper", rc(DC, "bash -c 'rm ~/Claude/x'"), 2)
    t("REFUSE (52) bash -lc wrapper with rm -rf", rc("Bash", "bash -lc 'rm -rf ~/Claude/x'"), 2)
    t("REFUSE (52) eval wrapper", rc(DC, "eval 'rm ~/Claude/x'"), 2)
    t("REFUSE (52) device_bash sh -c wrapper", rc(DB, "sh -c 'rm $HOME/mnt/Claude/x'"), 2)
    t("REFUSE (52) subshell group", rc(DC, "(rm ~/Claude/x)"), 2)
    t("REFUSE (52) brace group", rc(DC, "{ rm ~/Claude/x; }"), 2)
    t("REFUSE (52) if/then body", rc(DC, "if true; then rm ~/Claude/x; fi"), 2)
    t("REFUSE (52) cd inside a subshell", rc(DC, "(cd ~/Claude && rm x)"), 2)
    t("REFUSE (52) cd ~ then rm -rf Claude", rc(DC, "cd ~ && rm -rf Claude"), 2)
    t("REFUSE (52) cd ~ then rm Claude/x", rc(DC, "cd ~ && rm Claude/x"), 2)
    t("REFUSE (52) two cds deep", rc(DC, "cd ~/Claude && cd sub && rm x"), 2)
    t("REFUSE (52) pushd", rc(DC, "pushd ~/Claude && rm x"), 2)
    t("REFUSE (52) a variable holding the path", rc(DC, "X=~/Claude; rm $X/x"), 2)
    t("REFUSE (52) rsync --delete into ~/Claude", rc(DC, "rsync -a --delete /tmp/e/ ~/Claude/"), 2)
    t("REFUSE (52) perl unlink", rc(DC, "perl -e 'unlink glob(\"/Users/robk/Claude/*\")'"), 2)
    t("REFUSE (52) node unlinkSync", rc(DC, "node -e \"require('fs').unlinkSync('/Users/robk/Claude/x')\""), 2)
    t("REFUSE (52) mv into /dev/null", rc(DC, "mv ~/Claude/x /dev/null"), 2)
    t("REFUSE (52) lower-case ~/claude (macOS is case-insensitive)", rc(DC, "rm ~/claude/x"), 2)
    t("REFUSE (52) command substitution", rc(DC, "echo $(rm ~/Claude/x)"), 2)
    t("REFUSE (52) a python heredoc that deletes", rc(DC, "python3 - <<'EOF'\nimport os\nos.remove('/Users/robk/Claude/x')\nEOF"), 2)
    t("REFUSE (52) a bash heredoc that deletes", rc(DC, "bash <<'EOF'\nrm ~/Claude/x\nEOF"), 2)
    t("ALLOW (52) a cat heredoc whose body only mentions a delete", rc("Bash", "cat > /tmp/f.txt <<'EOF'\nrm ~/Claude/x\nls ~/Claude | xargs rm\nEOF"), 0)
    t("ALLOW (52) a python heredoc that only prints text naming a delete", rc(DC, "python3 - <<'EOF'\nprint('ls ~/Claude | xargs rm')\nEOF"), 0)
    t("ALLOW (52) cd ~ then rm -rf a scratch folder elsewhere", rc(DC, "cd ~ && rm -rf Downloads/scratch"), 0)
    t("ALLOW (52) bash -c with a /tmp delete", rc(DC, "bash -c 'rm -rf /tmp/x'"), 0)
    t("ALLOW rm /tmp/x", rc(DC, "rm /tmp/x"), 0)
    t("ALLOW rm -rf in the cloud container (/home/claude)", rc("Bash", "rm -rf /home/claude/o15-scratch"), 0)
    t("ALLOW a read that mentions rm (grep rm ~/Claude/f)", rc(DC, "grep -n rm ~/Claude/Improving-my-Claude/INTAKE.md"), 0)
    t("ALLOW ls ~/Claude", rc(DC, "ls -la ~/Claude"), 0)
    t("ALLOW a rename to the [DELETE] prefix", rc(DC, "mv ~/Claude/a.md \"$HOME/Claude/[DELETE] a.md\""), 0)
    t("ALLOW rm of /tmp after cd into ~/Claude (absolute target)", rc(DC, "cd ~/Claude && rm /tmp/x"), 0)
    t("ALLOW Write and Edit", (check("Write", {"file_path": "/Users/robk/Claude/x", "content": "rm ~/Claude/y"})[0],
                                check("Edit", {"file_path": "/Users/robk/Claude/x"})[0]), (0, 0))
    t("ALLOW move_file within ~/Claude (not to a Trash)",
      check("mcp__remote-devices__Desktop_Commander__move_file", {"source": "/Users/robk/Claude/a", "destination": "/Users/robk/Claude/BACKUP/a"})[0], 0)
    t("ALLOW the cloud .claude folder (lower-case) is not protected", rc("Bash", "rm -rf /root/.claude/imc-preaction/x.json"), 0)
    t("ALLOW Claude-archive is a different folder from Claude", rc(DC, "rm ~/Claude-archive-test/x"), 0)
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "preaction.py")
    if os.path.exists(here):
        t("WIRING a stamped Desktop Commander 'rm ~/Claude/x' is refused by this core's preaction.py hook", wiring(here), 2)
    else:
        t("WIRING preaction.py beside this file", os.path.exists(here), True)
    # serial 53, OI-1027 (O15 2026-12-04): a redirect is not a delete target; protected refusals must hold
    t("ALLOW (53) the O15 /tmp rm with 2>/dev/null", rc(DC, "rm -f /tmp/o15_sr1.tsv /tmp/o15_sr2.tsv /tmp/o15_sr3.tsv 2>/dev/null", "~/Claude/Improving-my-Claude"), 0)
    t("ALLOW (53) a /tmp rm with a bare 2> /dev/null", rc(DC, "rm -f /tmp/a 2> /dev/null", "~/Claude/Improving-my-Claude"), 0)
    t("ALLOW (53) a /tmp rm with 2>&1", rc(DC, "rm -f /tmp/a 2>&1", "~/Claude/Improving-my-Claude"), 0)
    t("REFUSE (53) a protected rm with 2>/dev/null", rc(DC, "rm ~/Claude/Improving-my-Claude/x 2>/dev/null", "~/Claude/Improving-my-Claude"), 2)
    t("REFUSE (53) a relative rm with a redirect when cwd is ~/Claude", rc(DC, "rm notes.md 2>/dev/null", "~/Claude/Improving-my-Claude"), 2)
    t("REFUSE (53) a redirect before a protected target", rc(DC, "rm 2>/dev/null ~/Claude/x.md", "~/Claude/Improving-my-Claude"), 2)
    print("ALL CONTROLS PASSED" if all(res) else "A CONTROL FAILED")
    return all(res)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["--selftest"]:
        sys.exit(0 if selftest() else 1)
    if a[:1] == ["--wiring"] and len(a) > 1:
        c = wiring(a[1]); print(("REFUSED" if c == 2 else "ALLOWED" if c == 0 else "ERROR") + " rc=%d %s" % (c, a[1])); sys.exit(0)
    print(__doc__); sys.exit(1)
