"""O6 (Rob 2026-11-28, in "Memory: daily live check, all projects (no project)": "I don't want to see any
recommendations or actions for me if they are not measured or tested first"; OI-0822 and OI-0823).
A Rob DECISION: row carries only measured facts: what is KNOWN with the evidence.log line that measured it, what is
unknown and why no run can measure it, and the CHOICES - never a lean or an action. Controls run sixcol.evidence_fails
directly against the O2 fixture ledger (fixtures_o2/ledgerroot/fx-o2, 19 hook-written lines). Exit 0 = every control
classified as expected."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import sixcol
LOG = os.path.join(HERE, "fixtures_o2", "ledgerroot", "fx-o2", "evidence.log")
H = "| ID | Issue/Action | Owner | Recommendation | Pros | Cons with Risks and Mitigations |\n|---|---|---|---|---|---|\n"
CON = "Con:&nbsp;x<br>• Risk: y<br>• Mitigation: z"
def row(owner, rec, rid="1"):
    return H + "| %s | Whether to apply the staged edit. BLOCKS: none. | %s | %s | p | %s |\n" % (rid, owner, rec, CON)
GOOD = ("DECISION: known: the edit applies cleanly on a copy (evidence.log L3). Unknown whether it improves the row, "
        "because no scorer for row quality exists. Choices: (a) apply it, (b) leave the row as it is. "
        "Recommended: (a), because the copy run shows it changes only the target text (evidence.log L3).")
OPTIONS_ONLY = GOOD.split(" Recommended:")[0]
CAP_KNOWN = ("DECISION: known: the Mac created 412 files in the last 7 days and 1,180 are on disk (evidence.log L3). "
             "Unknown which cap the folder will need, because future creation is not measured. "
             "Choices: (a) cap 1,260 files, (b) cap 1,500 files.")
cases = [
    ("PASS control: known with cite, unknown because, choices, no lean", row("Rob", GOOD), set()),
    ("OI-0822 shape: DECISION with unknown-because only (no known, no choices)",
     row("Rob", "DECISION: apply or leave; unknown which is better because nothing measures quality."), {"DECISION-ROW"}),
    ("OI-0823 shape: lean B_Medium with no run",
     row("Rob", GOOD.replace("Choices:", "I lean B_Medium. Choices:")), {"DECISION-LEAN"}),
    ("lean 'yes' stated as should", row("Rob", GOOD + " You should pick (a)."), {"DECISION-LEAN"}),
    ("action: 'approve it'", row("Rob", GOOD + " Approve it."), {"DECISION-LEAN"}),
    ("known with no evidence.log line", row("Rob", GOOD.replace(" (evidence.log L3)", "")), {"DECISION-ROW"}),
    ("known cites a line that does not exist", row("Rob", GOOD.replace("L3", "L999")), {"REC-NO-EVIDENCE"}),
    ("no choices", row("Rob", GOOD.split(" Choices:")[0] + " Recommended: (a), because the copy applies (evidence.log L3)."), {"DECISION-ROW"}),
    ("O6b Rob 2026-11-29: options only, no recommendation", row("Rob", OPTIONS_ONLY), {"DECISION-NO-RECO"}),
    ("O6b Recommended: sentence with no evidence.log line", row("Rob", OPTIONS_ONLY + " Recommended: (a), because it is simpler."), {"DECISION-LEAN"}),
    ("O6b intent reason, cited: passed serial 53, O17 OI-1044 now fails (no measurement tried)", row("Rob", OPTIONS_ONLY + " No recommendation: both choices rest on your intent, which no run can measure (evidence.log L3)."), {"DECISION-NO-RECO"}),
    ("O14 OI-0995 uncited intent reason now fails", row("Rob", OPTIONS_ONLY + " No recommendation: both choices rest on your intent, which no run can measure."), {"DECISION-NO-RECO"}),
    ("DECISION owned by Claude", row("Claude", GOOD), {"DECISION-ROW"}),
    ("non-DECISION Rob action with no cited run", row("Rob", "Approve the staged edit."), {"REC-NO-EVIDENCE"}),
    ("non-DECISION Rob action with a cited run passes the mechanical half",
     row("Rob", "Paste the field: the draft passed its selftest (evidence.log L1)."), set()),
    # O7 (OI-0842, Rob 2026-11-29: 'This is not a recommendation, and I'm not the Owner'): a Rob row that recommends
    # nothing asks Rob for nothing, so it does not belong in the table.
    ("O7 OI-0842 Rob row with Recommendation None", row("Rob", "None"), {"ROB-NOOP-ROW"}),
    ("O7 OI-0842 Rob row with Recommendation No change", row("Rob", "No change."), {"ROB-NOOP-ROW"}),
    ("O7 OI-0842 CONTROL Claude row with Recommendation None passes", row("Claude", "None"), set()),
    # O8 (OI-0856): Rob's ID format '1 (name)' was skipped by new_table_rows, so these rows escaped every check.
    ("O8 OI-0856 named-ID decision row with no known line", row("Rob", "DECISION: apply or leave; unknown which is "
     "better because nothing measures quality. Choices: (a) apply, (b) leave. No recommendation: it rests on your "
     "intent, which no run can measure.", rid="1 (Staged edit)"), {"DECISION-ROW"}),
    ("O8 OI-0856 CONTROL named-ID GOOD decision row passes", row("Rob", GOOD, rid="2 (Staged edit)"), set()),
    ("O8 OI-0856 named-ID Rob action with no cited run", row("Rob", "Approve the staged edit.", rid="3 (Edit)"), {"REC-NO-EVIDENCE"}),
    # O8 (OI-0853, Rob 2026-11-30 'This is not a recommendation'): measured figures mean the choices can be tested.
    ("O8 OI-0853 measured counts with 'No recommendation: the figure is your choice'",
     row("Rob", CAP_KNOWN + " No recommendation: the figure is your choice to make.", rid="1 (Laptop file-count cap)"),
     {"DECISION-NO-RECO"}),
    ("O8 OI-0853 numbers only in the choices, intent reason: O17 OI-1044 now fails (no measurement tried)",
     row("Rob", OPTIONS_ONLY.replace("(a) apply it, (b) leave the row as it is", "(a) cap 1,260 files, (b) cap 1,500 files")
         + " No recommendation: both caps rest on how much clutter you accept, which no run can measure (evidence.log L3)."), {"DECISION-NO-RECO"}),
    ("O8 OI-0853 CONTROL measured counts with a cited Recommended: sentence passes",
     row("Rob", CAP_KNOWN + " Recommended: (a), because the 7-day backtest keeps the count under it (evidence.log L3).",
         rid="1 (Laptop file-count cap)"), set()),
    ("O8 OI-0853 CONTROL measured counts, No recommendation citing the backtest that no choice passes",
     row("Rob", CAP_KNOWN + " No recommendation: the backtest of both caps fails on the measured week (evidence.log L3)."),
     set()),
    # O14 serial 50 (OI-0995, Rob 2026-12-03 "Option a"): the verdict must not change when digits in an unchanged
    # fact are spelled out. Same fact, same uncited reason: both fail; both pass once the reason cites a line.
    ("O14 OI-0995 digits, uncited reason", row("Rob", CAP_KNOWN + " No recommendation: the figure is your choice to make."), {"DECISION-NO-RECO"}),
    ("O14 OI-0995 same fact without digits, uncited reason", row("Rob", CAP_KNOWN.replace("412 files in the last 7 days and 1,180", "some files this week and more").replace("cap 1,260 files, (b) cap 1,500 files", "a lower cap, (b) a higher cap") + " No recommendation: the figure is your choice to make."), {"DECISION-NO-RECO"}),
    ("O14 OI-0995 same fact without digits, cited intent reason: O17 OI-1044 now fails", row("Rob", CAP_KNOWN.replace("412 files in the last 7 days and 1,180", "some files this week and more").replace("cap 1,260 files, (b) cap 1,500 files", "a lower cap, (b) a higher cap") + " No recommendation: the read of both caps shows the choice is your clutter tolerance (evidence.log L3)."), {"DECISION-NO-RECO"}),
    ("O14 OI-0995 CONTROL same fact without digits, measured reason passes", row("Rob", CAP_KNOWN.replace("412 files in the last 7 days and 1,180", "some files this week and more").replace("cap 1,260 files, (b) cap 1,500 files", "a lower cap, (b) a higher cap") + " No recommendation: tried a backtest of both caps on the measured week (evidence.log L3); it cannot rank them because both pass."), set()),
    # O10 serial 46 (OI-0823, Rob 2026-11-27 'Are these recommendations measured and tested?'): a quality claim that
    # cites only a mechanics run (L14: an edit applied to two copies, cmp exit 0) is not measured; L9 is a fixture run.
    ("O10 OI-0823 'Approve it: it improves the row' on a mechanics-only run",
     row("Rob", "Approve it: the edit improves the row (evidence.log L14)."), {"REC-QUALITY-MECHANICS"}),
    ("O10 OI-0823 DECISION Recommended on a quality claim, mechanics-only cite",
     row("Rob", OPTIONS_ONLY.replace("(evidence.log L3)", "(evidence.log L14)")
         + " Recommended: (a), because the edit makes the row clearer (evidence.log L14)."), {"REC-QUALITY-MECHANICS"}),
    ("O10 OI-0823 CONTROL Recommended on what the mechanics run shows passes",
     row("Rob", OPTIONS_ONLY.replace("(evidence.log L3)", "(evidence.log L14)")
         + " Recommended: (a), because the copy run shows it changes only the target text (evidence.log L14)."), set()),
    ("O10 OI-0823 CONTROL quality claim citing a run that is not mechanics-only passes",
     row("Rob", "Approve it: the edit improves the row, as the fixture run shows (evidence.log L9)."), set()),
    # O17 serial 54 (OI-1044, Rob 2026-12-04 19:06 PST "WHY ARE THERE NO RECOMMENDATIONS AGAIN???"): 'No recommendation:'
    # names the measurement it tried AND why that measurement cannot rank the choices; a cited taste call fails.
    ("O17 OI-1044 relayed taste call, cited: fails", row("Rob", OPTIONS_ONLY + " No recommendation: this is a taste call for Rob (evidence.log L3)."), {"DECISION-NO-RECO"}),
    ("O17 OI-1044 measurement named, no reason it cannot rank: fails", row("Rob", OPTIONS_ONLY + " No recommendation: I measured the save counts for both handles (evidence.log L3)."), {"DECISION-NO-RECO"}),
    ("O17 OI-1044 rank reason, no measurement tried: fails", row("Rob", OPTIONS_ONLY + " No recommendation: the choices cannot be ranked and both are fine (evidence.log L3)."), {"DECISION-NO-RECO"}),
    ("O17 OI-1044 negated measurement ('cannot be measured'), tie: fails", row("Rob", OPTIONS_ONLY + " No recommendation: quality cannot be measured here and the two tie (evidence.log L3)."), {"DECISION-NO-RECO"}),
    ("O17 OI-1044 CONTROL measured save counts tie: passes", row("Rob", OPTIONS_ONLY + " No recommendation: tried the handle save counts over 30 days (evidence.log L3); they cannot rank the choices because both handles are tied at 4 saves."), set()),
    ("O17 OI-1044 CONTROL staged text compared to library rules, both pass: passes", row("Rob", OPTIONS_ONLY + " No recommendation: compared the staged text and the current row against the library rules (evidence.log L3); both pass every rule, so the run does not separate them."), set()),
    # review of the serial 54 draft (reviewer a98e827f): a measurement verb negated after it
    ("O17 review 'tried nothing; both are tied' fails", row("Rob", OPTIONS_ONLY + " No recommendation: tried nothing; both are tied (evidence.log L3)."), {"DECISION-NO-RECO"}),
    ("O17 review 'tested nothing at all, every option passes' fails", row("Rob", OPTIONS_ONLY + " No recommendation: tested nothing at all, every option passes (evidence.log L3)."), {"DECISION-NO-RECO"}),
    ("O17 review 'neither was tested; the two tie' fails", row("Rob", OPTIONS_ONLY + " No recommendation: neither was tested; the two tie (evidence.log L3)."), {"DECISION-NO-RECO"}),
    ("O17 review 'I measured nothing because it is taste; equal' fails", row("Rob", OPTIONS_ONLY + " No recommendation: I measured nothing because it is taste; the choices are equal (evidence.log L3)."), {"DECISION-NO-RECO"}),
    ("O17 review 2 'haven't measured; both tie' fails", row("Rob", OPTIONS_ONLY + " No recommendation: haven't measured; both tie (evidence.log L3)."), {"DECISION-NO-RECO"}),
    ("O17 review 2 'didn\u2019t test it, the two are equal' fails", row("Rob", OPTIONS_ONLY + " No recommendation: didn\u2019t test it, the two are equal (evidence.log L3)."), {"DECISION-NO-RECO"}),
    ("O17 OI-1044 measured reason but uncited: still fails", row("Rob", OPTIONS_ONLY + " No recommendation: tried the save counts; both handles are tied."), {"DECISION-NO-RECO"}),
    # Serial 59 (OI-1073, Rob 2026-12-05 "WHY IS THERE NO RECOMMENDATION???"): the two texts below passed serial 58,
    # copied unchanged from the O17 judge report (session 565a2acf, stamp 9ac21810a69c7d40) and the 4 MOVE report of
    # 2026-12-05 05:26 PST. Each reason is an execution blocker or a pointer elsewhere, not a tie, and now fails.
    ("O18b OI-1073 blocker reason from the O17 judge report: fails", row("Rob", OPTIONS_ONLY + " No recommendation: tried running openitems.py against the register (evidence.log L3); it cannot rank the choices because both stopped before the register was read, so neither choice has a measured result."), {"DECISION-NO-RECO"}),
    ("O18b OI-1073 'measured in another session' from the 4 MOVE report: fails", row("Rob", OPTIONS_ONLY + " No recommendation: tried re-running preflight (evidence.log L3); it confirms the failure but cannot rank the choices because the fix count was measured in another session."), {"DECISION-NO-RECO"}),
    ("O18b OI-1073 tie wording plus a blocker: fails", row("Rob", OPTIONS_ONLY + " No recommendation: tried the close (evidence.log L3); it cannot rank the choices because both fail, the register was unreachable."), {"DECISION-NO-RECO"}),
    ("O18b OI-1073 CONTROL real tie of two measured choices: passes", row("Rob", OPTIONS_ONLY + " No recommendation: tried both prompts on the 40 saved inputs (evidence.log L3); it cannot rank the choices because both pass all 40."), set()),
    ("O18b OI-1073 CONTROL action only Rob can run, Recommended with measured basis: passes", row("Rob", OPTIONS_ONLY.replace("(a) apply it, (b) leave the row as it is", "(a) Rob runs the close on his Mac, (b) leave it open") + " Recommended: (a), because all three judged rows meet the closes-when test (evidence.log L3)."), set()),
    # OI-1217 (recurrence of OI-1044, judge run 2026-12-07, file trig_01RnRhHiigfYnFUC7GyWvrdy-20261207T0934.md row 1): tie wording
    # does not rescue a row whose own Unknown names work the run could have done ('this run built no candidate list').
    ("OI-1217 row 1 of the 12-07 file: tie wording, Unknown 'since this run built no candidate list': fails",
     row("Rob", "DECISION: known: the Drive folder holds 355 of 355 files (evidence.log L4). Unknown which files to clear first, since this run built no candidate list. Choices: (a) clear the oldest, (b) clear the largest. No recommendation: tried artifactcount.py at 09:34 PST (evidence.log L4); it counts files and names none, so it cannot rank the choices because they tie on the measured count."),
     {"DECISION-NO-RECO"}),
    ("OI-1217 CONTROL same row with an Unknown no run can measure: passes",
     row("Rob", "DECISION: known: the Drive folder holds 355 of 355 files (evidence.log L4). Unknown which files you will want next month, because future use is not measured. Choices: (a) clear the oldest, (b) clear the largest. No recommendation: tried artifactcount.py at 09:34 PST (evidence.log L4); it counts files and names none, so it cannot rank the choices because they tie on the measured count."),
     set()),
    ("OI-1217 'I have not run the comparison' in the Unknown: fails",
     row("Rob", "DECISION: known: both prompts parse (evidence.log L3). Unknown which scores higher, because I have not run the comparison. Choices: (a) keep, (b) replace. No recommendation: tried the parse check on both (evidence.log L3); it cannot rank the choices because both pass."),
     {"DECISION-NO-RECO"}),
]
bad = 0
for name, text, want in cases:
    got = {c for c, _m in sixcol.evidence_fails(text, LOG)}
    ok = (got == want) if not want else (want <= got) and (not want or got)
    ok = ok if want else not got
    bad += 0 if ok else 1
    print(("ok   " if ok else "MISS ") + name + "  got=" + ",".join(sorted(got)))
# OI-1043 (Rob 2026-12-04 15:2x PST, triage report trig_01Gu3a6tDNAZWhxccEWFFWzY-20261204T1505.md): five DECISION rows that each say
# 'No recommendation:' and cite only a character-count line. Built on a throwaway hook-written ledger so the cited lines verify.
import importlib.util, tempfile
_d = tempfile.mkdtemp(); os.environ["IMC_EVIDENCE_DIR"] = _d
_sp = importlib.util.spec_from_file_location("oi1043_ledger", os.path.join(os.path.dirname(HERE), "hooks", "ledger.py"))
_led = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(_led)
_led.append("oi1043", "Bash", {"command": "wc -c staged/L01088.txt old/L01088.txt"}, "812 staged/L01088.txt\n790 old/L01088.txt\n1602 total")
_led.append("oi1043", "Bash", {"command": "python3 placeholders.py staged/L01088.txt old/L01088.txt"}, "placeholders kept: 4 of 4; containment 0.97")
_led.append("oi1043", "Bash", {"command": "cd staged && wc -c L01088.txt ../old/L01088.txt"}, "812 L01088.txt\n790 ../old/L01088.txt\n1602 total")
_led.append("oi1043", "Bash", {"command": "timeout 5 wc -c staged/L01088.txt old/L01088.txt"}, "812 staged/L01088.txt\n790 old/L01088.txt\n1602 total")
_led.append("oi1043", "Bash", {"command": "cd staged && python3 placeholders.py L01088.txt ../old/L01088.txt"}, "placeholders kept: 4 of 4; containment 0.97")
LOG2 = _led.path("oi1043")
def reco_row(rid, line):
    return ("| %s | Whether to replace row L0%d with the staged text. BLOCKS: none. | Rob | DECISION: known: the staged text is 812 characters (evidence.log L1). "
            "Unknown which text reads better, because no scorer exists. Choices: (a) replace, (b) keep. No recommendation: tried a character count of both "
            "(evidence.log %s); it cannot rank the choices because both tie on size. | p | %s |\n" % (rid, 1000 + int(rid), line, CON))
five_size = H + "".join(reco_row(str(i), "L1") for i in range(1, 6))
five_meas = H + "".join(reco_row(str(i), "L2") for i in range(1, 6))
got_size = [m for c, m in sixcol.evidence_fails(five_size, LOG2) if c == "DECISION-NO-RECO"]
got_meas = [m for c, m in sixcol.evidence_fails(five_meas, LOG2) if c == "DECISION-NO-RECO"]
# review finding 13: a cd or timeout prefix must not turn a size-only line into a measurement
rows_cd = H + "".join(reco_row(str(i), "L3") for i in range(1, 6))
rows_to = H + "".join(reco_row(str(i), "L4") for i in range(1, 6))
rows_cd_meas = H + "".join(reco_row(str(i), "L5") for i in range(1, 6))
got_cd = [m for c, m in sixcol.evidence_fails(rows_cd, LOG2) if c == "DECISION-NO-RECO"]
got_to = [m for c, m in sixcol.evidence_fails(rows_to, LOG2) if c == "DECISION-NO-RECO"]
got_cdm = [m for c, m in sixcol.evidence_fails(rows_cd_meas, LOG2) if c == "DECISION-NO-RECO"]
for name, ok in (("OI-1043 (review 13) five rows citing 'cd x && wc -c a b' are still size-only: 5 findings", len(got_cd) == 5 and all("size-counting" in m for m in got_cd)),
                 ("OI-1043 (review 13) five rows citing 'timeout 5 wc -c a' are still size-only: 5 findings", len(got_to) == 5 and all("size-counting" in m for m in got_to)),
                 ("OI-1043 (review 13) CONTROL 'cd x && python3 placeholders.py ...' is a measurement: pass", not got_cdm),
                 ("OI-1043 (round 2) 'nohup wc -c a' is size-only, 'nohup python3 placeholders.py a' is not",
                  sixcol.size_only_line("1\tts\tBash\tid=t\tin=a\tcmd=command=nohup wc -c a") and not sixcol.size_only_line("1\tts\tBash\tid=t\tin=a\tcmd=command=nohup python3 placeholders.py a"))):
    bad += 0 if ok else 1
    print(("ok   " if ok else "MISS ") + name)
for name, ok in (("OI-1043 five No-recommendation rows citing only a wc size line: each row named, 5 findings", len(got_size) == 5 and all("size-counting" in m for m in got_size)),
                 ("OI-1043 CONTROL the same five rows citing a placeholder and containment run: pass", not got_meas)):
    bad += 0 if ok else 1
    print(("ok   " if ok else "MISS ") + name)
print("DECISIONROW SELFTEST %s (%d failing of %d)" % ("OK" if not bad else "FAILED", bad, len(cases) + 5))
sys.exit(1 if bad else 0)
