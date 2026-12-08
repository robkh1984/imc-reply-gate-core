#!/usr/bin/env python3
"""sixcol.py - imc-reply-gate core serial 23 (0.4.21), O2 "6-column table" (Rob 2026-11-26).

Rob replaced the 7-column next-steps table and the 6-part closing block with ONE table:

    | ID | Issue/Action | Owner | Recommendation | Pros | Cons with Risks and Mitigations |

WHY A SHIM. About 60 checks in replycheck.py, gate.py and runbehind.py read table cells by position in the old
7-column layout (# | Issue / Risk | Action | Owner | Recommendation | Pros | Cons). Rewriting each one is 60 chances
to shift an index wrongly. to_internal() instead rewrites a 6-column table, line for line, into the 7-column shape the
checks already read, by copying the Issue/Action cell into both the Issue / Risk and the Action positions. Line
numbers do not move, so a check that reports "line N" still points at the line Rob sees. The text that is HASHED and
STAMPED is always the original; only the text the checks read goes through to_internal().

    python3 sixcol.py --selftest
"""
import re
import sys

NEW_HEADER = re.compile(
    r"^\|\s*ID\s*\|\s*Issue\s*/\s*Action\s*\|\s*Owner\s*\|\s*Recommendation\s*\|\s*Pros\s*\|"
    r"\s*Cons\s+with\s+Risks\s+and\s+Mitigations\s*\|\s*$", re.I)
OLD_HEADER = re.compile(
    r"^\|\s*#\s*\|\s*Issue\s*/\s*Risk\s*\|\s*Action\s*\|\s*Owner\s*\|\s*(?:Claude[’']s\s+)?Recommendation\s*\|"
    r"\s*Pros\s*\|\s*Cons\s*\|\s*$", re.I)
NEW_HEADER_TEXT = "| ID | Issue/Action | Owner | Recommendation | Pros | Cons with Risks and Mitigations |"
INTERNAL_HEADER = "| # | Issue / Risk | Action | Owner | Recommendation | Pros | Cons |"
FENCE = re.compile(r"^[ \t]{0,3}(`{3,}|~{3,})")


def _split(line):
    s = line.strip()
    body = s[1:] if s.startswith("|") else s
    if body.endswith("|"):
        body = body[:-1]
    return body.split("|")


def has_new_table(text):
    return any(NEW_HEADER.match(ln.strip()) for ln in _unfenced(text))


def has_old_table(text):
    return any(OLD_HEADER.match(ln.strip()) for ln in _unfenced(text))


def _unfenced(text):
    fence = False
    for ln in text.split("\n"):
        if FENCE.match(ln):
            fence = not fence
            continue
        if not fence:
            yield ln


def to_internal(text):
    """Return text with every 6-column next-steps table rewritten into the 7-column internal shape.
    Text outside those tables, and every fenced block, is returned unchanged. Same number of lines."""
    lines = text.split("\n")
    out, fence, in_tbl = [], False, False
    for ln in lines:
        if FENCE.match(ln):
            fence = not fence
            in_tbl = False
            out.append(ln)
            continue
        if fence:
            out.append(ln)
            continue
        s = ln.strip()
        if NEW_HEADER.match(s):
            in_tbl = True
            out.append(INTERNAL_HEADER)
            continue
        if in_tbl and s.startswith("|"):
            cells = _split(s)
            if all(re.match(r"^\s*:?-{3,}:?\s*$", c) for c in cells if c.strip() or True) and cells:
                out.append("|" + "|".join(["---"] * 7) + "|")
                continue
            if len(cells) == 6:
                cells = cells[:2] + [cells[1]] + cells[2:]
            # Serial 39 (O8 OI-0865): a named ID '1 (name)' left gate.py's numbered_rows blind to the whole row, so
            # CLAUDE-ROW-RUNNABLE, CON-FORMAT and every other gate.py row check skipped it (the 10:28 PST stop,
            # 2026-12-02). The internal row carries the bare number; the name moves to the front of the Issue cells.
            _m = re.match(r"^(\**\s*)(\d+)(\s*\**)\s*(\([^)]*\))\s*$", cells[0]) if cells else None
            if _m and len(cells) >= 3:
                cells = [" %s " % _m.group(2)] + [" %s %s" % (_m.group(4), c.strip()) for c in cells[1:3]] + cells[3:]
            out.append("|" + "|".join(cells) + "|")
            continue
        in_tbl = False
        out.append(ln)
    return "\n".join(out)


# ---------- DEMOTED CLOSING-BLOCK CHECKS (O2 step 5) ----------
# Rob 2026-11-26: "turn every closing-block check into a warning that logs and does not block, for 7 days".
# checker/demoted.txt lists the codes, one per line: CODE<TAB>reason. Each hit is printed as WARN [DEMOTED:CODE]
# and appended to ~/.claude/imc-reply-gate-demoted.tsv, so the 7 days measure what each check would have blocked.
# After DEMOTE_UNTIL the codes stay warnings and one WARN [DEMOTION-EXPIRED] asks for the delete-or-restore ruling:
# re-arming a closing-block check by date would refuse the very format Rob ruled in.
import datetime as _dt
import os as _os

