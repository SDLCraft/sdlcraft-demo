# lesson — skill changelog

Maintainer-facing history for `SKILL.md`. Never loaded into an agent's
context. `/improve` reads it through `python lessons/collect_lessons.py
--delta <slug>/LSN-NNN` to judge whether a collected lesson predates its
fix, so each entry's one-line summary is the answer to "did a later
version address this?". Newest first; the top version must equal the
`skill_version` at the end of `SKILL.md` (`lint_skill_versions.py`).

## 1.23 (2026-12-23) — the lessons helper parses with libyaml; closed lessons and old run records move to an archive

`lessons.py` parses with libyaml's loader where installed (ledger IMP-342), and the check that a lesson's file sits in another skill's folder takes that folder from the path itself instead of listing every skill for each lesson (ledger IMP-345). `record-run` reports `digest_unread`, the number of units recorded without the digest's receipt word (ledger IMP-341). Pins: `_smoke/lessons_selftest.py`, `_smoke/collect_selftest.py`.

Lessons archive (ledger IMP-343): `record-run` ends by moving finished lessons (closed, dated by a verdict, fix installed, and reported or never to be reported) to `.claude/skills-state/sdlc-archive/lessons-NNN.yaml`, and run records beyond the newest 50 to `lesson-runs-YYYY.yaml`. Next id, recurrence, `list`, `export`, `validate` and `reconcile` read both files; a lesson that recurs comes back to the queue. `lessons.py archive` does the move alone. On copies of two projects' queues: 401 KB to 49 KB, and 20 KB to 7 KB, nothing lost. Pins: `_smoke/lessons_selftest.py`, `_smoke/collect_selftest.py`.

## 1.22 (2026-11-01) — the close states the real staged set: queue, marker, the regenerated board files and what the run wrote after begin

Step 5 said 'only the lessons queue and the marker', which hid the run delta. The helper now owns the two board files regardless of `begin` (setup 1.34, ledger IMP-302). That one reported run skipped `begin` is inferred from a probe, not proven; the fix does not depend on the cause.

## 1.21 (2026-10-27) — `lessons.py add --occurrences N` records the distinct hits one report names (one sighting carrying `count`); a figure in evidence states what it counts

- lessons.py add --occurrences N (default 1): a fresh lesson records occurrences N plus one sighting carrying `count: N`; a repeat adds N and appends one sighting carrying N; the dry-run lines print the summed total. LESSONS.schema.yaml documents `sightings[].count`; the maintainer's collector reads it so a fresh N > 1 lesson is never flagged as recurred. references/lessons-capture.md: pass the distinct hits, retry without the flag on an older installed copy, and a number in evidence names what it counts and how it was measured. Ledger IMP-292; `_smoke/lessons_selftest.py` check_occurrences_flag.
- `_smoke/collect_selftest.py --only <check>` runs named checks alone and prints PARTIAL, never the full-pass line; `_smoke/collect_only_selftest.py` pins it. Ledger IMP-293.

## 1.20 (2026-10-02) — Phase 1 records the run baseline (`autocommit.py begin`) so the close commit takes every file the run touched

- Phase 1's opening line runs `python .claude/sdlc/autocommit.py begin --skill lesson` before the run's first write (helper absent or older → skip). The close commit (setup 1.31) then stages the run delta — every file under the project root changed since — beside the owned set, so a file the run writes outside the helper's table (a script, a worker report) is no longer left uncommitted. Folded into the existing Phase 1 lines; SKILL.md line count unchanged.

## 1.19 (2026-09-26) — A closed lesson absorbs a new report only on an exact anchor with related content; a near miss is recorded new with a typed `resembles` pointer; every recurrence records the version it happened at

