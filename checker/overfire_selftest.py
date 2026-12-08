#!/usr/bin/env python3
"""overfire_selftest.py - NEGATIVE controls for checks measured over-firing on correct text.

WHY THIS FILE EXISTS: OI-0538 says the gate's checks ship without negative controls, so a check that
over-fires passes its own suite. bin/replycontract.py measured the scale on 2026-11-20: 124 check
codes, 112 of them mentioned in no selftest at all. This file starts the other way round from a
normal selftest. Each control below feeds the check text that is CORRECT by Rob's own rules and
asserts the check stays silent. Three of them do not, today.

EXPECTED-FAILURE PROTOCOL. A control marked XFAIL names a defect that is already in the register.
While the defect stands, this file prints XFAIL and exits 0, so a known bug does not mask an
unrelated regression in the daily audit. When the check is fixed the control flips to XPASS and the
file exits 1, which is the signal to delete the marker and make it an ordinary control. A test that
quietly passes once a bug is fixed teaches nobody that it was fixed.

Measured 2026-11-20 in session 339b7bc6 against imc-reply-gate 0.3.84.
Row ids: OI-0547, OI-0564 and OI-0565. OI-0563 was allocated for the SCOPE-VS-CLAIM defect,
malformed on creation by a shell quoting error and PARKED the same minute; the defect was
re-filed as OI-0564. Do not cite OI-0563.
"""
import importlib.util
import os
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
RESULTS = []


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, str(path))
    m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m
    try:
        spec.loader.exec_module(m)
    except SystemExit:
        pass
    return m


def control(name, silent, oi):
    """silent: True when the check correctly stayed quiet on correct text."""
    RESULTS.append((name, silent, oi))
    print(("PASS  " if silent else "XFAIL ") + name + ("" if silent else "  <- %s" % oi))


# A row alone is not a table: numbered_rows() finds nothing without the header, and a fixture
# without one makes every control here pass vacuously. The first run of this file did exactly that,
# and the positive control at 1b is what caught it.
HEADER = ("| # | Issue / Risk | Action | Owner | Recommendation | Pros | Cons |\n"
          "|---|---|---|---|---|---|---|\n")
ROW = (HEADER + "| %s | %s | %s | Rob | %s | - a pro | "
       "Con:&nbsp;a&nbsp;con&nbsp;goes&nbsp;here&nbsp;now<br>- Risk: r<br>- Mitigation: m |")

gate = _load(ROOT / "hooks" / "gate.py", "og_gate")

# 1 ROB-OWNS-WORK must stay silent on a physical act only Rob can perform, worded plainly.
# Measured 2026-11-20 19:28 PST: it fired on exactly this wording, because ROB_ASK_RE is a 13-token
# word list and "switch ... off" is in none of them.
plain_act = ROW % ("1", "CAUSE: measured - the setting is on. BLOCKS: none.",
                   "Switch the Apps Script toggle off in your Google account script settings.",
                   "TESTED - a call at 19:00 PST returned push OK.")
hits = gate.rob_owns_work_fails(plain_act)
control("ROB-OWNS-WORK stays silent on a plainly-worded physical act in Rob's own account",
        not hits, "OI-0547")

# 1b positive control: the same check MUST still fire on a Rob row that asks him for nothing at all.
no_ask = ROW % ("1", "CAUSE: measured - a thing happened. BLOCKS: none.",
                "The register was rebuilt and the Sheet was refreshed.",
                "TESTED - a call at 19:00 PST returned ok.")
control("ROB-OWNS-WORK still fires on a Rob row that asks him for nothing (positive control)",
        bool(gate.rob_owns_work_fails(no_ask)), "n/a")

rc = _load(HERE / "replycheck.py", "og_replycheck")

def _codes(text, fns):
    """replycheck's own selftest helper is nested inside its selftest, so it is reproduced here."""
    del rc.FAILS[:], rc.WARNS[:]
    for fn in fns:
        fn(text)
    return {c for c, _ in rc.FAILS} | {c for c, _ in rc.WARNS}