HERE = _os.path.dirname(_os.path.abspath(__file__))
DEMOTED_FILE = _os.path.join(HERE, "demoted.txt")
DEMOTE_UNTIL = "2026-12-03"
DEMOTE_LOG = _os.path.expanduser("~/.claude/imc-reply-gate-demoted.tsv")


def demoted_codes(path=None):
    out = {}
    try:
        for ln in open(path or DEMOTED_FILE, encoding="utf-8"):
            ln = ln.rstrip("\n")
            if not ln.strip() or ln.lstrip().startswith("#"):
                continue
            code, _, why = ln.partition("\t")
            out[code.strip()] = why.strip()
    except OSError:
        pass
    return out


def _session_id(sid=None):
    """OI-1034 (found 2026-12-04): 256 of 262 demotion-log lines carried '-' for the session, because the id came only from
    CLAUDE_CODE_SESSION_ID or CLAUDE_SESSION_ID and a Desktop Commander shell on the Mac sets neither. Order: the id the
    caller holds (the hook payload's session_id), the environment, then the name of the transcript transcript_util finds
    (the harness names it <session id>.jsonl). '-' only when none of those exists."""
    sid = sid or _os.environ.get("CLAUDE_CODE_SESSION_ID") or _os.environ.get("CLAUDE_SESSION_ID")
    if sid:
        return sid
    try:
        import sys as _sys, glob as _glob, time as _time
        if HERE not in _sys.path:
            _sys.path.insert(0, HERE)
        import transcript_util as _tu
        tp = _tu.find_transcript()
        mine = _glob.glob(_os.path.join(_os.path.expanduser("~/.claude/projects"), re.sub(r"[^A-Za-z0-9]", "-", _os.getcwd()), "*.jsonl"))
        if mine and not _os.environ.get("REPLY_GATE_TRANSCRIPT"):
            tp = max(mine, key=_os.path.getmtime)   # the project folder of this cwd, not the newest transcript anywhere
        if tp and _os.path.basename(tp).endswith(".jsonl"):
            uid = _os.path.basename(tp)[:-len(".jsonl")]
            # Review finding 15: find_transcript() returns the NEWEST transcript when no session id is known, and with concurrent
            # sessions that may be another session's. The bare id is used only when the file is the one this cwd's project folder
            # holds, was named by REPLY_GATE_TRANSCRIPT, or is the only transcript there is; otherwise the id is labelled
            # inferred ('tx:<uuid>') so a demotion line is never filed silently under another session's id.
            folder = _os.path.basename(_os.path.dirname(tp))
            allt = _glob.glob(_os.path.expanduser("~/.claude/projects/*/*.jsonl"))
            if _os.environ.get("REPLY_GATE_TRANSCRIPT") == tp or len(allt) == 1:
                return uid
            if folder == re.sub(r"[^A-Za-z0-9]", "-", _os.getcwd()):
                # Review round 2, N12: two concurrent sessions in the same repo share this folder, and the newest transcript there
                # may be the sibling's. More than one transcript modified in the last 24 hours means the id is a guess: label it.
                _now = _time.time()
                recent = [f for f in mine if _now - _os.path.getmtime(f) < 86400]
                return uid if len(recent) <= 1 else "tx:" + uid
            return "tx:" + uid
    except Exception:
        pass
    return "-"


def _log_demoted(hits, session_id=None):
    if not hits:
        return
    try:
        _os.makedirs(_os.path.dirname(DEMOTE_LOG), exist_ok=True)
        ts = _dt.datetime.now().astimezone().isoformat(timespec="seconds")
        sid = _session_id(session_id)
        with open(DEMOTE_LOG, "a", encoding="utf-8") as fh:
            for c, m in hits:
                fh.write("%s\t%s\t%s\t%s\n" % (ts, sid, c, m.replace("\t", " ").replace("\n", " ")[:300]))
    except OSError:
        pass


# ---------- RETIRED CLOSING-BLOCK CHECKS (O5 step 7, core serial 29) ----------
# Rob 2026-11-28 (O5 brief, step 7): "retire each closing-block warning that never caught a real error; keep any that
# did". checker/retired.txt lists the retired codes, CODE<TAB>evidence. A retired code is dropped from the fails
# silently: no FAIL, no WARN, no demoted.tsv line. Rollback: delete a line from retired.txt and the code warns again.
RETIRED_FILE = _os.path.join(HERE, "retired.txt")


def retired_codes(path=None):
    return set(demoted_codes(path or RETIRED_FILE))


def drop_retired(fails, path=None):
    """fails with every retired code removed (a new list)."""
    r = retired_codes(path)
    return [(c, m) for c, m in fails if c not in r]