- `lessons.py` `find_recurrence` (ledger IMP-221, aicf LSN-120: a new observation merged into the fixed LSN-053 on a 50% anchor match): an OPEN lesson still absorbs a repeat on the fuzzy score alone; a CLOSED one (resolved / wontfix / dismissed) only on an exact normalized `where.anchor` AND content (detail + summary, anchor excluded) reaching the propose bar - an exact coarse anchor alone already clears the strong bar. A merge into a closed lesson prints "this reopens LSN-NNN - fixed in X by IMP-NNN"; a near miss is recorded as a new lesson carrying `resembles: {lsn_id, imp_id, fixed_in}` and a printed note, and the collector lists it among the REOPEN candidates. Pinned by `_smoke/lessons_selftest.py` (recurrence-merge arms, including the coarse-anchor case).
- `lessons.py` `stamp_recurrence` (ledger IMP-231, aicf LSN-100 dated at its first sighting across a fix): each recurrence appends `sightings: [{at, plugin_version, installed_version, skill_version}]` (newest last, capped at 5); the top-level versions stay the first sighting's. The maintainer's collector reads the newest sighting for the delta flag and the REOPEN line, says "unknown" when a repeat carries none, and its relay fold unions `sightings` and keeps `last_seen_at`. `LESSONS.schema.yaml` documents both optional fields; no queue version bump. Pinned by `_smoke/lessons_selftest.py` and `_smoke/collect_selftest.py`.

## 1.18 (2026-09-24) — A queue a newer plugin wrote is refused in one line (exit 4), never blamed: `lessons_file_version` moves to "2" and every write site compares it; the `Verdicts:` line names the stamped and reopened ids; `list --json`

- `lessons.py`: `LESSONS_FILE_VERSION = "2"`, stamped by every write (an older queue is upgraded on its first write). `file_version_ahead` runs first in `validate`, `record-run`, `add`, `reconcile` and the delivery flush: a queue whose version is ahead of the helper's gets ONE line naming the two versions and `/sdlc:setup`, exit 4, nothing checked, nothing written - never a MUST FIX list, never "the maintainer's collector would refuse it" (the 0.9.16 copy installed in a project printed 109 of those on the queue 0.9.17 had stamped; ledger IMP-214). At the same version an unknown status is still the schema violation it was. Fixture `_smoke/09_newer_file_version.yaml` (expect 4); `lessons_selftest.py` file-version arm; `collect_lessons.py queue_errors` accepts a newer report unchecked and prints `newer_report_line` (`collect_selftest.py check_newer_report`).
- `SKILL.md` (ledger IMP-218): the commit step's helper line says every `python .claude/sdlc/<helper>.py` in the file runs the copy `helper-resolution.md` picks once per run (this skill's own `lessons.py` is always the plugin's).
- `reconcile` / `record-run`'s `Verdicts:` line names every stamped id beside its verdict and every reopened id with its `imp_id`, `fixed_in`, last-seen date and report count - a bare "1 left open" sent the reader into the queue to find which lesson to reopen (ledger IMP-219). `list --json` prints the matching lesson dicts, verdict fields included, so a project's own join reads that instead of the queue YAML. Pinned in `lessons_selftest.py` (verdicts arm).

## 1.17 (2026-09-22) — The maintainer's verdict comes back to the project: `reconcile` stamps status/imp_id/fixed_in from the plugin's shipped VERDICTS.yaml at every close, a recurrence of a resolved lesson reopens it, and `list` shows the verdict beside each id

- `lessons.py`: `LESSON_STATUSES` grows to open | collected | triaged | resolved | wontfix | dismissed; three optional fields `imp_id`, `fixed_in`, `verdict_at` (LESSONS.schema.yaml documents them; `validate` type-checks them and refuses an unknown status - fixtures `_smoke/07_verdicts.yaml` and `08_bad_verdict.yaml`). New `reconcile [--plugin-root]` reads `<plugin>/skills/lesson/VERDICTS.yaml`, matches rows on the marker's `project_uuid` / `project_id` or the legacy path hash, and stamps through one `apply_verdict` rule shared with the maintainer's `collect_lessons.py --mark`: idempotent, touches only named lessons, never re-closes a lesson that recurred after the very verdict it records (a newer fix does). `record-run` calls it at every close and prints one `Verdicts:` line when anything changed. `stamp_recurrence` sets a resolved / wontfix / dismissed lesson back to `open` and keeps the verdict fields - the reopen signal. `list` prints `[triaged IMP-041]`, `[resolved 0.9.8]`, `[resolved 0.9.17 - not installed]`, `[wontfix IMP-039]`, `[dismissed]`, `[open again after 0.9.8]` and takes `--status`. Pinned by `_smoke/lessons_selftest.py` (verdicts arm).
- Collector side (`lessons/collect_lessons.py`): `--mark` maps LEDGER.yaml onto every registered repo's queue (resolved -> resolved + imp_id + fixed_in; open/verify/planned -> triaged; wontfix; dismissed; a duplicate follows `duplicate_of`), `_fold_resent` carries the reopen fields to the inbox copy, and the digest lists REOPEN candidates. New `lessons/export_verdicts.py` writes the shipped manifest (no slug, no title; `on` kept while a verdict is unchanged; `--check` for CI). Pinned by `_smoke/collect_selftest.py` (three new arms) and the repo-level `verdict_close_selftest.py`.
- `references/lessons-capture.md`: "Delivery is not triage" now says how the verdict arrives and that a repeat after the fix is a reopen, never a hand-set verdict.

