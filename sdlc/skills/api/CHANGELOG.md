# api — skill changelog

Maintainer-facing history for `SKILL.md`. Never loaded into an agent's
context. `/improve` reads it through `python lessons/collect_lessons.py
--delta <slug>/LSN-NNN` to judge whether a collected lesson predates its
fix, so each entry's one-line summary is the answer to "did a later
version address this?". Newest first; the top version must equal the
`skill_version` at the end of `SKILL.md` (`lint_skill_versions.py`).

## 1.21 (2026-12-24) — recommendations are checked against shared engineering principles

Before it recommends anything, the skill reads the new `prd/references/engineering-principles.md` (ledger IMP-347): seven rules, and an option that breaks one is never the recommended one. Pin: `prd/_smoke/recommendation_principles_lockstep_selftest.py` (it proves the file is reached, not that a recommendation changes).

## 1.20 (2026-12-23) — the validator parses with libyaml and writes UTF-8 whatever the console

Loader (ledger IMP-324): the validator parses with libyaml where installed and falls back to the pure-Python loader, whose error quotes the line, when it is not or when the parse fails. A tab that only the pure-Python loader refused now passes. Pin: `lint_output_style.py`.

Streams (ledger IMP-336): stdout and stderr are UTF-8 whatever the console's code page. One arrow in a warning used to turn exit 0 into exit 1 on a cp1252 console. Pins: `lint_output_style.py`, `lint_selftest.py`.

## 1.19 (2026-11-01) — the findings drain never caps what the user confirmed; past 3 unprompted sightings it asks once instead of dropping

Phase 8 findings drain: user-confirmed notes and `upstream_incomplete` are never capped; past 3 other sightings the close asks once (record all | first 3 | none) with the notes listed in the question; on EXIT, or when it cannot ask, it records them all. 'Unless one is blocking' is gone: FINDINGS has no such severity, and it left a fourth note with no stated fate (ledger IMP-296; pin `repair/_smoke/findings_drain_cap_selftest.py`). `references/edge-cases.md` points at the drain.

## 1.18 (2026-10-02) — Phase 1 records the run baseline (`autocommit.py begin`) so the close commit takes every file the run touched

- Phase 1's opening line runs `python .claude/sdlc/autocommit.py begin --skill api` before the run's first write (helper absent or older → skip). The close commit (setup 1.31) then stages the run delta — every file under the project root changed since — beside the owned set, so a file the run writes outside the helper's table (a script, a worker report) is no longer left uncommitted. Folded into the existing Phase 1 lines; SKILL.md line count unchanged.

## 1.17 (2026-09-24) — The helper-resolution clause covers every `.claude/sdlc/<helper>.py` the file runs, not `docs_index.py` alone

- `SKILL.md` (ledger IMP-218): the Phase-2 clause reads "every `python .claude/sdlc/<helper>.py …` in this file (`docs_index.py` and the close-phase helpers alike) runs the copy `helper-resolution.md` picks once per run", so a lagging install runs the plugin's `statusboard.py`, `lessons.py` and `autocommit.py` at the close too - a run on a 0.9.16 install had drawn the old statusboard and would have stamped no verdicts. Pinned by `setup/_smoke/helper_resolution_selftest.py` arm 4.

## 1.16 (2026-09-22) — Phase 8 footer is one line; the closing bullet no longer claims a CLAUDE.md write