def demote(fails, warns, path=None):
    """Move every demoted code from fails (a list of (code, msg)) into warns, in place, and log each one."""
    fails[:] = drop_retired(fails)
    codes = demoted_codes(path)
    hits = [(c, m) for c, m in fails if c in codes]
    if not hits:
        return []
    fails[:] = [(c, m) for c, m in fails if c not in codes]
    for c, m in hits:
        warns.append(("DEMOTED:" + c, m))
    # O5 final measure 2026-12-04: codes Rob ruled to keep as permanent warnings (checker/keptwarn.txt) no longer raise
    # the delete-or-restore prompt; any other demoted code still does.
    try:
        kept = {l.split("\t")[0].strip() for l in open(_os.path.join(HERE, "keptwarn.txt"), encoding="utf-8")
                if l.strip() and not l.startswith("#")}
    except OSError:
        kept = set()
    if _dt.date.today().isoformat() > DEMOTE_UNTIL and any(c not in kept for c, _m in hits):
        warns.append(("DEMOTION-EXPIRED", "the 7-day warn-only window for the closing-block checks ended %s: "
                      "read %s and ask Rob to rule delete or restore for each code" % (DEMOTE_UNTIL, DEMOTE_LOG)))
    _log_demoted(hits)
    return hits


def split_demoted(fails, path=None):
    """For callers holding a plain list: (kept, demoted)."""
    codes = demoted_codes(path)
    fails = drop_retired(fails)
    return [(c, m) for c, m in fails if c not in codes], [(c, m) for c, m in fails if c in codes]


# ---------- REC-NO-EVIDENCE (O2 step 5) ----------
# Rob 2026-11-26: "The proof is the hook-written evidence.log: the O1 reviewer checks each Recommendation cell's
# claim against the log lines it cites, and fails any cell no log line supports." This is the mechanical half:
# every Recommendation cell must CITE lines ("evidence.log L12" or "evidence.log L12, L15"), and every cited line
# must exist in this session's evidence.log and verify (hook-written, chain intact). Whether a cited line SUPPORTS
# the claim is the reviewer's half (hooks/reviewer-rubric.txt, REC-NOT-SUPPORTED). The word TESTED counts for
# nothing here. A recommendation that cannot be tested is a Rob decision row: its Recommendation cell opens
# "DECISION:" and says what is unknown and why it cannot be measured.
CITE_RE = re.compile(r"evidence\.log\s+((?:L\d+(?:\s*(?:,|and|&|-|to)\s*)?)+)", re.I)
LNUM_RE = re.compile(r"L(\d+)")
NOOP_RE = re.compile(r"^\s*\**\s*(none|nothing\b|no change|n/?a|-|—)\s*\**\s*\.?\s*$", re.I)
DECISION_RE = re.compile(r"^\s*\**\s*DECISION\s*:", re.I)
DECISION_RECO_RE = re.compile(r"^\s*\**\s*(?:Recommended|Recommendation|RECOMMEND)\s*:", re.I)
DECISION_NORECO_RE = re.compile(r"^\s*\**\s*No recommendation\s*:", re.I)
# Serial 54 (O17, OI-1044, Rob 2026-12-04 19:06 PST: "WHY ARE THERE NO RECOMMENDATIONS AGAIN??? FILE THIS AS A BUG.";
# recurrence of OI-0851 and OI-0853). A cited reason was enough, so six rows relayed from task reports passed with
# 'No recommendation:' and an intent reason while nobody measured what could be measured. The sentence now names the
# measurement it tried (NORECO_TRIED, not negated) AND why that measurement cannot rank the choices (NORECO_RANK).
NORECO_TRIED = re.compile(r"\b(?:tried|measured|backtest(?:ed|s)?|ran|re-?ran|tested|compared|counted|scored|replayed|"
                          r"diffed|timed|sampled|simulated)\b", re.I)
NORECO_NEG = re.compile(r"\b(?:not|never|no|none|nothing|neither|nor|cannot|can't|could not|couldn't|be|been|was|were|is|are|"
                        r"unless|if|would|will|should|could|\w+n[\u2019']t)\W+(?:\w+\W+){0,2}$", re.I)
NORECO_NULL = re.compile(r"^\W*(?:\w+\W+){0,1}(?:nothing|none|no\b|neither|zero|nor)\b", re.I)  # 'tried nothing', 'measured no ...'
NORECO_RANK = re.compile(r"\b(?:cannot|can't|could not|couldn't|does not|doesn't|did not|didn't|fails? to|failed to|unable to)\s+"
                         r"(?:rank|separate|distinguish|order|split|tell apart|choose between|pick between)\b|"
                         r"\b(?:tie[sd]?|tied|identical|equal(?:ly)?|indistinguishable|same (?:result|score|count|outcome|output)s?)\b|"
                         r"\b(?:both|all|every|each) (?:\w+ ){0,2}(?:pass|fail)(?:es|ed|s)?\b|\bno (?:choice|option|candidate) (?:passes|fails)\b|"
                         r"\bneither (?:\w+ ){0,2}(?:passes|fails)\b", re.I)