## 1.16 (2026-09-20) — Step 5 commits the lessons queue when the project opted in (auto-commit, CLAUDE.md 20)

- Before the card: `python .claude/sdlc/autocommit.py commit --skill lesson --invocation "/sdlc:lesson" --summary "LSN-NNN recorded - <kind> in sdlc-<skill>"` — only the queue and the marker are staged, because this skill runs in ambient sessions and must never sweep a hand edit; the card gains a `Commit:` row. Pinned by `setup/_smoke/autocommit_lockstep_selftest.py`.

## 1.15 (2026-09-19) — Cross-skill lesson subjects cluster by their owning skill, and the collector's digest keeps a project's relay-pulled lessons

- `lessons.py`: `same_subject`/`similarity`/`find_recurrence` resolve a `where.file` prefixed with a DIFFERENT real skill folder to that folder's actual owner (`resolve_subject()`, reusing `find_prefix_skill`) whenever a plugin root is known - `cluster_lessons.py` and `cmd_add`'s own duplicate check both pass one now. Cross-skill prefixes resolve only when the plugin root is known (a skill run, or `--plugin-root`); with none, comparison stays own-skill-only as before. Pinned by `_smoke/lessons_selftest.py` (ledger IMP-179).
- `collect_lessons.py`: a project registered in `sources.yaml` AND reporting through the relay no longer loses its relay-pulled lessons from the digest (the local-source loop extends the per-slug list instead of overwriting it), and the backlog park heuristic no longer reads `deferred or <x>` as a park verb. Pinned by `_smoke/collect_selftest.py` (ledger IMP-201).

- No shipped runtime file (SKILL.md, references/, assets/) carries a ledger-id citation any more: bare `(IMP-NNN)` / `(LSN-NNN)` parentheticals are gone, history sentences keep their rule and their reason without the ticket, close-card examples show the `LSN-NNN` placeholder; `lint_context_budget.py` counts IMP- and LSN- ids with a ceiling of 0 per skill (ledger IMP-182).

## 1.14 (2026-09-17) — A where.file prefixed with another skill's folder is owned by that skill: the hint names it and the collector dates it there

Ledger IMP-143. `find_prefix_skill()` recognises a where.file whose leading segment is ANOTHER real skill folder — only when the remainder exists on disk under it, so a repo's own `test/` directory is never mistaken for the test skill — and `lesson_hints` names that owner instead of the alphabetically-first basename match. `lessons/collect_lessons.py`'s `version_delta` keys `path` / `exists_now` / `commits` / `changed` on the owner, and its changelog half prints the OWNER's entries dated after the commit that introduced the lesson's plugin version — never "since <the reporting skill's version>" against the owner's unrelated scale — with the two print lines labelled by the owner's name; byte-identical rendering when owner and skill coincide. Two new selftest arms (`lessons_selftest.py`, `collect_selftest.py`), red at 1.13. The clustering half (`same_subject` compares the filed skill before any prefix is stripped) is IMP-179, open.

## 1.13 (2026-09-17) — An ambient lesson about code's never-re-stamped ledger records the installed footer beside the state's version instead of trusting the state alone, and a run only claims an upgrade that happened inside it

Ledger IMP-144 (narrows IMP-095). `cmd_add`'s ambient path compares a LEDGER-shaped foreign state (code's, the one shape that never re-stamps itself between a plugin upgrade and the next run) to that skill's installed footer: `skill_version` stays the state's value — what wrote the artifacts the session observed, so `--delta` keeps showing a later fix instead of hiding it — and a new `footer_skill_version` plus a distinct Check line (`ambient_ledger_footer_note`) record the skew. A flat or sharded foreign state keeps trusting its own re-stamped number (the pinned prd case is untouched). `record-run`'s `skill_version_at_start` reads only a migration whose `at` falls inside this run and is omitted when none does. LESSONS.schema.yaml and lessons-capture.md carry the ledger-shape carve-out; a blanket footer-compare is the wrong simplification. Three new `_smoke/lessons_selftest.py` arms, red at 1.12.