- Phase 8's row-omission footer (two paragraphs) became one line pointing at `reporting-to-the-user.md`, which states the rules in full (ledger IMP-181, AUTHORING §19); SKILL_LINE_CEILINGS lowered in `lint_context_budget.py`.
- `references/merge-validate.md`'s closing bullet no longer scripts a message claiming "CLAUDE.md pointer updated" and naming a hard-coded successor; it points at the Phase 8 close card, like prd's (ledger IMP-210, pinned by `lint_claude_md.py`'s whole-text arm and `lint_selftest.py`).

## 1.15 (2026-09-20) — Phase 8 commits the run when the project opted in (auto-commit, CLAUDE.md 20)

- New close step after `record-run`, before the card: `python .claude/sdlc/autocommit.py commit --skill api --invocation "<as typed>" --summary "<one line>"` (mechanics in `setup/references/auto-commit.md`), its one printed line as the card's new `Commit:` row; runs on every exit path, never a blocker. The restated self-review paragraph is now a pointer at `lessons-capture.md`, paying for the lines (AUTHORING §19 ceilings unchanged). Pinned by `setup/_smoke/autocommit_lockstep_selftest.py`.

## 1.14 (2026-09-19) — `--path` on an API__<resource>.yaml shard validates the family, and Phase 8 distinguishes own-toolchain

- `validate_all()` no longer applies the system API model to an `API__<resource>.yaml` shard given to `--path`: a shard path redirects to its `API.yaml` sibling and validates the whole family, mirroring test/task. Pinned by the `10_deferral_coverage/API__users.yaml` row (ledger IMP-199).
- Phase 8's index refresh distinguishes own-toolchain (marker present, no `docs_index` helper: run the project's own docs-hook command from `.claude/settings.json` and name it) from never-ran-setup (no marker: the only genuine no-op), per setup's helper-resolution.md; the statusboard sentence is unchanged. Pinned by setup's `_smoke/index_refresh_lockstep_selftest.py` (ledger IMP-200).

- The `Phase 3 (first step) — Repo evidence` block keeps only its skill-specific lines and a consumer-safe pointer (`${CLAUDE_SKILL_DIR}/../setup/references/repo-evidence.md`); the fifteen lines setup's canonical file already states are gone (14 lines shorter; the lint_context_budget ceiling follows). `lint_skill_paths.py` now flags a bare `sdlc/skills/<x>/references/<y>.md` path in shipped markdown (ledger IMP-181).

- Every cross-skill reference pointer in SKILL.md and references/ now uses the consumer-safe `${CLAUDE_SKILL_DIR}/../<skill>/references/<file>.md` form instead of a bare `sdlc/skills/...` path that resolves only in the plugin repository; `lint_skill_paths.py` holds it (ledger IMP-206).

- No shipped runtime file (SKILL.md, references/, assets/) carries a ledger-id citation any more: bare `(IMP-NNN)` / `(LSN-NNN)` parentheticals are gone, history sentences keep their rule and their reason without the ticket, close-card examples show the `LSN-NNN` placeholder; `lint_context_budget.py` counts IMP- and LSN- ids with a ceiling of 0 per skill (ledger IMP-182).

## 1.13 (2026-09-17) — Provider integrations are typed and traced to the PRD's INT ids, the theme runs for a CLI or library too, the reason-less non_api_features escape closes at a floor new writes actually stamp, and Phase 1 is the shared four-state trigger

Ledger IMP-011: `external_dependencies[]` entries are typed and carry `integration_ref: INT-NNN`, resolved against `PRD.integrations_required` the way arch's `check_int_binding` does — no second INT id family (the red team caught the draft minting one). The integrations theme runs even at `api_kind: none` (the 14-integration CLI that had to smuggle provider contracts into ARCH prose), and `applicability: not_applicable` is stamped only when the kind is none AND the list is empty. Blocking from `api_version` 2.0, warning below. Regression: `_smoke/14_integration_contracts_at_floor.yaml` (exit 1) / `15_…_below_floor.yaml` (exit 0). Ownership recorded for later: api's entry is the provider contract, arch's `external_contract` the realization pointer; codegen reads neither today.