# Serial 59 (OI-1073, Rob 2026-12-05 "WHY IS THERE NO RECOMMENDATION??? File this as a bug in OPEN-ITEMS.tsv."):
# serial 54 accepted any 'cannot rank' phrase, so a reason that was an execution blocker ("both stopped before the
# register was read") or a pointer elsewhere ("the fix count was measured in another session") passed as if the
# choices tied. The reason must now state a tie between measured choices (NORECO_TIE), and a blocker or elsewhere
# phrase (NORECO_BLOCKER) fails it: a blocker stops a run, it does not make two choices equal.
NORECO_TIE = re.compile(r"\b(?:tie[sd]?|tied|identical|equal(?:ly)?|indistinguishable|same (?:result|score|count|outcome|output)s?)\b|"
                        r"\b(?:both|all|every|each) (?:\w+ ){0,2}(?:pass|fail)(?:es|ed|s)?\b|\bno (?:choice|option|candidate) (?:passes|fails)\b|"
                        r"\bneither (?:\w+ ){0,2}(?:passes|fails)\b|\bdoes not separate\b|\bdo not separate\b", re.I)
NORECO_BLOCKER = re.compile(r"\b(?:another|other|a different|an earlier|a later) (?:session|run|chat|task)\b|\belsewhere\b|"
                            r"\bstopped (?:before|at|on)\b|\b(?:could not|couldn't|cannot|can't|unable to|failed to) (?:reach|read|access|open|run|write|connect)\b|"
                            r"\b(?:denied|refused|blocked|unreachable|unavailable|missing|not connected|no access)\b|"
                            r"\bno measured result\b|\bhas no (?:measured )?result\b|\bnot (?:yet )?(?:measured|run|tested) (?:here|in this session)\b", re.I)


def norec_measured(sentence):
    """Serial 54: True when a 'No recommendation:' sentence names a measurement it tried (not negated, so 'which no
    run can be measured' does not count) and a reason that measurement cannot rank the choices. Serial 59 (OI-1073):
    the reason must state a tie between measured choices, and an execution blocker or 'measured elsewhere' fails."""
    sentence = DECISION_NORECO_RE.sub("", sentence, count=1)  # the label's own 'No' is not a negation
    tried = any(not NORECO_NEG.search(sentence[:m.start()]) and not NORECO_NULL.search(sentence[m.end():])
                for m in NORECO_TRIED.finditer(sentence))
    return (tried and bool(NORECO_RANK.search(sentence)) and bool(NORECO_TIE.search(sentence))
            and not NORECO_BLOCKER.search(sentence))
# OI-1217 (recurrence of OI-1044, Rob's judge run 2026-12-07): a 'No recommendation:' that uses tie wording still passes
# serial 59 when the row's own Unknown names work the run could have done ('since this run built no candidate list'): the
# tie is a form, and the stated unknown is a blocker, not something no run can measure. The Unknown clause of a row that
# opts out of a recommendation must not say the run left that work undone.
NORECO_UNDONE = re.compile(r"\b(?:built|made|ran|read|measured|tried|compared|counted|checked|tested|opened|queried|collected|gathered|listed)\s+(?:no|none|nothing)\b|"
                           r"\bno (?:candidate|comparison|baseline|sample) (?:list|set|table)\b|"
                           r"\b(?:this run|the run|i|we)\s+(?:did not|didn't|has not|hasn't|have not|haven't|never|could not|couldn't)\s+(?:\w+\s+){0,2}?"
                           r"(?:build|built|run|ran|measure|read|compare|count|check|test|open|query|collect|gather|list)\b|"
                           r"\bnot yet (?:built|run|measured|read|compared|counted|checked|tested|opened|queried|collected|gathered|listed)\b", re.I)


def norec_unknown_undone(rec):
    """OI-1217: the sentence that follows 'Unknown' in a decision row, when it says the run left the work undone; else ''."""
    m = re.search(r"\bunknown\b([^.!?]*)", rec, re.I)
    if m and NORECO_UNDONE.search(m.group(1)):
        return (m.group(0)).strip()
    return ""


# OI-1043: five rows that each said 'No recommendation:' and cited one character-count line passed, because the cited line
# only has to exist. A line whose command only counts size (wc, ls, stat, du) measures no property that separates two
# choices (placeholders kept, containment of the old wording), so it cannot be the run that shows no run can rank them.
SIZE_CMD_RE = re.compile(r"^\s*(?:wc|ls|stat|du)\b")


_CMD_PREFIX_RE = re.compile(r"^\s*(?:(?:timeout|nice|ionice)(?:\s+-{1,2}[\w=.-]+)*(?:\s+\d+(?:\.\d+)?[smhd]?)?\s+|env\s+(?:-\S+\s+)*(?:\w+=\S*\s+)*|"
                            r"(?:\w+=\S*\s+)+|(?:time|command|builtin|exec|sudo|nohup|stdbuf(?:\s+-\w+)*)\s+|(?:/usr)?/bin/|/usr/local/bin/)")
_CMD_NEUTRAL_RE = re.compile(r"^\s*(?:cd|pushd|popd|export|set|unset|true|:)\b")


def _strip_cmd_prefix(seg):
    """Review finding 13: drop cd, timeout, env, time, nice, sudo and absolute-path prefixes from one command segment before
    it is matched, so 'cd x && wc -c a b' and 'timeout 5 wc -c a' are still size-only. A cd/export-only segment returns None."""
    if _CMD_NEUTRAL_RE.match(seg):
        return None
    prev = None
    while prev != seg:
        prev, seg = seg, _CMD_PREFIX_RE.sub("", seg, count=1)
    return seg