## 1.12 (2026-09-16) — The two files this helper generates are written LF, so a consent answer no longer flips a repository's line endings

Ledger IMP-116, the lessons half.

Both files this helper writes are generated wholesale by the plugin rather than authored by the consumer, so they are pinned LF. Answering the telemetry consent question used to rewrite the marker with the host's native endings, which on Windows turned a repository that pins LF into a whole-file diff plus a warning from git — and because the marker is only rewritten when its content changes, nothing else would ever have healed it.

The rule this follows is an ownership split rather than a single idiom: the plugin's own generated files are LF, and a file the consumer authors keeps whatever endings it already has, detected from its bytes. The earlier design applied one uniform "preserve what is there" rule, which would have frozen the existing CRLF in exactly the file the plugin fully owns.

Regression: the line-ending case in `_smoke/lessons_selftest.py`, whose glob now covers the generated `.json` files and which compares bytes before and after rather than asserting CRLF is absent — the absent-CRLF form passes on the pre-fix tree on any POSIX host and would have pinned nothing.

## 1.11 (2026-09-15) — Collector-side: the digest ends with the ledger's open / verify / planned items, ranked as `/improve` step 3 ranks, each with a `needs:` line (no analysis, six-key analysis in a v2 ledger, a regression never proven red, notes saying superseded/deferred); `--check-ledger` holds every `planned` item to the current review whatever its id

Ledger IMP-155: `/improve` never offered the backlog. The digest printed only
what the collect brought in, so the 36 items the 2026-09-15 retro minted
(IMP-107, 110..146) and the pre-loop items it reopened were invisible to every
run with "No new lessons this collect"; and the id-based cutoffs let a
below-cutoff item move to `planned` without the current review.

Collector-side (repo `lessons/`, pinned in `_smoke/collect_selftest.py`):

- `collect_lessons.py`: `_report_backlog` (called last in `digest()`),
  `backlog_rank_key`, `backlog_needs`, `BACKLOG_STATUSES`, `BACKLOG_ROWS`; the
  `NEXT:` line names the backlog; `_cutoff_reached` counts every `planned`
  item once the ledger names a cutoff.
- `lessons/LEDGER.schema.yaml`: the planned rule beside the two cutoffs.
  `lessons/LEDGER.yaml`: IMP-017 planned -> duplicate of IMP-132 (the retro's
  verdict). `.claude/skills/improve/SKILL.md` steps 1, 3, 3½ and the close
  card; `references/triage.md` "The backlog is triage input too"; improve eval
  case 6 + `grade_F`.
- Red before the fix: `collect_selftest.py` 10 assertions (7 `check_backlog`,
  3 planned-below-cutoff).

## 1.10 (2026-09-15) — Collector-side: `--check-ledger` requires the v2 review keys (`interactions`, `introduces`) and a red `regression.pre_fix` from `analysis_v2_from` on, and warns on a selftest outside `run_smoke.py`'s sweep and on resolved notes that never name the regression file; `--show` and the digest print `written by` (git blame at the lesson's version, quote-first, per release and ledger item); `cluster_lessons.py` matches the lessons of open items against prior remedies too

Ledger IMP-149, IMP-150, IMP-151 and IMP-152 - the 2026-09-15 retro's Task
2 (`lessons/retro/2026-09-15/NEXT-SESSION.md`): of 78 fixes reviewed at
HEAD 16 were sound; the misses were interactions and introduced copies the
six-key review never asked about, regressions never run pre-fix, a remedy
guard that was token similarity only, and notes that drifted from the diff.

Collector-side (repo `lessons/`, pinned in this skill's
`_smoke/collect_selftest.py` and `_smoke/cluster_selftest.py`):