Ledger IMP-129 (api half; the arch half ships in arch's own entry): `check_feature_coverage` honours a bare `non_api_features` entry only below `api_version` 2.0; the uncovered-FR error text and resource-discovery.md now point at the typed `deferrals` list instead of inviting the escape; `evals/grade.py` counts `deferrals[].id` as coverage (it read only the bare list, so a correct post-fix output would have graded red). The schema template stamps 2.0 and merge-validate.md says new writes do — the floor was dead code on every file the skill wrote while the template said "1.1". Regression: `_smoke/16_deferral_floor/` (exit 1); fixture 10 is the below-floor legacy form. The task-side reader of arch's list is IMP-176.

Ledger IMP-112 / IMP-173 / IMP-174 / IMP-016: Phase 1 is the five-line trigger every interview skill shares — `in_progress`; artifact present → scope the update per ux's upstream-reconciliation.md REFINE row, then merge; artifact ABSENT → restart-from-partial_answers or discard, never resume; no state file; an older `skill_version` → prd's edge-cases.md recipe. The counter stub in merge-validate.md and the stale-state restatement in edge-cases.md are pointers to that recipe, whose formula is max(state counter, highest id on disk — the canonical file and every `API__*` shard). Pinned by prd's `_smoke/resume_recipe_lockstep_selftest.py`.

## 1.12 (2026-09-16) — A stale upstream routes NEXT to `/sdlc:api --reconcile`, and the Phase 8 pointer-write prose is gone

Ledger IMP-127 and IMP-111. Regression: `_smoke/output_honesty_selftest.py` (fixture 11).

## 1.11 (2026-09-15) — Phase 2's upstream validator stops honour accepted deviance (`doctor.py --artifact`); a typed deferral with a malformed WRN id warns; `docs_index.py` calls run the copy `helper-resolution.md` picks

Ledger IMP-104, IMP-108, IMP-109 (2026-09-15 retro). Eval case 4 (phase-2-accepted-deviance) pins the gate on `evals/fixtures/accepted-deviance/`.

## 1.10 (2026-09-15) — Phase 7 stamps provenance through `docs_index.py --stamp` over every file read, `UX__<surface>.yaml` shards included, instead of a hand-written sha-only entry for the three canonicals

Ledger IMP-102 (aicf LSN-083, the arch lesson's sibling sweep): the write paragraph told the
agent to hand-write `{file, session_id, last_updated, sha256}` for PRD, UX and DATA-MODEL - a
sha-only stamp with no items map, so every `--drift` on API.yaml fell back to git or the
residue, and the UX__ shards this skill reads were never recorded. Same fix as arch 1.17; each
`API__<resource>.yaml` written this run is stamped the same way.

## 1.9 (2026-09-11) — `/sdlc:api --reconcile`: the upstream-change review alone, no interview; the `--drift` code fence no longer swallows the statusboard paragraph

New `Invocation dispatch` section (the skill took no arguments before).
`--reconcile` follows the canonical form in
`ux/references/upstream-reconciliation.md`: a new resource gets its
`API__<resource>.yaml` through the per-resource drill; another `api_kind` or
transport style is structural. The input-adequacy gate leaves out re-invoke
findings owed to `docs/API.yaml`, and the restated `Next:` procedure gains the
reconcile-chain rule. The "Refresh the statusboard" paragraph had been pasted
inside Phase 2's `--drift` bash fence, where it read as a command; it moves to
Phase 8.

## 1.8 (2026-09-04) — The typed-`WRN` note names `resolution` as REQUIRED once resolved

The typed-`WRN` note now lists `resolution` and says it is REQUIRED once
`status: resolved`. Without it `warning_item.py` forces the warning back to
`open`, so a warning the user believes they closed silently never leaves the
statusboard while the artifact still validates. Ledger IMP-027; regression
`lint_claude_md.py`.

## 1.7 (2026-09-02) — This skill no longer writes `CLAUDE.md`

This skill no longer writes `CLAUDE.md`. `set_claude_md_pointer.py` is deleted
and the `Write(CLAUDE.md)` grant is gone: `/sdlc:setup` owns that file and
writes one static `## SDLC Documents` block, so the per-skill bullet and its
`Last updated by … on <timestamp>` tail — rewritten on every run, read back by
nothing — are retired. Phase 8 now refreshes `docs/INDEX.yaml` **and**
`.claude/rules/sdlc-statusboard.md` instead. Warnings may be written in the
typed `WRN` form (`{id, text, kind, status, impact, refs?, defers?,
resolution?, resolved_on?}`, CLAUDE.md 2). `resolution` is REQUIRED once
`status: resolved` - without it `warning_item.py` forces the warning back to
`open`, so it silently never leaves the statusboard while the artifact still
validates. Legacy `"WRN-NNN: <text>"` strings stay valid forever and read as
`{kind: note, status: open, impact: local}`.

## 1.6 (2026-09-01) — Structural `deferrals` drive both coverage gates

pipeline-review pass: structural `deferrals: [{id, reason}]` drive both
coverage gates (a bare id in `non_api_features` still passes for one more
version and is reported); `internal: true` resources may keep empty trace lists
(waiver warned); validator gains the provenance-staleness WARNING and
absent-upstream honesty (never zeros as a pass); Phase 2 gains the
`docs_index.py --drift` upstream-drift check, the input-adequacy gate (open
findings + blocking PRD open questions) and the `--refs`-before-rename rule;
findings capture wired per CLAUDE.md 13 (`finding_notes` drain + auto-raised
`upstream_incomplete` at close, cap 3/run); state declares `lesson_notes` /
`finding_notes` / `delta_review` / `dropped_candidates` / `input_adequacy`;
sibling validator calls use `"${CLAUDE_SKILL_DIR}/../<skill>/"`; close card
computes a `Findings:` row and the open-findings Next rule. Regression:
`_smoke/10_deferral_coverage`, `_smoke/11_provenance_warning`,
`_smoke/output_honesty_selftest.py`.

## 1.5 (2026-09-01) — PRD 1.1 propagation: list-aware `api_kind` derivation

PRD 1.1 propagation: list-aware `api_kind` derivation; `errors.localisation`
pre-filled from PRD.internationalization; `auth_model: mtls` → `auth.schemes`;
glossary drives resource/operation naming; `localized_fields` DTO rule. Also:
`set_claude_md_pointer.py` keeps the consumer CLAUDE.md's own line endings (LF
or CRLF) on every write — it used to rewrite the whole file in the host's
newline on a timestamp-only update (ledger IMP-006, aicf/LSN-002; regression
sdlc/skills/task/_smoke/pointer_selftest.py runs every skill's copy).

## 1.4 (2026-09-01) — Self-review pointer de-drifted

self-review pointer de-drifted (the canonical questions live in
lessons-capture.md, no longer counted here) + `lesson_notes` drain wired at
close (CLAUDE.md 15, ledger IMP-002); per-resource approval drafts and the
announce recap ride inside the AskUserQuestion call (channel rule, ledger
IMP-005; regression: evals/evals.json case 3).

## 1.3 (2026-08-31) — Lessons capture wired (CLAUDE.md 15)

Lessons capture wired (CLAUDE.md 15): the `metrics` telemetry block rides along
in every state write, Phase 8 runs the close self-review from
`sdlc/skills/lesson/references/lessons-capture.md` and records the run via
`.claude/sdlc/lessons.py` (best-effort — an absent helper or non-zero exit
never blocks), and EXIT records `--outcome aborted`.

## 1.2 (2026-08-27) — Terminal output rewritten for the person running the pipeline

Terminal output rewritten for the person running the pipeline (CLAUDE.md 14):
three verdict tags (`[OK]` / `[DRAFT]` / `[FAIL]`, never `[OK]` above blocking
errors), one `WARNINGS` section that states it does not block, same-class
findings grouped into one line, internal ids and check codes moved out of the
message subject, and a closing `NEXT:` block naming the exact command. Phase 8
now ends with a close card the agent fills in — translated, never pasted
validator output.