def size_only_line(body):
    """True when the evidence.log line's command is only size-counting commands (wc, ls, stat, du)."""
    f = body.split("\t")
    cmd = next((x for x in f if x.startswith("cmd=")), "")
    cmd = re.sub(r"^cmd=(?:command=)?", "", cmd)
    segs = [_strip_cmd_prefix(x) for x in re.split(r"\||;|&&|\\n", cmd) if x.strip()]
    segs = [x for x in segs if x is not None]   # a bare `cd` / `export` segment measures nothing and is neutral
    return bool(segs) and all(SIZE_CMD_RE.match(x) for x in segs)


DECISION_CHOICES_RE = re.compile(r"\b(choices?|options?)\b|\(a\)[\s\S]*\(b\)", re.I)
DECISION_LEAN_RE = re.compile(r"\b(lean(?:s|ing)?|i recommend|recommend(?:s|ed)?|suggest(?:s|ed)?|prefer(?:s|red|able)?|"
                              r"should|go with|approve it|my pick|best option|i would|i'd)\b", re.I)


def evidence_log_path():
    p = _os.environ.get("IMC_EVIDENCE_LOG")
    if p:
        return p
    sid = _os.environ.get("CLAUDE_CODE_SESSION_ID") or _os.environ.get("CLAUDE_SESSION_ID") or ""
    if not sid:
        return None
    d = _os.environ.get("IMC_EVIDENCE_DIR") or _os.path.expanduser("~/.claude/imc-evidence")
    return _os.path.join(d, re.sub(r"[^A-Za-z0-9_.-]", "_", sid), "evidence.log")


def _ledger():
    import importlib.util
    lp = _os.path.join(_os.path.dirname(HERE), "hooks", "ledger.py")
    if not _os.path.isfile(lp):  # the portable checker folder is flat: ledger.py sits beside this file
        lp = _os.path.join(HERE, "ledger.py")
    spec = importlib.util.spec_from_file_location("imc_ledger_sixcol", lp)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def new_table_rows(text):
    """[(row_id, cells)] for every numbered row of every 6-column table outside fences."""
    out, in_tbl = [], False
    for ln in _unfenced(text):
        s = ln.strip()
        if NEW_HEADER.match(s):
            in_tbl = True
            continue
        if in_tbl and s.startswith("|"):
            cells = [c.strip() for c in _split(s)]
            # O8 (OI-0856): Rob's ID format is '1 (name)', so a bare-number match skipped every named row and every
            # sixcol check with it (measured 2026-12-01: rows parsed []). A number, optionally followed by its name in
            # brackets, is a row.
            if cells and re.match(r"^\**\s*\d+\s*\**(?:\s*\([^)]*\))?\s*$", cells[0]):
                out.append((cells[0], cells))
            continue
        in_tbl = False
    return out


def _expand(spec):
    nums = []
    for a, b in re.findall(r"L(\d+)(?:\s*(?:-|to)\s*L?(\d+))?", spec):
        a = int(a)
        nums.extend(range(a, int(b) + 1) if b and int(b) >= a and int(b) - a < 200 else [a])
    return nums


_FIG_STRIP = re.compile(r"evidence\.log\s+(?:L\d+(?:\s*(?:,|and|&|-|to)\s*)?)+|\b\d{4}-\d{2}-\d{2}(?:T\S*)?|"
                        r"\b\d{1,2}:\d{2}(?::\d{2})?\b|\b[A-Za-z]+[-_]?\d+[A-Za-z0-9]*\b|\(\w\)", re.I)
_FIG_RE = re.compile(r"(?<![\w.])\d[\d,]*(?:\.\d+)?\s*(?:%|percent\b)?")


def _measured_figures(text):
    """Numbers in a decision row's KNOWN part (before 'Unknown' or 'Choices:'), ignoring cited line numbers, dates,
    times, IDs and (a)-style labels. Numbers inside the choices are candidates, not measurements."""
    text = re.split(r"\bunknown\b|\bchoices?\s*:", text or "", maxsplit=1, flags=re.I)[0]
    if not re.search(r"\bknown\b", text, re.I):
        return []
    return [m.group(0).strip() for m in _FIG_RE.finditer(_FIG_STRIP.sub(" ", text))]


# O10 serial 46 (OI-0823): what counts as a quality claim, a quality measure and a mechanics-only run.
QUALITY_CLAIM_RE = re.compile(r"\b(improv(e|es|ed|ing|ement)s?|better|clearer|cleaner|stronger|more (readable|useful|"
                              r"accurate|helpful|precise|complete)|higher[- ]quality|easier to (read|use|follow))\b", re.I)
QUALITY_MEASURE_RE = re.compile(r"\b(scor(e|es|ed|er|ing)|rat(ed|ing|ings)|grad(ed|er|ing)|reviewer|verdict|judge[ds]?|"
                                r"precision|recall|accuracy|agreement|benchmark|eval(s|uation)?|SUPPORTED)\b", re.I)