- `collect_lessons.py`: `ANALYSIS_KEYS_V2`, `analysis_v2_required` (cutoff
  keys `analysis_v2_from` / `analysis_v2_from_version`), a bare "none"
  refused in a v2 key; `pre_fix_problem` (`{result: fail, how, at}`, smoke
  exempt); `swept_by_run_smoke` (per skill folder); the notes-name-the-
  regression-file warning; `written_by` / `written_by_lines` /
  `written_by_digest_line` with `release_of_commit` (the bump commit that
  carries a commit; unreleased; uncommitted) and `anchor_section`; `--show`
  and the digest print the attribution.
- `cluster_lessons.py`: the lessons of open / verify / planned items are
  matched against resolved remedies under their own header, `held_by` in
  `--json`.
- `lessons/LEDGER.schema.yaml`: the cutoff pair, the two keys,
  `regression.pre_fix`, `redteam`. `.claude/skills/improve/SKILL.md` (step
  3½ keys 7-8, the fork on every working set, step 4.1 `pre_fix`, step 5
  notes), `references/triage.md`, `references/eval-loop.md` (the pre-fix
  run), new `references/redteam.md`; improve eval case 5 + `grade_E`.
- Red before the fix: `collect_selftest.py` 11 v2 assertions and an
  `AttributeError` on `written_by`; `cluster_selftest.py` 3 assertions.

## 1.9 (2026-09-15) — `lessons.py record-run` prints a `Check:` line naming `/sdlc:setup` when the installed helpers lag the running plugin