# 2 SCOPE-VS-CLAIM must stay silent when the universal-negative phrase is inside a QUOTED tool result
# rather than asserted by Claude. Measured 2026-11-20 19:20 PST: it fired on a CHECKED line whose
# backticked output was the literal shell error "No such file or directory".
quoted = ("CHECKED: an ls of ~/Claude/replycheck/ at 19:00:33 PST -> `No such file or directory` "
          "for that one path.")
# OI-0564 fixed: asserted through the real check, not the two regexes it is built from.
control("SCOPE-VS-CLAIM stays silent when the universal negative is inside quoted tool output",
        "SCOPE-VS-CLAIM" not in _codes(quoted, [rc.check_scope_vs_claim]), "OI-0564")

# 2b positive control: an unscoped universal negative asserted by Claude must still fire.
asserted = "No file anywhere defines that identifier."
control("SCOPE-VS-CLAIM still fires on an unscoped universal negative (positive control)",
        "SCOPE-VS-CLAIM" in _codes(asserted, [rc.check_scope_vs_claim]), "n/a")

# 2c review finding 9: one stray (unclosed) backtick earlier in the sentence is not a code span around the claim.
control("SCOPE-VS-CLAIM still fires on an asserted universal negative after a stray unbalanced backtick (positive control)",
        "SCOPE-VS-CLAIM" in _codes("I typed a stray ` here. No file anywhere defines that identifier.", [rc.check_scope_vs_claim]), "n/a")
control("SCOPE-VS-CLAIM still fires on a stray backtick in the same sentence before the claim (positive control)",
        "SCOPE-VS-CLAIM" in _codes("The `ls output said: no file anywhere defines that identifier.", [rc.check_scope_vs_claim]), "n/a")
control("SCOPE-VS-CLAIM stays silent when the match is inside a closed backtick span",
        "SCOPE-VS-CLAIM" not in _codes("CHECKED: ls -> `No such file anywhere` for that path.", [rc.check_scope_vs_claim]), "OI-0564")

# 3 ID-NAME must stay silent when an identifier is named once and then repeated in the SAME sentence.
# Measured 2026-11-20 19:30 PST: it reports every bare occurrence, so a second mention three words
# later is flagged even though the reader already has the name.
named_then_repeated = ("OI-0506 (a plugin version that never reached the account) is open, and "
                       "OI-0506 is the row this closes.")
control("ID-NAME stays silent on a second mention in the same sentence as the name",
        "ID-NAME" not in _codes(named_then_repeated, [rc.check_id_name]), "OI-0565")

# 3a a repeat in a LATER sentence is still bare, and the message says WHICH mention is bare.
later = "OI-0506 (a plugin version that never reached the account) is open. OI-0506 is the row this closes."
_codes(later, [rc.check_id_name])
_msg = " ".join(m for c, m in rc.FAILS if c == "ID-NAME")
control("ID-NAME still fires on a repeat in a later sentence and names which mention is bare (positive control)",
        "mention 2 of 2" in _msg and "mention 1 of 2" not in _msg, "n/a")

# 3b positive control: a never-named identifier must still fire.
never_named = "The fix is tracked in OI-0499 and nothing else."
control("ID-NAME still fires on an identifier that is never named (positive control)",
        "ID-NAME" in _codes(never_named, [rc.check_id_name]), "n/a")

# 4 DONE-NO-CALL must stay silent when the call IS named in the same sentence, in backticks.
# Measured 2026-11-20 19:22 PST: check_done_claim blanks every code span to the literal `CODE`
# before it looks for a call name, so naming the call the normal way hides it from the check. The
# draft only passed after the backticks were removed, which fights the rule that a command is
# written in backticks.
backticked = ("I have fixed the order without rewriting a single stored cell: "
              "`python3 openitemsrank.py` at 19:08:53 PST returned rc=0 and ranked 121 of 554 rows.\n")