MECHANICS_RE = re.compile(r"\b(cmp|diff|cp|patch|appl(y|ies|ied)|sha256|shasum|md5|editpair|byte[- ]for[- ]byte|"
                          r"identical|cleanly|matches)\b", re.I)


def _quality_basis(rec):
    """-> the sentence a Rob row rests its recommendation on, when it makes a quality claim; else ''.
    A DECISION: row rests on its Recommended: sentence; any other Rob row on its sentences that do not state an unknown."""
    sents = re.split(r"(?<=[.!?])\s+", rec)
    if DECISION_RE.match(rec):
        basis = [x for x in sents if DECISION_RECO_RE.match(x)]
    else:
        basis = [x for x in sents if not re.search(r"\bunknown\b", x, re.I)]
    for x in basis:
        if QUALITY_CLAIM_RE.search(x):
            return x.strip()
    return ""


def evidence_fails(text, log=None):
    rows = new_table_rows(text)
    if not rows:
        return []
    out, cites, qclaims, noreco_cites = [], {}, {}, {}
    for rid, c in rows:
        if len(c) != 6:
            out.append(("TABLE-SHAPE", "row %s has %d cells; the table is '%s' (6 cells)" % (rid, len(c), NEW_HEADER_TEXT)))
            continue
        owner, rec = c[2], c[3]
        if NOOP_RE.match(rec):
            # O7 (OI-0842, Rob 2026-11-29: "This is not a recommendation, and I'm not the Owner"): a Rob-owned row that
            # recommends nothing asks Rob for nothing, so it does not go in the table. A Claude no-op row still passes.
            if owner.strip().lower() == "rob":
                out.append(("ROB-NOOP-ROW", "row %s is owned by Rob but its Recommendation is %r, so it asks Rob for "
                            "nothing; a row that asks Rob for nothing does not go in the table. Drop it, or give the action "
                            "or DECISION: with its measured basis (OI-0842)" % (rid, rec.strip()[:30])))
            continue
        if owner.strip().lower() == "rob":
            _qb = _quality_basis(rec)
            if _qb:
                qclaims[rid] = _qb
        if DECISION_RE.match(rec):
            if owner.strip().lower() != "rob":
                out.append(("DECISION-ROW", "row %s opens DECISION: but its Owner is %r; an untestable recommendation "
                            "becomes a decision row owned by Rob" % (rid, owner)))
            if not re.search(r"\bunknown\b", rec, re.I) or not re.search(r"\b(because|since|as)\b", rec, re.I):
                out.append(("DECISION-ROW", "row %s is a decision row but does not say what is unknown and why it "
                            "cannot be measured (Rob 2026-11-26)" % rid))
            # O6 (Rob 2026-11-28, "I don't want to see any recommendations or actions for me if they are not measured
            # or tested first"; OI-0822, OI-0823): a decision row carries only measured facts - what is KNOWN with the
            # evidence.log line that measured it, what is unknown and why, and the CHOICES - and never a lean or an
            # action, because a DECISION: row is by definition one no run could test.
            dspec = " ".join(m.group(1) for m in CITE_RE.finditer(rec))
            if not re.search(r"\bknown\b", rec, re.I) or not _expand(dspec):
                out.append(("DECISION-ROW", "row %s is a decision row but does not say what is known with the "
                            "evidence.log line that measured it ('known: ... (evidence.log L12)'), Rob 2026-11-28" % rid))
            else:
                cites[rid] = _expand(dspec)
            if not DECISION_CHOICES_RE.search(rec):
                out.append(("DECISION-ROW", "row %s is a decision row but names no choices ('choices: (a) ... (b) ...'), "
                            "Rob 2026-11-28" % rid))
            # O6b (Rob 2026-11-29 08:47 PST, on three rows that carried only choices: "These are not recommendations.
            # These are options"). The 2026-11-28 rule bars an UNTESTED lean, not a recommendation: a decision row
            # names its recommended choice in one 'Recommended:' sentence that cites the evidence.log lines measuring
            # its basis, or says 'No recommendation:' and why no run can support one. A lean anywhere else, or one
            # with no cited line, is still refused (DECISION-LEAN).
            sents = re.split(r"(?<=[.!?])\s+", rec)
            reco = [x for x in sents if DECISION_RECO_RE.match(x)]
            norec = [x for x in sents if DECISION_NORECO_RE.match(x) and len(x) >= 40]
            if reco:
                rspec = " ".join(m.group(1) for m in CITE_RE.finditer(reco[0]))
                if not _expand(rspec):
                    out.append(("DECISION-LEAN", "row %s's Recommended: sentence cites no evidence.log line; a recommended "
                                "choice needs the measured basis beside it (Rob 2026-11-28 and 2026-11-29)" % rid))
                else:
                    cites[rid] = sorted(set(cites.get(rid, [])) | set(_expand(rspec)))
            elif norec and not _expand(" ".join(m.group(1) for m in CITE_RE.finditer(norec[0]))):
                # O14 serial 50 (OI-0995, Rob 2026-12-03 15:52 PST "Option a"): this test keyed on digits in the known
                # facts (O8 OI-0853), so the same fact passed once its digits were spelled out, and an uncited intent
                # reason passed outright - the shape O13 used to send Rob a decision the field already settled. Every
                # 'No recommendation:' sentence now cites the evidence.log line that shows why no run can support a
                # choice (the read of the governing text, or the backtest that no choice passes), digits or not.
                out.append(("DECISION-NO-RECO", "row %s says 'No recommendation:' but that sentence cites no evidence.log "
                            "line (Rob 2026-12-03, OI-0995; OI-0853): cite the line that shows why no run can support a "
                            "choice - the read of the governing text, or the run that shows no choice passes - or write "
                            "'Recommended: (x) because <result> (evidence.log Ln).'" % rid))
            elif norec and not norec_measured(norec[0]):
                out.append(("DECISION-NO-RECO", "row %s says 'No recommendation:' but does not name the measurement it tried "
                            "and why that measurement cannot rank the choices (Rob 2026-12-04, OI-1044; OI-0851, OI-0853). "
                            "Measure what can be measured, then write 'Recommended: (x) because <result> (evidence.log Ln).', "
                            "or 'No recommendation: tried <measurement> (evidence.log Ln); it cannot rank the choices because "
                            "<both pass / tie / ...>.'" % rid))
            elif not norec:
                out.append(("DECISION-NO-RECO", "row %s gives choices but no recommendation (Rob 2026-11-29: 'These are "
                            "not recommendations. These are options'): add 'Recommended: (x) because <measured basis> "
                            "(evidence.log Ln).' or 'No recommendation: <why no run can support one>.'" % rid))
            if norec and not reco:
                _undone = norec_unknown_undone(rec)
                if _undone:
                    out.append(("DECISION-NO-RECO", "row %s says 'No recommendation:' but its own Unknown names work this run "
                                "could do (%r). A blocker is not an unknown no run can measure, and tie wording does not "
                                "change that (OI-1217, recurrence of OI-1044): do the work, then write 'Recommended: (x) "
                                "because <result> (evidence.log Ln).' or state only what no run can measure." % (rid, _undone[:80])))
                _nc = _expand(" ".join(m.group(1) for m in CITE_RE.finditer(norec[0])))
                if _nc:
                    noreco_cites[rid] = _nc
            rest = " ".join(x for x in sents if x not in reco and x not in norec)
            lean = DECISION_LEAN_RE.search(rest)
            if lean:
                out.append(("DECISION-LEAN", "row %s states a lean or an action (%r) outside its Recommended: sentence; "
                            "put the recommended choice and its cited basis in that one sentence (Rob 2026-11-28: no "
                            "untested lean and no untested action)" % (rid, lean.group(0))))
            continue
        spec = " ".join(m.group(1) for m in CITE_RE.finditer(rec))
        nums = _expand(spec)
        if not nums:
            out.append(("REC-NO-EVIDENCE", "row %s's Recommendation cites no evidence.log line. Rob 2026-11-26: every "
                        "recommendation is measured and tested before he sees it, and the proof is the hook-written "
                        "evidence.log, not a label. Cite the lines ('evidence.log L12, L15'), or make it a DECISION: row "
                        "for Rob saying what is unknown and why it cannot be measured" % rid))
            continue
        cites[rid] = nums
    if not cites:
        return out
    lp = log or evidence_log_path()
    if not lp or not _os.path.isfile(lp):
        out.append(("REC-NO-EVIDENCE", "rows %s cite evidence.log lines but this session has no evidence.log (%s). The "
                    "ledger hook writes it; without it no cited line can be confirmed, so the rows do not pass"
                    % (", ".join(cites), lp or "no session id")))
        return out
    try:
        led = _ledger()
        n, bad = led.verify(lp)
        seqs = set()
        badseq = set()
        badlines = {i for i, _r in bad}
        bodies = {}
        for i, line in enumerate(open(lp, encoding="utf-8", errors="replace").read().split("\n"), 1):
            if not line.strip():
                continue
            f0 = line.split("\t", 1)[0]
            if f0.isdigit():
                (badseq if i in badlines else seqs).add(int(f0))
                bodies[int(f0)] = line
    except Exception as e:
        out.append(("REC-NO-EVIDENCE", "evidence.log at %s could not be verified (%s), so no cited line counts" % (lp, str(e)[:120])))
        return out
    for rid, nums in cites.items():
        missing = [x for x in nums if x not in seqs and x not in badseq]
        forged = [x for x in nums if x in badseq]
        if forged:
            out.append(("REC-NO-EVIDENCE", "row %s cites evidence.log line(s) %s that ledger.py verify marks FORGED or "
                        "CHAIN BREAK; a line the hook did not write supports nothing" % (rid, ", ".join("L%d" % x for x in forged))))
        if missing:
            out.append(("REC-NO-EVIDENCE", "row %s cites evidence.log line(s) %s that do not exist (the log holds %d lines)"
                        % (rid, ", ".join("L%d" % x for x in missing), n)))
        # OI-1043: a 'No recommendation:' whose every cited line only counts size measured no property of the choices.
        _nc = noreco_cites.get(rid, [])
        if _nc and not forged and not missing and all(size_only_line(bodies.get(x, "")) for x in _nc):
            out.append(("DECISION-NO-RECO", "row %s says 'No recommendation:' and cites only size-counting lines (%s: wc, ls, "
                        "stat or du). A size line measures no property that separates the choices. Measure what can be measured "
                        "(placeholders kept, the old wording contained, a diff or a score) and cite that line, or state only what "
                        "no run can measure (OI-1043, recurrence of OI-1044)" % (rid, ", ".join("L%d" % x for x in _nc))))
        # O10 serial 46 (OI-0823, Rob 2026-11-27 'Are these recommendations measured and tested?'): a Rob row that
        # recommends on a QUALITY claim (improves, clearer, better ...) must cite a run that measures quality (a score,
        # a rating, a reviewer or grader verdict, an agreement rate). Cited runs that only show the edit applies, copies
        # or diffs cleanly test mechanics, not quality, so the row fails REC-QUALITY-MECHANICS.
        if rid in qclaims and not forged and not missing:
            got = [bodies.get(x, "") for x in nums]
            if got and not any(QUALITY_MEASURE_RE.search(g) for g in got) and all(MECHANICS_RE.search(g) for g in got):
                out.append(("REC-QUALITY-MECHANICS", "row %s recommends on a quality claim (%r) but every cited "
                            "evidence.log line (%s) tests only mechanics (applies, copies, diffs or hashes cleanly); cite "
                            "a run that measures the quality (a score, rating, reviewer or grader verdict), or recommend "
                            "only what the mechanics run shows (OI-0823)" % (rid, qclaims[rid][:60],
                                                                              ", ".join("L%d" % x for x in nums))))
    return out