Ledger IMP-108 (2026-09-15 retro). The run record already stored `installed_version`; nothing told the user. `_smoke/lessons_selftest.py` pins the line.
Collector-side (repo `lessons/`, pinned in this skill's `_smoke/collect_selftest.py`): a re-sent lesson updates its inbox copy's count, severity and evidence instead of being dropped, and a reused `lsn_id` for a different lesson is quarantined (IMP-040, reopened); the digest's free-text rate is `m of n` runs of the skill, flagged at >=3 runs and >=50% (IMP-105).

## 1.8 (2026-09-12) — `lessons.py` dates a run record, and a lesson about the running skill, from the SKILL.md footer when the state file lags it (the state's number kept as `state_skill_version`); a migrated run records `skill_version_at_start`

Ledger IMP-095. `add` and `record-run` read `skill_version` from the named skill's
state file as "what ran", but the code ledger records the version that CREATED it
and nothing re-stamps it: every code lesson and run the consumer sent carried 0.3
while the skill was at 0.14, so `collect_lessons.py --delta` could date none of
them. An interview state IS re-stamped (the resume migration sets it), but a run
that spans an upgrade then has two truthful numbers and nothing recorded which:
one 35-hour test run closed at 1.12/0.9.10 while the lesson raised inside it says
1.9/0.9.7, and its `resumes: 0` hides that anything moved. Inside a running
skill the footer is what executes NOW: `record-run` (always at a skill's close,
inside it) and an `add` whose `--skill` is `$CLAUDE_SKILL_DIR`'s skill date from
the footer, keep the state's number as `state_skill_version`, and print one
`Check:` line; an `add` about another skill still trusts that skill's state file
(the version whose behaviour it observed). `record-run` also records
`skill_version_at_start` from `state.migrations[0].from`. `LESSONS.schema.yaml`
documents both fields. Regression: `_smoke/lessons_selftest.py` (version-skew
section). The code half - Phase 1 re-stamps the ledger - ships as code 0.15.

## 1.7 (2026-09-09) — A `where.file` prefixed with its own skill folder is normalized everywhere, never read as gone

`lessons.py add` strips a leading `<skill>/` (or `sdlc/skills/<skill>/`) from
`--where-file` and says so in its `Check:` line; `lesson_hints` on a stored
prefixed path names the prefix instead of sending the author to another
skill; `same_subject` (clustering) and the collector's `version_delta`
(dating) see through it. Seven of one collect's 34 lessons had been dated
"gone at HEAD" and split from their twins. Ledger IMP-041; regression
`_smoke/lessons_selftest.py`, `_smoke/collect_selftest.py`,
`_smoke/cluster_selftest.py`.

## 1.6 (2026-09-09) — One defect, one lesson, and a report that stands

One defect, one lesson, and a report that stands on its own. `lessons.py add`
now folds a repeat of a defect already in the queue into that lesson
(`occurrences`, `first_seen_at`, `last_seen_at`, `sent_at` cleared so the new
count travels) instead of writing a second entry; `--allow-duplicate`
overrides. Matching is on skill + `where.file` + what the anchor, evidence and
summary name, and deliberately NOT on `kind`, which two reports of one defect
routinely disagree on. The delivered report — the maintainer's only copy once
the plugin is published — gains a stable `project_uuid` (minted once, survives
a repo move, no guessable preimage; the legacy path-hash `project_id` still
travels so earlier reports reconcile — the id is MORE opaque than before, never
less, which is why /sdlc:setup's consent notice can now promise the project's
name never travels), the `environment` that raised it, and a truncation rule
that gives up runs no travelling lesson references before ones it does.
`metrics` filtering moves from a fixed allowlist, which silently dropped every
key added after it was written, to a shape rule: numbers and flags travel,
strings and structures never do. Regressions: `_smoke/cluster_selftest.py` (the
real collected corpus, including two pairs the maintainer had grouped by hand),
`_smoke/06_recurrence.yaml`, `_smoke/lessons_selftest.py` ("the delivered
report" section).

## 1.5 (2026-09-04) — Proper lessons, checked not refused

Proper lessons, checked not refused. `lessons.py add` prints a `Check:` line
after `[OK]` when the entry looks improper (file not in the skill folder —
naming the folder that has it —, kind/file mismatch, placeholder text, a
blocker that stopped nothing) and gains `--dry-run`, which this skill's step 2
runs on the draft. Hints never reject: a capture refused at a skill's close
phase is simply lost, the installed helpers can be older than the plugin the
check runs against, and an ambient call has no plugin to check against at all.
`skill_version` falls back to the installed plugin's SKILL.md footer (setup
keeps no state, so 8 of the first 23 collected lessons carried none), and
`installed_version` records the marker when it lags the plugin, so the
maintainer dates a lesson from the older number. Regression
`_smoke/lessons_selftest.py` ("proper lessons" section); collector side in
`_smoke/collect_selftest.py`.

## 1.4 (2026-09-04) — `lessons.py add` stops hiding its enums

`lessons.py add` stops hiding its enums: `--kind`, `--severity`,
`--agent-action` and `--generalizes` list their values in `--help`, and one
call now reports every bad value it was given instead of one per round-trip.
The repo-side collector splits the free-text telemetry by what a high rate
actually means — a question that forbids free text, a real signal, one the
agent invented, or one with no suggested answers at all — so the maintainer
stops triaging false signals. Ledger IMP-026/IMP-038; regression
`_smoke/lessons_selftest.py` + `_smoke/collect_selftest.py`.

## 1.3 (2026-09-03) — Opt-in automatic delivery

opt-in automatic delivery. `lessons.py` gains `consent`, `export --out/--send`,
redaction on the way out (absolute paths, e-mail addresses, `container_id`, an
allowlist over `metrics`, and an opaque `project_id` instead of the directory
name) and a batching policy: a `blocker` mails at the next skill close,
everything else waits 7 days or 10 lessons, stamped `sent_at` so nothing is
sent twice. The close card gains a `Sharing:` row. Regressions:
`_smoke/lessons_selftest.py` (redaction, the `send_due` truth table, the
delivery round-trip against a stand-in relay).

## 1.2 (2026-09-02) — This skill never writes `CLAUDE.md`

This skill never writes `CLAUDE.md`. That file belongs to `/sdlc:setup`; a
caveat is a typed `WRN-NNN`, a spec defect an `FND-NNN`, a skill defect an
`LSN-NNN`, and all of them surface in the generated
`.claude/rules/sdlc-statusboard.md`.

## 1.1 (2026-09-01) — Never-interrupt capture (ledger IMP-002)

never-interrupt capture (ledger IMP-002): mid-run observations defer to the
running skill's `lesson_notes` and its close self-review; self-invocation is
ambient-only (in-flight guard above); harness bugs with no skill reliance route
to the close card's `Attention:` block, never a mid-run stop. `lessons.py
record-run` gains repeatable `--metric key=value` and explicit resumes
semantics (IMP-004). Regressions: `evals/evals.json` cases 9-11,
`_smoke/lessons_selftest.py`.

## 1.0 — Initial: one-confirmation LSN capture + `lessons.py` queue writer

Initial: one-confirmation LSN capture + `lessons.py` queue writer.