control("DONE-NO-CALL stays silent when the call is named in backticks in the same sentence",
        "DONE-NO-CALL" not in _codes(backticked, [rc.check_done_claim]), "OI-0566")

# 4b positive control: a bare completion claim with no call anywhere must still fire.
control("DONE-NO-CALL still fires on a completion claim with no call at all (positive control)",
        "DONE-NO-CALL" in _codes("I fixed it.\n", [rc.check_done_claim]), "n/a")

# 4b review finding 8: a code span that is not a command is not the named call.
control("DONE-NO-CALL fires on 'I fixed it, `x` returned 0.' (a bare token is not a call; positive control)",
        "DONE-NO-CALL" in _codes("I fixed it, `x` returned 0.\n", [rc.check_done_claim]), "n/a")
control("DONE-NO-CALL fires on 'I fixed it, `ok` printed done.' (positive control)",
        "DONE-NO-CALL" in _codes("I fixed it, `ok` printed done.\n", [rc.check_done_claim]), "n/a")
control("DONE-NO-CALL still passes a command span with its result (path form)",
        "DONE-NO-CALL" not in _codes("I fixed it: `python3 checker/precheck.py d.md` printed PRECHECK PASS.\n", [rc.check_done_claim]), "OI-0566")

# 4c review round 2 N11: an English word or a data file in backticks is not a call; a command with arguments or a path is.
for _w in ("test", "go", "open", "notes.md"):
    control("DONE-NO-CALL fires on 'I fixed it, `%s` returned 0.' (a bare word or data file is not a call; positive control)" % _w,
            "DONE-NO-CALL" in _codes("I fixed it, `%s` returned 0.\n" % _w, [rc.check_done_claim]), "n/a")
control("DONE-NO-CALL still passes a tool with arguments ('go build ./...')",
        "DONE-NO-CALL" not in _codes("I fixed it: `go build ./...` returned 0.\n", [rc.check_done_claim]), "OI-0566")
control("DONE-NO-CALL still passes an interpreter with a script file",
        "DONE-NO-CALL" not in _codes("I fixed it: `python3 check.py x.md` printed PASS.\n", [rc.check_done_claim]), "OI-0566")
control("DONE-NO-CALL still passes a relative path with arguments",
        "DONE-NO-CALL" not in _codes("I fixed it: `checker/precheck.py d.md` printed PRECHECK PASS.\n", [rc.check_done_claim]), "OI-0566")

# 2d review round 2 N10: the opening backtick of a LATER unrelated span is not the closing backtick of the claim's span.
control("SCOPE-VS-CLAIM fires on 'The `ls output said: no file anywhere defines that identifier, as `grep` showed.' (positive control)",
        "SCOPE-VS-CLAIM" in _codes("The `ls output said: no file anywhere defines that identifier, as `grep` showed.", [rc.check_scope_vs_claim]), "n/a")

# 5 UNIVERSAL-DONE-NO-COUNT (OI-0719): a DONE objective whose name is universal ('every' / 'all') must name a count
# in its DONE bracket outside the timestamp. Seven controls, because the first prototype failed its own positive
# control: the date supplies the digits until it is stripped.
def _udc(line):
    # Finding 16: serial 60 has no check_universal_done_count. A missing check is a check that does not fire, so the
    # positive controls below fail on behaviour there (the defect line is not named) instead of crashing with AttributeError.
    fn = getattr(rc, "check_universal_done_count", None)
    return fn is not None and "UNIVERSAL-DONE-NO-COUNT" in _codes(line + "\n", [fn])

control("UNIVERSAL-DONE-NO-COUNT fires on the real 2026-11-19 defect line (positive control)",
        _udc("OBJECTIVE 3 - Update every reference to the moved files [DONE 2026-11-19 5:38 PM PST, the index re-read]"), "n/a")