WRAPPER_TAG_RE = re.compile(r"^\s*</?routine_summary>\s*$", re.I)


def table_last_fails(text):
    """TABLE-NOT-LAST (O2, Rob 2026-11-26): the table is always the last thing in a reply; nothing follows it."""
    lines = text.split("\n")
    fence, last_tbl_end, seen = False, None, False
    in_tbl = False
    for i, ln in enumerate(lines):
        if FENCE.match(ln):
            fence = not fence
            in_tbl = False
            continue
        if fence:
            continue
        s = ln.strip()
        if NEW_HEADER.match(s):
            in_tbl, seen = True, True
            last_tbl_end = i
            continue
        if in_tbl and s.startswith("|"):
            last_tbl_end = i
            continue
        in_tbl = False
    if not seen:
        return []
    # OI-1083: the scheduled-run harness tells every run to wrap its PushNotification in <routine_summary> ... </routine_summary>;
    # a line that is only that closing tag is the wrapper, not text after the table.
    tail = [l for l in lines[last_tbl_end + 1:] if l.strip() and not WRAPPER_TAG_RE.match(l)]
    if tail:
        return [("TABLE-NOT-LAST", "%d line(s) follow the table, starting %r. Rob 2026-11-26: the table is the last thing in "
                 "the reply and nothing follows it; move this text above the table" % (len(tail), tail[0].strip()[:80]))]
    return []


def _selftest():
    ok = fail = 0

    def t(name, got, want):
        nonlocal ok, fail
        if got == want:
            ok += 1
            print("ok   " + name)
        else:
            fail += 1
            print("FAIL " + name + ": got %r want %r" % (got, want))

    src = ("Lead line.\n\nOBJECTIVE 1 - x [IN PROGRESS]\n\n" + NEW_HEADER_TEXT + "\n|---|---|---|---|---|---|\n"
           "| 1 | Gate refuses X. Fix the parser. | Claude | RECOMMEND: ship it; evidence.log L4 shows 31 of 31. | p | c |\n")
    got = to_internal(src)
    t("same line count", len(got.split("\n")), len(src.split("\n")))
    t("header becomes internal", INTERNAL_HEADER in got, True)
    row = [l for l in got.split("\n") if l.startswith("| 1 |") or l.startswith("| 1|") or l.startswith("|1")]
    t("row gains a 7th cell", len(_split(row[0])) if row else 0, 7)
    t("issue/action copied into action position", _split(row[0])[1] == _split(row[0])[2] if row else False, True)
    t("owner stays owner", _split(row[0])[3].strip() if row else "", "Claude")
    fenced = "```\n" + NEW_HEADER_TEXT + "\n| 1 | a | Rob | b | c | d |\n```\n"
    t("fenced table untouched", to_internal(fenced), fenced)
    t("has_new_table", has_new_table(src), True)
    t("has_new_table false in fence", has_new_table(fenced), False)
    old = INTERNAL_HEADER + "\n|---|---|---|---|---|---|---|\n| 1 | a | b | Rob | c | d | e |\n"
    t("old table untouched", to_internal(old), old)
    t("has_old_table", has_old_table(old), True)
    t("prose with pipes outside a table untouched", to_internal("a | b | c\n"), "a | b | c\n")
    print("sixcol selftest pass=%d fail=%d" % (ok, fail))
    return 0 if fail == 0 else 1


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--selftest":
        sys.exit(_selftest())
    sys.stdout.write(to_internal(sys.stdin.read()))