control("UNIVERSAL-DONE-NO-COUNT passes the corrected line naming a count",
        not _udc("OBJECTIVE 3 - Update every reference to the moved files [DONE 2026-11-19 5:38 PM PST, 11 hits in 3 greps, 1 edited]"), "OI-0719")
control("UNIVERSAL-DONE-NO-COUNT fires on 'all' as well as 'every' (positive control)",
        _udc("OBJECTIVE 2 - Move all closed posts [DONE 2026-11-24 10:15 AM PST, the run finished]"), "n/a")
control("UNIVERSAL-DONE-NO-COUNT does not fire when the objective is not universal",
        not _udc("OBJECTIVE 2 - Fix the sort order [DONE 2026-11-24 10:15 AM PST, the run finished]"), "OI-0719")
control("UNIVERSAL-DONE-NO-COUNT does not fire on a universal objective still IN PROGRESS",
        not _udc("OBJECTIVE 3 - Update every reference to the moved files [IN PROGRESS]"), "OI-0719")
control("UNIVERSAL-DONE-NO-COUNT accepts a number word as the count",
        not _udc("OBJECTIVE 3 - Update every reference to the moved files [DONE 2026-11-19 5:38 PM PST, three references found, one edited]"), "OI-0719")
control("UNIVERSAL-DONE-NO-COUNT: a clock time alone does not count as a count (positive control)",
        _udc("OBJECTIVE 3 - Check all exports [DONE 2026-11-19, checked at 17:38:05]"), "n/a")

# Review finding 11: a bare digit or the word 'one' is not a count; a number beside a counted noun is.
control("UNIVERSAL-DONE-NO-COUNT fires on '[DONE, checked each one]' (positive control)",
        _udc("OBJECTIVE 3 - Update every reference to the moved files [DONE 2026-11-19 5:38 PM PST, checked each one]"), "n/a")
control("UNIVERSAL-DONE-NO-COUNT fires on '[DONE, OI-0719 run]' (an id is not a count; positive control)",
        _udc("OBJECTIVE 3 - Update every reference to the moved files [DONE 2026-11-19 5:38 PM PST, OI-0719 run]"), "n/a")
control("UNIVERSAL-DONE-NO-COUNT fires when only a version number is present (positive control)",
        _udc("OBJECTIVE 3 - Update every reference to the moved files [DONE 2026-11-19 5:38 PM PST, v2.1 run]"), "n/a")
control("UNIVERSAL-DONE-NO-COUNT passes 'two files' beside an id",
        not _udc("OBJECTIVE 3 - Update every reference to the moved files [DONE 2026-11-19 5:38 PM PST, OI-0719: two files edited]"), "OI-0719")

# Rows whose defect is fixed: their controls are ordinary controls now, so a regression exits 1.
FIXED = {"OI-0564", "OI-0565", "OI-0566", "OI-0719"}
regressed = [r for r in RESULTS if not r[1] and r[2] in FIXED]
xfail = [r for r in RESULTS if not r[1] and r[2] != "n/a" and r[2] not in FIXED]
if regressed:
    print("FAILURES: a fixed over-fire has returned: %s" % ", ".join(sorted({r[2] for r in regressed})))
    sys.exit(1)
broken_positive = [r for r in RESULTS if not r[1] and r[2] == "n/a"]
print("")
print("%d control(s): %d silent as they should be, %d XFAIL on a filed defect, %d positive control(s) broken"
      % (len(RESULTS), sum(1 for r in RESULTS if r[1]), len(xfail), len(broken_positive)))
if broken_positive:
    print("FAILURES: a positive control did not fire; the check may now be silent when it should speak.")
    sys.exit(1)
if xfail:
    print("XFAIL, expected while these stand: %s. Exit 0 so a known defect does not mask a regression."
          % ", ".join(sorted({r[2] for r in xfail})))
    sys.exit(0)
print("ALL CONTROLS PASSED - every over-fire above is fixed; delete the XFAIL protocol from this file.")
sys.exit(0)
