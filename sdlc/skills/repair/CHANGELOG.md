# repair — skill changelog

Maintainer-facing history for `SKILL.md`. Never loaded into an agent's
context. `/improve` reads it through `python lessons/collect_lessons.py
--delta <slug>/LSN-NNN` to judge whether a collected lesson predates its
fix, so each entry's one-line summary is the answer to "did a later
version address this?". Newest first; the top version must equal the
`skill_version` at the end of `SKILL.md` (`lint_skill_versions.py`).

## 1.38 (2026-12-28) — a replaced value is swept for like a renamed one before a file is called unaffected; the plan gate works on a host that refuses previews; the history sweep hands code one evidence line per task

- Token sweep: a fix that REPLACES a quoted value (command, message, number) greps for the OLD one, and an unaffected file with a hit says `sweep <token>: N hits - why`. Stated alike in `SKILL.md`, `back-propagation.md` and `forward-propagation.md`, with a replaced value in the fix-report example; an artifact whose changed upstream item `--drift` marks as referenced or cited is stamped only after those cites were opened (ledger IMP-353). Pin: `_smoke/orchestration_selftest.py`.
- A refused `preview`: the question text carries compact aggregate rows and names `sdlc-repair/gate/plan.md`, which holds the whole plan, and the folder with the localize reports. `findings.py prune-run` knows that file and the adopt manifests as the skill's own (ledger IMP-359). Pins: `prd/_smoke/channel_rule_selftest.py`, `_smoke/prune_selftest.py`.
- History sweep, step 4: repair writes `sdlc-repair/adopt-<FND>.json`, one evidence line per task, instead of ordering a bulk acknowledgement by key class (ledger IMP-351). Pin: `code/_smoke/fingerprint_selftest.py`.

## 1.37 (2026-12-24) — the plan gate never recommends an option that breaks an engineering principle; a contract fix lists every caller as a site

Principles at the gate (ledger IMP-347): Phase 3 and `references/orchestration.md` say to read `prd/references/engineering-principles.md` again before the question is built, whoever wrote the option; both worker briefs carry a `PRINCIPLES:` row. The rejected recommendation behind this came from the session, not from a worker. Pin: `prd/_smoke/recommendation_principles_lockstep_selftest.py`.

Callers as sites (ledger IMP-346): a fix that changes what a work_unit returns or accepts lists each caller, because `--refs` folds them into one `internal_edges` entry. Pin: `arch/_smoke/caller_needs_selftest.py`.

## 1.36 (2026-12-23) — resolved findings move to an archive; an ended run's reports are pruned; Phase 2 runs one doctor sweep instead of two; the drain stamps by pair, also inside a mixed row

Findings archive (ledger IMP-339): `findings.py archive`, called at the start of a run, moves every `resolved` finding that no live entry names to `.claude/skills-state/sdlc-archive/findings-NNN.yaml` (200 ids per file). Every reader of history reads queue and archive together: next id, recurrence, `plan`, `list --id`, `list --status resolved`, `stats`, `reopen`, `validate_findings.py`, and doctor's watch on resolved findings. The queue is now written atomically. wontfix, duplicate and deferred entries stay live, because new reports are matched against them. On a copy of aicf's queue 758 of 854 findings moved, 5.3 MB to 184 KB. Pins: `_smoke/findings_selftest.py`, `_smoke/doctor_selftest.py`.

Run files (ledger IMP-340): `findings.py prune-run` removes the ended run's localize and fix reports from a closed list of names, keeps those a live finding cites, and names every folder it does not know without touching it. It replaces a sentence that asked the session to do it by hand. Neither verb runs under `--check` or while a repair run is in progress. Pin: `_smoke/prune_selftest.py`.

Both worker briefs say to read the rules file with the Read tool, never through the shell, whose output is cut (ledger IMP-341).

The localize brief names a scratch folder per cluster, since up to six localizers run at once (ledger IMP-331). Pin: `_smoke/orchestration_selftest.py`.

One sweep (ledger IMP-325): Phase 2 runs `doctor.py --docs-dir docs --emit-findings --provenance --json` once and reads the result from the snapshot file. It ran every validator twice before, about 15 minutes on aicf. Same queue, same report, same exit code. Pins: `_smoke/orchestration_selftest.py`, `_smoke/doctor_selftest.py`.

`bump_artifact.py`, `migrate_warnings.py` and every read in `findings.py` parse with libyaml where installed (ledger IMP-324); a broken file still quotes its line. `migrate_warnings.py` writes UTF-8 whatever the console's code page (ledger IMP-336). Pin: `lint_output_style.py`.

Drain by pair (ledger IMP-337): between waves every re-stamp-only pair is stamped, also one inside a mixed row, and the last drain leaves out those pairs instead of whole rows. An older installed `docs_index.py` writes no pair list; the row flag is used then. Pin: `_smoke/orchestration_selftest.py`.

## 1.35 (2026-11-15) — doctor parses each artifact once and Phase 5 re-runs it on the touched files only; history_scan.py finds change history in every artifact family and a stock is cleared by a reviewed sweep; a last-drain review owns the run's own stale pairs; a same-decision clause goes in located

doctor run time (ledger IMP-317): `doctor.py` parses each artifact once per run through libyaml's C loader (pure-Python fallback), with a whole-document cache keyed on path, mtime and size and cleared at the start of the provenance report. On a 15 MB corpus the provenance report went from 220 s to 4.2 s with identical stale, hint and reopen counts. Phase 5's per-finding re-run is `doctor.py --docs-dir docs --artifact <touched file> [--artifact ...] --provenance --json` - validators for the touched files, keys identical to `baseline_checks`, plus the pair diff - and the drain's is `--quick --provenance --json`, because the drain reads pair facts only and takes validator exits from the worker reports. Phase 2 keeps the full depth. Not changed here: Phase 2 still runs the full sweep twice (ledger IMP-325) and the artifact validators still load with pure-Python YAML (ledger IMP-324). Pins: `_smoke/doctor_selftest.py` (parse-count arms), `_smoke/orchestration_selftest.py` (both call forms on both sites).

Contract history (ledger IMP-282, reopened): new `history_scan.py` walks every artifact family with one pinned pattern and names each field by owner and token (`--census`, `--check`). `doctor.py` prints a warn-only count from it under `--provenance` only - never under a plain `--quick`, which parses nothing in-process - and the row stays out of `--warnings-as-findings`. The "strip a tag when you next edit that field, no bulk strip" remedy is gone: `references/forward-propagation.md` gains "History sweep" - a stock is cleared by ONE finding, each field rewritten to today's behaviour, the fact moved to the changelog, the rewrites reviewed by a second reader, the stale rows acked. Measured on a pre-sweep consumer corpus: 657 of 1,005 history-bearing contract leaves named (the old ARCH-only check saw 532), zero false positives on the swept copy. Known gap: lowercase lead-ins (`through v1.2`) are not matched. Not built, on the evidence: a gate on what a run adds (zero adds observed) and a mechanical stripper (4 of 1,005 leaves were pure tags). Pins: `_smoke/history_scan_selftest.py` (fixtures `_smoke/history_corpus/`), `_smoke/doctor_selftest.py`.

The run's own deltas (ledger IMP-321): Phase 2 records `docs_index.py --stale --json` pairs in a new state slot, `stale_pairs_at_start` (written once, never re-snapshotted on resume; `provenance_drift` and its pair-by-pair doctor diff are unchanged). At the LAST drain a new step lists stale pairs with the same command; a pair that is not `re-stamp only` and is absent from the slot is the run's own, and ONE read-only review worker (on the remembered localize model, fed `docs_index.py --drift <artifact>`) returns RESTAMP or OWED for each. RESTAMP pairs are stamped upstream-first with holds; an OWED pair becomes one triaged re-invoke finding per downstream artifact on the handoff chain - never through Admission, never a heal pass. `re-stamp only` is not widened. The review worker is not counted on the round card. Wording pin only: `_smoke/orchestration_selftest.py`.

Located versus beside (ledger IMP-323): the localize brief and the report-shape comments say a clause of the located symbol that the SAME decision settles goes in `located`, never `beside:`; the fix brief says a site inside the fixer's own located slice that its answered decision covers word for word is in scope of its edit and listed under `symbols_changed`. No fold outcome, no `same_act` key, Admission untouched: a same-rule instance at another site is still minted. Wording pin only: `_smoke/orchestration_selftest.py`.

## 1.34 (2026-11-10) — a fix report gains `unverified` for edits that landed unverified, routed by blocked_on and sequence_complete; the worker model is a remembered per-role setting (--localize-model / --fix-model, default opus) shown in the dispatch question

Fix report (ledger IMP-305): `blocked`, `relocated` and `duplicate` keep "touch no file"; the new fifth status `unverified` carries `owed_checks`, `phase` and `sequence_complete`. Drain step 5 routes it: a non-null `blocked_on` (a write error after an edit) stops the run as edge-cases already ruled; `sequence_complete: true` -> the session re-runs the owed checks in the foreground and writes `verified_at`; `false` -> the Resume row (RESUME FROM `phase`). Then the aggregate's remaining findings are re-dispatched. No phase threshold, since re-invoke mode never reslices. edge-cases' write-error bullet reports `unverified` after the first edit. Pin: `_smoke/orchestration_selftest.py`.

Worker model (ledger IMP-313): the dispatches no longer pin `model: "opus"` in prose. `--localize-model` / `--fix-model` (opus|sonnet) write `run_defaults.localize_model` / `fix_model`, resolved flag > remembered value > opus, per role, because the sonnet slips seen were fixer-only and localize is read-only and most of the spend. No fourth question: the model line rides in the dispatch question's text (the plan-gate summary when that question is skipped) and on the Workers: row. The sticky run_defaults schema names both keys. A malformed value is a one-line note and writes nothing. Pin: `_smoke/orchestration_selftest.py`.

forward-propagation.md (ledger IMP-310): the re-slice step says a test task's `<its TST id>: ` line follows too, and a line still holding the old text is printed as `prose_unfollowed` for a hand edit in the same pass. Pin: task `_smoke/12_reslice/reslice_selftest.py`.

findings.py / validate_findings.py (ledger IMP-314): load and dump use libyaml (CSafeLoader/CSafeDumper) when PyYAML has it, with the pure-Python path as the fallback. The queue dump is byte-identical. On a 711-finding queue a full CLI add went from 120 to 7.8 s, most of it the board redraw (see setup 1.35). Pin: `_smoke/findings_selftest.py` (loader and dumper class, counted, never timed).

## 1.33 (2026-11-01) — a note for a held downstream file is a re-invoke, and the surgical-handoff warning names the three destinations; localize reads a TASKS structural proposal against the task validator's pins and names a new file's owner

Handoff (ledger IMP-298): no new field and no closed-finding reader, since either lets a note outlive the tracking that guarantees someone reads it. `forward-propagation.md` gains 'A note for a held file is a re-invoke': run the surgical steps, then record `re-invoke` with the owed command and `sites_considered`. The warning names re-invoke, the bump summary its `--drift` quotes, and `resolution.summary` for reasoning no downstream file needs. Pin: `_smoke/findings_selftest.py`.

Localize (ledger IMP-299): the brief gains a `PINS:` row (the task validator's docstring; absent in the free edition). Step 3 1/2 names the row, never a path, because a `${CLAUDE_SKILL_DIR}` token resolves to nothing in a subagent. A broken pin follows the existing additive criteria. A new delivered file's owner goes in a `sites_considered_draft` row. Pin: `_smoke/orchestration_selftest.py`.

New cross-skill pin `_smoke/findings_drain_cap_selftest.py` holds the findings-drain clause (ledger IMP-296).

## 1.32 (2026-10-27) — a run converges: mid-run mints are admitted by what the fix had to read and the rest parked latent; one localize worker per findings.py cluster; finding severity; a checkpoint commit per located stage and a round card; plan keeps decided-together findings in one aggregate; the fixer prices its edit as a stale-set delta

- Convergence (orchestration.md `## Convergence`, the one definition of a round): a beside-defect inside the slice its worker had to read for its own fix joins this run; one reached by looking further is latent - `status: deferred` + `resolution.park_reason: latent`. Workers surface (`beside:` / `resighted:` report keys), never hunt. `rounds[]` in the state file; the round question's recommendation follows the latent rate (<= 1 work them now, > 1 park, two rounds above 1 the structural route). The SKILL intro states the designed scope. In-run healing of a defect the fix had to read is kept. Ledger IMP-275; pins in `_smoke/orchestration_selftest.py` (convergence section), eval case 18.
- `findings.py add` dedupes against a finding parked latent and prints `parked as FND-NNN` (counted as a re-sighting); the statusboard prints one parked-latent count line. Ledger IMP-275.
- Severity: optional `severity` (integrity | behavioural | cosmetic) on a finding - `findings.py add --severity`, the validator enum, FINDINGS.schema.yaml; unstamped reads as behavioural; repair's own mints are stamped and doctor stamps failed checks `integrity`; `findings.py list` prints each row's severity, a count line and takes `--status`; the dispatch call offers a no-walk defer for cosmetic findings. A lockstep arm in `_smoke/findings_selftest.py` holds every `findings.py` invocation and enum value in SKILL.md and references to the parser and the validator. Ledger IMP-276; fixtures `_smoke/25_severity_ok.yaml`, `26_bad_severity.yaml`.
- Localize per cluster: `findings.py cluster` (seed-and-grow over identifier tokens, cap 6, no transitive merge) and one localize worker per cluster, one report per member, a sharing cluster is never a duplicate claim; an ejected finding is re-clustered once at the next drain. Ledger IMP-278; `_smoke/findings_selftest.py` cluster arms, `_smoke/orchestration_selftest.py`, eval case 20.
- Checkpoints and the round card: `autocommit.py commit --skill repair --checkpoint` at every stage-wave drain after `doctor.py --quick` is green, with the drained findings' resolutions written first; the round card (workers per closed finding, host-reported worker context labelled not cost, built/stale) - no worker model change. Close-card prose lives once. Ledger IMP-277; `_smoke/orchestration_selftest.py`, setup `_smoke/autocommit_lockstep_selftest.py` arm 2b, eval case 19.
- forward-propagation.md: a seeded line follows when it equals the previous upstream text ignoring surrounding whitespace, as the re-slicer now does. Ledger IMP-281.
- Plan: a localize report's `decide_with: [FND-NNN]` keeps findings decided together in one aggregate (up to PLAN_CAP + 1; a larger linked set is reported unhonored), packed by overlap never by FND number; their decisions are asked as ONE question; an admitted mint naming `decide_with` joins that not-yet-dispatched aggregate; `plan --from` skips reports of findings no longer open (`skipped_reports`). The `cluster:` report key is gone (no reader). Ledger IMP-279, IMP-284; `_smoke/findings_selftest.py` plan_grouping_tests.
- Checkpoint cadence: one `--checkpoint` commit per located stage (the drain of a wave whose next wave has a different stage, or that ends the plan), not per wave - a collapsed write-set chain keeps waves one aggregate wide. The round card counts inline passes as workers and always prints workers per closed finding. Ledger IMP-277, IMP-279.
- Cluster tokens drop the artifact field-name vocabulary (`work_unit`, `interface_contract`, ...): a field name says where a defect is, not what it is. Ledger IMP-278.
- Pricing (forward-propagation.md): the fixer prices once, as the delta of `topo_order.py --scope <cid>` before its first edit and at step 8; nothing prices at localize; one unscoped run at a round's last drain feeds the round card's Build line and `rounds[]` records built/stale; no code skill or no code ledger = no price. Ledger IMP-280; `_smoke/orchestration_selftest.py` pricing section, eval case 21.
- forward-propagation.md step 1: a fix that edits a contract field carrying change history moves the tag's fact to `metadata.changelog` in the same edit. Ledger IMP-282.
- The checkpoint gate: commit only after the resolution write succeeded, when `findings.py list --open` names none of the drain's settled findings (`validate_findings.py` exits 0 while findings are open), as its own call, never chained after the write. Ledger IMP-277; `_smoke/orchestration_selftest.py` checkpoint-gate checks.
- Phase 6 sets `status: complete` before `lessons.py record-run`, so a completed run is recorded complete, not draft. Ledger IMP-285.

## 1.31 (2026-10-09) — `plan` never folds two findings on symbol + kind (possible duplicates stay together and the later fix worker reports `duplicate`); the fix-worker breadcrumb carries a once-written hash baseline and Resume classifies touched files by role

- `findings.py plan`: a same-artifact, same-symbol, same-kind pair is no longer folded into a duplicate (field_path is often the symbol's own address, so no name signal is evidence of one defect); the pair stays in one aggregate as `possible_duplicates: [{fnd, of, why}]`, `_split` keeps it in one part earlier id first, the plan table prints a "may be" note, the fix brief gains `CHECK FIRST`, and the fix report's STATUS gains `duplicate` + `duplicate_of`, which the Phase-6 write records (findings.py gains no subcommand; workers still never write the queue). A localizer's own `duplicate_of` still folds. Evals case 16 expects kept-apart. Ledger IMP-268; regression `_smoke/findings_selftest.py`.
- Fix-worker breadcrumb (references/orchestration.md): the brief's BREADCRUMB line points at the schema and carries `RESUME FROM`; `baseline` (every write-boundary file's `docs_index.py --hash`) is written once by the first worker and kept verbatim on resume; `files_written` uses the same hash (key `hash`); Resume classifies a touched file by role - a bump target is landed when a changelog line names the finding, a reslice target is re-checked with `reslice_embeds.py --check`, a stamp target with `docs_index.py --drift` - and never reads `git diff`. Bump summaries start `FND-NNN:` and reslice runs with `--by "sdlc-repair FND-NNN"` (references/forward-propagation.md). Ledger IMP-269; regression `_smoke/orchestration_selftest.py`.
- forward-/back-propagation: the TST `reads_outputs_of` producer field (test 1.29) is a token the walk reconciles and a source of derived test edges; the new-TST obligation is wired per checks 27/43/28. Ledger IMP-264.

## 1.30 (2026-10-04) — the token sweep keys an ADDED token on an existing sibling and a changed SHAPE on its old words; out-of-boundary hits get an `out_of_boundary` report slot and a drain re-grep instead of `unaffected`

- IMP-255 (aicf LSN-142): a fix that ADDS a member/field grepped the new name, which exists nowhere yet. `references/back-propagation.md`'s Token sweep (and the step-4 pointer in `forward-propagation.md`) now sweep the most distinctive existing sibling - the parent name too when every sibling is generic - and read each hit's ENCLOSING block (a YAML block list puts one member per line): a block naming two or more siblings is an enumeration the new member is missing from. A member whose SHAPE changes (type, arity, optionality) is swept on the old shape's own words (`triple`, `required`) - the residue LSN-143 reported. "REMOVES, RENAMES, or ADDS" kept verbatim. Pinned by `_smoke/findings_selftest.py` and evals case 17 (`fixtures/case17_added_member`, a stale YAML block list + a TST acceptance sentence).
- IMP-256 (aicf LSN-143): a fix worker's sweep hit outside its write boundary had no disposition and no report slot, so it was classed `unaffected`. Such a hit is never `unaffected`: the worker lists it under the new `out_of_boundary` report key and every key it grepped under `swept_tokens`; the between-waves drain (`references/orchestration.md`, and the SKILL.md drain clause at net zero lines) re-greps `swept_tokens` per report against that worker's own boundary and routes each outside hit by the existing owed-site rule - a pending aggregate's brief, else `Remaining:` with the finding left open - never re-dispatching the finding. Pinned by `_smoke/orchestration_selftest.py`.

## 1.29 (2026-10-02) — Phase 1 records the run baseline; the `sdlc-repair/` reports and any script the run writes are committed with it

- Reported by the user: the localize/fix reports (`sdlc-repair/localize/FND-xxx.yaml`) and the fix scripts a run wrote under `claude-scratchpad/` were left uncommitted. Phase 1 now runs `autocommit.py begin --skill repair` first (setup 1.31: the close commit stages every file changed since, and the helper owns the `sdlc-repair/` tree), and Phase 1's prune of the previous run's reports is committed as a deletion.
- `references/orchestration.md`: the layout paragraph and the fix brief send helper scripts to the system temp dir. SKILL.md line count unchanged.

## 1.28 (2026-10-01) — `findings.py plan` no longer hangs when located lists span several stages, and `findings.py add` stamps `recurrence_of` only on content overlap, not a symbol-name match

- `plan` (ledger IMP-242, aicf LSN-131, blocker): `order_waves` made an aggregate wait for another when any of its located paths ranked above any path the other writes. Two aggregates whose located lists spanned several stages therefore each waited for the other, and the unbounded fixpoint never terminated. That covered two disjoint unsplit aggregates as well as the reported split group.
  - A mutual wait is now ordered upstream-first INSIDE the cycle only, so every acyclic plan orders exactly as before.
  - The aggregate rank and `_split` share one per-report rank (`located_stage`, else the report's most-upstream located path).
  - The fixpoint is bounded.
  - `references/orchestration.md` Order says what a mutual wait costs: a re-stamp when `--stale` marks it re-stamp-only, otherwise a handoff row.
  - Regression: `_smoke/findings_selftest.py` plan arms, every CLI call under a 30 s timeout. They time out on the pre-fix tree and pin chain order and the acyclic order.
- `add` (ledger IMP-245, aicf LSN-134): `recurrence_of` was stamped on anchor (symbol or task) + kind alone. 0 of the 6 stamps in aicf's queue repeated the earlier defect.
  - A stamp now also needs content overlap: max(Jaccard of summary atoms, of summary+evidence atoms) with the anchor's own atoms removed, at least 0.35. Different field_paths veto it, and the best-overlapping prior wins.
  - A name-only match persists a non-stamping `resembles: FND-NNN` pointer and prints one note. `back-propagation.md` Step 5 reads it as "check whether it repeats", never as a reason to rank re-invoke first. `FINDINGS.schema.yaml` and `validate_findings.py` declare it.
  - Existing false stamps in consumer queues are left as they are (no unstamp verb).
  - Regression: `_smoke/findings_selftest.py` recurrence arms (a false pair, a near-copy true pair, a new-run-evidence true pair, the field_path veto, `resembles`).

## 1.27 (2026-09-29) — Additive mode orders its halves (author and stamp the mint's task, then `--tst` the TSTs the walk edited; `nothing to re-slice` is not a refresh); the fix-wave brief makes git read-only for a worker

- `references/forward-propagation.md` Additive step 3 + SKILL.md Phase 4 mixed-case paragraph (ledger IMP-237): after the mint's realizing task is authored and stamped, re-slice the edited TSTs with `reslice_embeds.py --tst`; `--tst` on the mint is a check and its "nothing to re-slice" is not a provenance refresh; step 4's `--all --check` is the proof. Pinned positionally by `_smoke/additive_stamp_selftest.py`.
- `references/orchestration.md` fix-wave brief (ledger IMP-234): git is read-only for a worker (status/diff/show/log); stash/checkout/restore/reset and every other tree-writing command are the session's. Pinned by `_smoke/orchestration_selftest.py`.
- `references/forward-propagation.md` step 3 (ledger IMP-232): a skipped stamp leaves an added TST the shard already cites marked `[referenced here]`, not `re-stamp only`.

## 1.26 (2026-09-28) — The localize wave's width is chosen and remembered (`--parallel N`, a dispatch question before wave 1, `run_defaults.parallel`, default 6); the fix wave runs one aggregate at a time

- `code`'s concurrency mechanic, ported to the one wave where independence is known in advance: localizers are read-only against a corpus nothing writes before the plan gate. `--parallel N` (1-8, clamped with a note) answers a new dispatch question and becomes the sticky `run_defaults.parallel` (+ `parallel_set_at`) in the state file, which Phase 1 carries into every new, restarted or discarded state file. Resolution order **flag > gate answer > remembered value > 6**: the never-chosen default is 6, not code's 1 (the maintainer's call; localizers are read-only). The question is skipped with the flag, with at most one finding to localize, and without the Agent tool; only a decided N writes the memory. It carries the provisional plan table as its `preview`.
- The fix wave no longer runs disjoint aggregates of one stage-wave side by side ("five in flight" is gone from both waves). A fixer's write boundary is disjoint by construction, but its reads are not: Phase 5 verification is family- and corpus-wide (validators glob every `__<slug>` sibling; crosscheck, `docs_index.py --check` and `--provenance` read everything), the index hook rewrites `docs/INDEX.yaml` and the statusboard whole on every edit, sibling additive fixes can mint the same id, and a provenance pair diff cannot tell a sibling's pair from its own. Rationale in `references/orchestration.md`, "Choosing N"; the Phase 5 regenerate line is marked as the session's.
- `findings.py plan --json` gains `max_wave_width` (the most disjoint aggregates any stage-wave holds), copied into `metrics` with `localize_concurrency`, so the case for a wider (sandboxed) fix wave is measured before anything is built. aicf run records at 1.23/1.24 showed `workers_dispatched` 0, 0 and 3 - the card's `Workers:` row now names N, its source and the effective value.
- Edge cases (`references/edge-cases.md`, "Remembered localize concurrency"); SKILL.md 825 -> 824 lines (model policy, the re-invoke close bullet and the resume paragraph tightened; ceiling lowered). Pinned by `_smoke/orchestration_selftest.py` (14 new assertions, red on 1.25) and `_smoke/findings_selftest.py` (`max_wave_width` arms, red on 1.25).

## 1.25 (2026-09-26) — doctor's "should be reopened" hint needs a drifted upstream in the finding's own touched families: an empty `artifacts_touched` suppresses it (and is counted), and the filter runs before the first mismatch is picked

- `doctor.py` `resolved_stale_registry` (ledger IMP-195, aicf LSN-100 recurring on 0.9.16 via FND-087): a legacy resolved re-invoke finding with an empty `artifacts_touched` no longer draws the unfiltered reopen hint - `--provenance` prints one count line naming the skipped findings and `--json` carries them under `provenance.reopen_hints_skipped`, never inside `provenance.stale`. The family filter now runs BEFORE the first drifted upstream is picked, so an unrelated drift listed earlier no longer hides the finding's own. Upgrade effect: a failing check that was held under such a legacy finding now mints its own finding. Pinned by `_smoke/doctor_selftest.py` (empty-touched and ordering arms).
- Phase 5 clearance and the drain's pre-existing test compare `doctor.py --provenance --json` stale PAIRS against the Phase 2 snapshot pair by pair; `docs_index.py --stale` is only the human read-out and the source of the `re-stamp only` label (ledger IMP-222, aicf LSN-111: 21 pairs vs 6 rows read as a total clearance twice). Same rule in `references/orchestration.md` "Between waves" and `references/forward-propagation.md`. Pinned by `_smoke/orchestration_selftest.py`.
- The writer side of a measured handoff (`references/forward-propagation.md`, and SKILL.md's compact restatement): a measured note states only the window it measured and never claims the receiving file's whole delta; "expect re-stamp only" only when that window IS the stamp window (ledger IMP-226; pinned by `ux/_smoke/handoff_scope_selftest.py`).
- The Phase 5 re-slice verification line (and its `references/forward-propagation.md` copy) names `--container <cid|TASKS>`, so a finding on the system task file has its command (ledger IMP-224; pinned by `task/_smoke/authoring_prose_selftest.py`).

## 1.24 (2026-09-24) — The helper-resolution clause covers every `.claude/sdlc/<helper>.py` the file runs, not `docs_index.py` alone

- `SKILL.md` (ledger IMP-218): the Phase-2 helper bullet reads "every `python .claude/sdlc/<helper>.py …` in this file (`docs_index.py` and the close-phase helpers alike) runs the copy `helper-resolution.md` picks once per run", so a lagging install runs the plugin's `statusboard.py`, `lessons.py` and `autocommit.py` at the close too - a run on a 0.9.16 install had drawn the old statusboard and would have stamped no verdicts. Pinned by `setup/_smoke/helper_resolution_selftest.py` arm 4.

## 1.23 (2026-09-22) — No shipped repair file cites a Pro-only skill by path, every guarded call is marked on its own line, and the edition boundary is a release gate

- `references/orchestration.md` (new in 1.22) and `references/forward-propagation.md` each named a `code` skill reference by path as a "why" citation. In the demo edition no `code` skill exists, so `release_build.py` refused the free build - after every gate had passed and both editions were built. Both citations now name the mechanism in words: a citation nothing executes carries no path (AUTHORING 17).
- Every command that reaches into `test`, `task` or `code` (SKILL.md Phase 4 steps 6 and 8 and the Phase 5 block; `forward-propagation.md` steps 6 and 8 and its verify block; `doctor.py`'s task-validator and crosscheck lookups) carries `edition-ok: <where the skip lives>` on its own line. The per-FILE `GUARDED` allowlist in `release_build.py` is gone: a new Pro-only reference in one of those files is refused unless the line itself is guarded, and a bare marker with nothing after the colon does not count.
- The check is a gate. The new repo-root `lint_editions.py` runs `release_build.edition_reference_problems` (one shared function, every spelling: `${CLAUDE_SKILL_DIR}/../`, bare `../` and `../../`, `SKILLS_DIR / "<skill>"`) on the source tree, listed in `GATES` and CLAUDE.md's Commands block, pinned by `lint_selftest.py`.

## 1.22 (2026-09-22) — A run works EVERY open finding: opus workers localize them in parallel, one plan gate orders the whole queue upstream-first into artifact aggregates, workers fix per aggregate, handoffs print once at close, and the card names what it did not reach

- The open set (every `open` + every `triaged` finding) is asserted in Phase 2 with `findings.py list --open` and re-asserted at every stage-wave drain; a run ends when nothing in it can still be worked, never at the first re-invoke handoff ("stop and print the exact downstream command sequence" is gone - a re-invoke records its commands in the worker's report and the session prints ONE consolidated chain at close). Already-rebuilt re-invoke findings (the doctor's `can be marked resolved` hints) close first.
- Two waves of workers (frontmatter gains `Agent`; both `model: "opus"`, five in flight, rolling, briefs carry paths): wave 1 localizes every finding read-only into `.claude/skills-state/sdlc-repair/localize/<FND>.yaml` (walk, mode, the four-part criterion, the ONE missing decision, the write set); wave 2 fixes per **aggregate** - the write sets that share an artifact, union-find, directory-aware, capped at five - inside a write boundary, serially per finding (the stamp discipline holds; `never interleave` is scoped inside an aggregate), with breadcrumbs (`inflight/`) and reports (`reports/`). Relocation and blocked protocols; inline fallback without the Agent tool. Mechanics in the new `references/orchestration.md`.
- Phase 3 is ONE plan gate: `findings.py plan --from <localize dir> --doctor-json <snapshot> --json` (new subcommand; provisional from queue fields without `--from`) builds aggregates and stage-waves ordered by the pipeline stage of the located artifact, upstream first, an aggregate downstream of another's write set waiting even when disjoint; the AskUserQuestion carries the whole table in the recommended option's preview with an extent ladder (all / first wave / first aggregate) and one question per missing decision, so a would-be re-invoke whose only gap is a decision this run can take is authored additively.
- Phase 5 gains the drain: per stage-wave, `doctor.py --quick` + `validate_findings.py`, and the session re-stamps every `re-stamp only` row (with holds) - a re-stamp-only hop is repair's, never a reconcile's.
- Phase 6 writes resolutions from the reports, never from memory; the card gains `Remaining:` (open findings not worked, with why), `Handoffs:` (count + first command of the consolidated chain) and `Workers:`; `Status:` rule 2 is "open findings were left unworked -> not finished", rule 4 requires every OPEN finding (not every finding WORKED) closed, parked or handed off; `Next:` routes an unworked open finding to `/sdlc:repair FND-…` BEFORE any owed re-run command.
- SKILL.md 847 -> 825 lines (ceiling lowered): the blast-radius checklist, token sweep and symbol-class table moved to `back-propagation.md` Step 3½ with the "At a glance" table; the resolution-write rules, the re-invoke chain example and the measured/inferred registers to `forward-propagation.md`; the sweep's labels and the regenerate rule to `edge-cases.md`.
- Pinned by `_smoke/orchestration_selftest.py` (registered), `_smoke/findings_selftest.py` (plan arms) and `evals/evals.json` case 16 (`evals/fixtures/case16_full_queue`).

## 1.21 (2026-09-20) — Phase 6 records the run before the card and commits the run when the project opted in (auto-commit, CLAUDE.md 20)

- `Record the run` and `status: complete` now precede `Close with the report` (the card's `Lessons:` row used to be printed before the lessons were recorded), followed by the new close step `python .claude/sdlc/autocommit.py commit --skill repair …` (mechanics in `setup/references/auto-commit.md`) and a `Commit:` row on the card; `--check` runs commit only what they emitted. Pinned by `setup/_smoke/autocommit_lockstep_selftest.py`.

## 1.20 (2026-09-19) — The doctor sets the child's UTF-8 env and never mints a tool crash as a finding, the reopen hint checks the finding's own touched family, and re-invoke resolutions gate artifacts_touched at findings_file_version 3

- `doctor.py` `run_bare` sets `PYTHONUTF8`/`PYTHONIOENCODING` in the CHILD's env (a validator printing a non-cp1252 character crashed instead of finishing); a check whose output carries a raw Python traceback is a tool crash - no finding minted, the check stays FAILED (exit 1, `--quick` red) and prints its own detail line under WHAT FAILED; `fallback_lines` no longer stays in the WARNINGS section forever after one WARNINGS header. Pinned by `_smoke/doctor_selftest.py` (ledger IMP-190).
- `doctor.py` `--provenance`'s "should be reopened" hint fires only when the drifted upstream's FAMILY (a shard and its system file count as one) is named in the resolved finding's own `resolution.artifacts_touched`; an empty `artifacts_touched` (legacy) keeps today's unfiltered hint silently. Unrelated drift no longer held under a closed finding mints its own finding on `--emit-findings` (`DEDUPE_STATUSES` excludes `resolved` on purpose). `validate_findings.py` gains a higher-floored check (`findings_file_version` 3): a re-invoke resolution with an empty `artifacts_touched` warns below the floor and errors at it - fixtures 21/22 (ledger IMP-195).
- `references/forward-propagation.md`'s surgical command list names `reslice_embeds.py --component <cid>/<component>` for a component-scoped test task (ledger IMP-197).

- `resolution.handoff[]` gains an optional `retired: [<token>, ...]` - the literal token(s) a fix removed or renamed, instead of an authored guess at which downstream items carry it; `validate_findings.py` warns on a malformed value and on a handoff note that enumerates two or more foreign TST-/TSK- ids with retirement wording and no `retired` list; `findings.py list --owed-by` carries it in text and `--json`; the writer rule sits in `forward-propagation.md` and Phase 6 (ledger IMP-193).
- `resolution.sites_considered` (one entry per artifact the forward-propagation checklist named: `{artifact, disposition: edited|resliced|unaffected|deferred, reason, how}`) persists the checklist; REQUIRED non-empty at `findings_file_version` 3 whenever `symbols_changed` is non-empty or `mode` is `re-invoke` (a surgical fix touching no symbol is exempt). The Token sweep fires on an ADDED field too. New `findings.py validate --upgrade` raises an existing queue to the current file version only when every gated check passes with zero warnings, and Phase 6 runs it - until now the floor was per file and nothing ever raised one. Fixtures 23/24 + `findings_selftest.py` (ledger IMP-196).

- Every cross-skill reference pointer in SKILL.md and references/ now uses the consumer-safe `${CLAUDE_SKILL_DIR}/../<skill>/references/<file>.md` form instead of a bare `sdlc/skills/...` path that resolves only in the plugin repository; `lint_skill_paths.py` holds it (ledger IMP-206).

- No shipped runtime file (SKILL.md, references/, assets/) carries a ledger-id citation any more: bare `(IMP-NNN)` / `(LSN-NNN)` parentheticals are gone, history sentences keep their rule and their reason without the ticket, close-card examples show the `LSN-NNN` placeholder; `lint_context_budget.py` counts IMP- and LSN- ids with a ceiling of 0 per skill (ledger IMP-182).

## 1.19 (2026-09-17) — A resolved finding can be reopened when its downstream never rebuilt, and a wontfix code-defect closure names the task to rebuild

Ledger IMP-158: `findings.py reopen FND-NNN` — mode-aware: a re-invoke finding returns to `triaged` with its resolution and recorded `downstream_rerun` kept; a surgical or additive one returns to `open` with the resolution stripped and `artifacts_touched` folded into an evidence line; the write is validated first. `doctor.py --provenance` gains a "should be reopened" hint (JSON key `reopenable`) for a RESOLVED re-invoke finding whose owed artifact is stale by the existing `docs_index --stale` comparison — worded as staleness, never as a cause — and merges that resolved-but-stale set into `emit_findings`' owed registry before its loop, so the failing check is HELD and the reopen hint is the only channel (it would otherwise have minted a second finding with no handoff). Regressions: `doctor_selftest.py` `resolved_reopen_tests` (a sharded reconcile command) and a `findings_selftest.py` reopen section, red at 1.18.

Ledger IMP-063 (repair half; code's `stale_task_findings()` join is in code 0.24): `resolution.located_stage: code` is ALLOWED on `status: wontfix` only — the closure where that value is honest — and a wontfix with `located_stage: code` and an empty `stale_tasks` WARNS (the closer forgot the task). back-propagation.md's "never localize to code" absolute gained its qualifier (walk the owner table first; only when every upstream contract states the fact correctly and the code alone diverges is the finding mis-raised) and SKILL.md Phases 2/3 say to name the owning task in `stale_tasks` — the channel code's plan gate reads. Fixtures `_smoke/19_wontfix_code_stale_tasks.yaml` (validates) and `20_wontfix_code_missing_stale_tasks.yaml` (warns). A status-agnostic join was rejected: an OPEN finding's stale_tasks is a plan for a spec nobody fixed yet.

## 1.18 (2026-09-17) — Localizing a lone dangling reference to a retired id now names both outcomes and the durable retired-id channel `--check` offers

Ledger IMP-177 (split from IMP-160's dossier). back-propagation.md's Step 3 said a single dangling reference to a legitimately retired id always means the referencing artifact holds a stale copy, while docs_index.py keeps a durable channel — `docs/INDEX.allow.yaml` `retired_ids` or the PRD's `metadata.retired_ids` — for a citation that is deliberate and is listed as "cited without a definition on purpose". The paragraph now names both outcomes, says the retiring changelog entry decides between them, and points at the channel. Pinned by a prose arm in `_smoke/doctor_selftest.py` (the two literal tokens, red at 1.17).

## 1.17 (2026-09-16) — Phase 6 stops prescribing closes this skill's own queue validator rejects, and the doctor blames the file the defect is actually in

Ledger IMP-131 and IMP-130, plus the doctor half of IMP-118.

**The section headed "write it right the first time" was the source of the rejected writes.** Phase 6 told the agent to park a surgical fix with an unverifiable hop as `triaged` with a resolution block — which the queue validator appends to `errors`, so it blocks at every queue version — and to leave a re-invoke `triaged` with an empty downstream list, which v2 refuses. A finding in that state now stays `open`, and partial surgical progress goes in `evidence`, the queue's bounded slot that `doctor.py`, the statusboard and the owed-by listing already read; the earlier design put it in a state-file key that no script in this repository parses. Phase 1's resume rule moved in the same pass and is asserted as a PAIR with Phase 6's status word, because those two drifting apart is what produced this item. Also: a v2-gated rule is described as blocking rather than warning, citing the validator's own gate note; a hard-coded rule count is gone (AUTHORING section 8); Phase 4 names the brief exception; and the Phase 3 gate states its precedence, with the additive criterion winning when it holds, because this skill's own text calls the recurrence default "never a refusal of the in-run modes, just a changed default".

**The doctor blamed the wrong file.** Accepted deviance and minted findings keyed on the crosscheck's target rather than the file the defect is located in, a per-line hold matched only extension-bearing names so a shard row was attributed to the system PRD, and a relative docs directory resolved against the working directory. All four are fixed at the reader. The fallback to the old key is **gated on the finding's own raised date**, not left permanent: an unconditional either-key match would have let a wontfix on the system file silence genuinely new shard defects, which is the accept-direction twin of the bug being fixed.

The installer's own-toolchain predicate had a second copy here that would have disagreed with it for exactly the projects that item is about; it now mirrors both installer signals and an arm pins the agreement.

**Additive mode owes a provenance stamp** (IMP-107). Its mechanics prescribed none, yet the canonical additive fix edits an upstream that a downstream shard is stamped against, so the Phase 5 staleness check exited 1 on a row the same block calls a missed stamp and routed to a reconcile that additive's own close says is not owed. An additive run AUTHORED the whole delta, so the stamp claim is true for it: additive's rule was the wrong side and is what moved. The stamp is prescribed under surgical step 5's existing rules, fresh pairs only, holding every other recorded upstream and reading the printout, upstream-first because other additive shapes stamp a chain. A bare instruction here would have re-opened the two items that exist precisely because an unqualified stamp forges a review. The verification prose also gained the re-stamp-only vocabulary its own verdicts already print.

**The doctor now asks the installer instead of keeping its own copy.** The follow-up pass on IMP-118 found the two predicates differed FOUR ways, not one: the doctor's copy lacked the read-only narrowing, so a strict check script was a generator to one side and a mere check to the other; it never read the local settings file, and called an entry point that accepts none, so the LIVE path missed a fork's hook too; the two produced different reason text, which is the label a consumer reads; and one did not strip a byte-order mark. The old agreement arm was green on that tree, comparing only truthiness across seven cases, none of which distinguished them. A green pin over a real disagreement is worse than no pin. The doctor now imports the installer's two-signal API through a cached never-raising loader, keeping a mirror only for the unreachable-installer path, and 15 cases compare each signal as an exact list.

Regressions: the new `_smoke/validator_contract_selftest.py` (11 assertions, red on HEAD) and `_smoke/additive_stamp_selftest.py` (6, with both guard assertions green before and after so the fix cannot pass by moving the wrong side), both registered in `_smoke/expected.yaml` and `run_smoke.py`; three cases in `_smoke/findings_selftest.py`; twelve in `_smoke/doctor_selftest.py`. Two stale descriptions of the old state in `references/edge-cases.md` were corrected in the same release, and the reconcile chain in `references/forward-propagation.md` now names the system file's own spelling rather than the bare form (IMP-145), alongside one site corrected for IMP-113.

## 1.16 (2026-09-16) — `bump_artifact.py` reads the whole changelog, `findings.py add` never drops a producer's finding, and `migrate_warnings.py` credits the skill that ran it

Ledger IMP-140, IMP-124. The bump refused any artifact whose FIRST changelog line was older than its version - which is also what an oldest-first list looks like, so a PRD carrying every line including the current one could not be repaired without `--force`. It now refuses only when no line names the version (a bump that never got its line) and reports an out-of-order list while prepending. `findings.py add` appends onto a queue that was already invalid (reporting the queue's own problem) while the doctor sweep keeps refusing it, lists every bad flag in one rejection, and enumerates `--kind` in `--help`. `migrate_warnings.py` derives `--by` from `$CLAUDE_SKILL_DIR` and then leaves the caller's own version bump alone. Regressions: `_smoke/bump_selftest.py`, `_smoke/findings_selftest.py`, `_smoke/migrate_selftest.py`.

## 1.15 (2026-09-15) — The close card has a Status: row saying whether repair's edits are done, what each finding still owes and who runs it; the Findings: row translates queue states instead of printing `triaged` / `downstream_rerun`, and Next: prints the first owed command with its position and terminus

Ledger IMP-154 (aicf LSN-087). The card counted findings in the queue's own
words ("1 triaged (awaiting re-invocation)", "1 re-invoke awaiting
downstream_rerun") and was one of three cards without a Status: row, so a run
that fixed every finding at its source read as unfinished beside a Next:
naming another skill. Phase 6 now holds one table from queue state to the
Findings: phrase (closed / still owes N re-runs / not closable / not verified /
parked), a first-match Status: procedure, and a Next: bullet per state that
keeps exactly one command on the row. Phase 2 (the IMP-077 label) and the
IMP-054 bullet point at the table instead of restating a literal. doctor.py's
"awaiting re-invocation per FND-NNN (<command>)" label is unchanged: it names
the command and is the shared owed-work label.

Paths: `SKILL.md` Phase 2 (doctor labels), Phase 6 (the IMP-054 bullet, the
card, "The `Findings:` and `Status:` rows", the Next: bullets). Pinned by
`lint_output_style.py` `lint_cards()` (a card template must carry Status: and
neither queue word, and so must a prose line that tells the agent what to
print on the card) - red on the pre-fix tree with 7 violations; behaviour
check `evals/evals.json` case 4, one added assertion.

## 1.14 (2026-09-15) — A defect the walk surfaces beside the one being fixed, whose decision this run can obtain, is minted and worked in THIS run: it joins the queue, Phase 1 re-reads the queue after each finding closes, and its gate offers *decide it now* at position 1; a later-run sibling only when the decision is not this run's to take

Ledger IMP-153 (aicf LSN-086). Phase 4's split clause sent the modelling
half of a finding - and any adjacent defect the walk surfaced - to a sibling
finding for a later run, against the same phase's "FIX IT in this run" rule,
while Phase 3 had no way back for a defect found after its gate; one project
overrode the agent at the gate. Criterion 2 is unchanged (a gate answer is
recorded in the new finding's `resolution.summary`, not in the additive
criterion), and there is no re-entry mid-Phase 4: a second fix between the
first's steps 1-4 and 5-8 would move bytes the first's stamp then claims as
reviewed (IMP-099/106), so the minted finding is worked after the current
one's Phase 5 by the existing per-finding loop. IMP-107 (additive never
stamps the downstream shard) sits in the adjacent sentence and is untouched.

Paths: `SKILL.md` Phase 1 ("The queue is re-read after every finding
closes"), Phase 4 (the split clause). Pinned by `evals/evals.json` case 15
with `evals/fixtures/case15_adjacent_defect/` (an ARCH shard with one staged
content finding and a planted, askable contradiction twelve lines below it;
the run must mint and resolve the second finding in the same run) - red on
the pre-fix skill.

## 1.13 (2026-09-15) — `references/accepted-deviance.md` is the one statement of the accepted-deviance rule; `doctor --artifact` warns when a wontfix `expected_count` finding was not applied; surgical step 5 holds every recorded upstream it did not review

Ledger IMP-104, IMP-106, IMP-108 (2026-09-15 retro).
- New `references/accepted-deviance.md`; arch/test/task point at it instead of three diverging copies. `doctor.py --artifact` lists a wontfix `expected_count` finding whose `detected_by` names no check it runs (in WARNINGS and as `unapplied_deviance` in `--json`); the registry key stays `(detected_by, file)`. `findings.py add` and `validate_findings.py` warn on `expected_count` without `detected_by`. Pinned: `_smoke/deviance_clause_selftest.py` (new, swept), doctor_selftest and findings_selftest arms.
- Surgical step 5 and `references/forward-propagation.md` pass `--hold-upstream` for every recorded upstream the run did not review, read the stamp's `re-stamped ...` lines before closing, and run the stamp through the helper resolver.

## 1.12 (2026-09-15) — Surgical step 5 stamps only a pair the Phase 2 snapshot showed fresh; a pre-existing stale pair is named on the close card and routed to its own reconcile, never stamped; `findings.py list --id` reads a finding a reconcile's delta cites

Ledger IMP-099 (aicf LSN-080): a stamp claims that every delta between the recorded upstream
and the current one was reviewed, and a repair reviews one finding's change. Step 5 (IMP-088)
said to stamp every hand-reconciled artifact and Phase 5 called a leftover `--stale` row a
missed stamp, so a pair that already owed an unreviewed reconcile was either forged or
mislabelled. Phase 2's `doctor.py --provenance --json` is now named the pre-run stale
snapshot; step 5 stamps only pairs absent from it and names a listed pair on the close card
with its owed reconcile in `Next:`; step 7 and the Phase 5 line read such a row as that
reconcile. `forward-propagation.md` states the principle once ("What a stamp claims").
Ledger IMP-101 (aicf LSN-082): `findings.py list --id FND-NNN` (repeatable) - what a
`--reconcile` run reads when an upstream changelog line cites a finding
(`_smoke/findings_selftest.py`). Regression for IMP-099: eval case 14
(`fixtures/case14_prestale_pair`).

## 1.11 (2026-09-12) — `doctor.py --artifact` runs one validator with the accepted-deviance registry applied; handoff notes carry `basis` (measured | inferred); the surgical sequence stamps hand-reconciled artifacts upstream-first BEFORE the re-slice and sweeps the corpus for a retired token

Ledger IMP-081 (aicf LSN-062 + LSN-063): the IMP-052 accepted-deviance clause
told test/task to consult `doctor.py --quick`, which runs only the cross-artifact
linter and reports nothing about a per-artifact validator; `--artifact FILE`
(repeatable) runs that one validator with the registry applied and answers
accepted-or-red (`_smoke/doctor_selftest.py`). IMP-082 (aicf LSN-064): a
`resolution.handoff` note was one string in one register, so a cold reconcile
took an analogical siting as a verified fact; every note now carries `basis:
measured | inferred` (warn-only when absent; `findings.py list --owed-by`
prints it; `_smoke/findings_selftest.py`). IMP-088 (aicf LSN-070 + LSN-073):
the surgical sequence never re-stamped the artifacts a run reconciled by hand,
and a stamp issued after the re-slice put the shard behind again for a
metadata-only write; steps 4-6 are now walk-by-hand, stamp upstream-first,
re-slice LAST, and `--stale` joins the verification block (eval case 12).
IMP-091 (aicf LSN-074): a fix that retires a named token had no sweep - the
reference graph cannot see sites that use a name that no longer exists; Phase 2
and step 4 grep the corpus for it and close every hit (eval case 13).

## 1.10 (2026-09-11) — Free edition: the surgical steps and Phase-5 lines that call `task`, `code` and `test` scripts are skipped, and said so, when those skills do not ship

The public free build ships setup through arch plus repair and lesson. A free
install has no task graph to re-slice or schedule, so surgical steps 3 and 7
(forward-propagation steps 4 and 7) and the test/task verification lines are
skipped with a note. A project still holding `docs/TASKS*.json` from an
earlier Pro install gets the owed re-slice named in `Attention:`, never a hand
edit. `doctor.py` already skipped the task linter when it was absent.

## 1.9 (2026-09-11) — A re-invoke leaves the walk's reasoning on disk (`resolution.handoff`) and prints every stage's `--reconcile`; the chain routes itself and returns to `/sdlc:repair FND-NNN` to close; `doctor.py` writes its default queue into the project that holds `--docs-dir`; a TASKS bump is a patch bump; a re-invoke's command sequence starts below the source

**A re-invoke starts below the source.** An eval run localized a missing
store-read unit to `ARCH__demo-api.yaml`, recorded only a warning there, and
routed the chain to `/sdlc:arch demo-api --reconcile` — copying Phase 4's
example, which began at arch. A reconcile reviews what moved upstream of its
artifact, so pointed at the file just localized it finds no delta and the
chain stalls at its first hop. Phase 4 now says the located artifact is always
edited in the run (a modelling choice inside it — which component owns a new
unit, its name — is a Phase 3 question), the printed sequence starts at the
first stage below the source, and the example names the file it is rooted in.

**doctor's queue path.** `--emit-findings` without a PATH resolved
`.claude/skills-state/sdlc-findings.yaml` against the working directory, so an
absolute `--docs-dir` run from anywhere else wrote the queue there — two eval
runners put one into the plugin tree. The default now resolves against the
parent of `--docs-dir`; an explicit PATH keeps its command-line meaning, and
the "written to" line names the project-relative path. `findings.py add`
redraws the statusboard of the queue's project, not the cwd's. Regression:
`doctor_selftest.py` sweeps from a foreign cwd.

**TASKS bumps are patch bumps.** Surgical step 2 and forward-propagation step
2 pass `bump_artifact.py --patch` for a TASKS file: its minor version gates
task checks (check 18 from 1.4), and a minor bump turned a green 1.3 graph red
in the 0.9.10 eval. The case4 eval fixture's PRD, ARCH.yaml and TEST-STRATEGY
files now validate, so a sweep over it reports only the planted defect.

Decided with the user 2026-09-11: repair keeps its boundary and never runs
another skill. Running the downstream reconciles inline was weighed and
rejected — those skills are not model-invocable, their state files and run
records would lose attribution, and a PRD-rooted chain can fan out past one
context window. What a fresh session lacked was the walk's reasoning, so that
now travels on disk: `resolution.handoff: [{artifact, key, note}]`
(FINDINGS.schema.yaml; validate_findings.py warns — never blocks — on a
non-re-invoke mode, a malformed entry, or a note addressed to a file nothing
owes). `findings.py` owns `SKILL_ARTIFACT` / `rerun_artifacts` /
`owed_artifacts` / `awaiting_registry` (moved from doctor.py, which aliases
them) and gains `list --owed-by docs/<file>`, which every `--reconcile` reads.
Re-invoke prints each stage's `--reconcile`, container-scoped; `Next:` is the
first command; the `FND-NNN` form closes a chain-end finding through
`doctor.py --provenance`'s `can be marked resolved` hint. Regression:
`_smoke/18_handoff.yaml`, `findings_selftest.py` (`--owed-by`, handoff
warnings).

## 1.8 (2026-09-10) — `doctor.py` matches accepted deviance by artifact file name and mints repo-relative paths, so a wontfix finding is honoured under `--docs-dir docs` and an absolute `--docs-dir` alike

The accepted-deviance registry keyed on `(detected_by, surfaced_at.file)` as
written and looked up `(check, target)` as invoked, so one wontfix
`expected_count` finding was honoured under `--docs-dir docs` and ignored
under an absolute path in the same session; findings the doctor minted under
the absolute form carried absolute `surfaced_at.file` / `suspected_source`
values a relative run could never accept. Both registries (accepted and
awaiting) now key on `artifact_key()` — the file name, unique within a docs
dir — and every minted entry's path goes through `project_relative()`
(repo-relative POSIX, resolved against the cwd then the docs dir's parent).
Regression: `_smoke/doctor_selftest.py` — a finding recorded as
`docs/PRD.yaml` is honoured for a check on an absolute, backslashed or
`../` target and vice versa; an absolute `--docs-dir` sweep reports the same
`failed` count as the relative one and mints only relative paths (ledger
IMP-078, aicf LSN-059).

## 1.7 (2026-09-10) — `doctor.py` labels a failure on an artifact an open re-invoke finding still owes as `awaiting re-invocation per FND-NNN` and never records it again

A re-invoke finding whose `downstream_rerun` has not run yet leaves its
downstream artifact red on every sweep in between, with a first defect line
that moves as the chain advances — so the summary-keyed dedupe never matched
and each sweep minted the known failure afresh (aicf FND-080 -> FND-085). The
doctor now reads the open|triaged re-invoke findings' owed artifacts (the
files their `downstream_rerun` commands rewrite, plus the targets of
propagation hops with no `verified_at`), labels a failing check on one of
them with the finding and its owed command, keeps the check red, records
nothing for it (`findings_awaiting` in `--json`), and when every failure is
owed prints the owed command as `NEXT:` instead of `/sdlc:repair`. Phase 2
says what to do with such a row. Ledger IMP-077 (aicf LSN-058);
`_smoke/doctor_selftest.py` (both channels, the verified-hop negative, the
text report).

## 1.6 (2026-09-10) — Third fix mode `additive`: a fully-determined new downstream item is authored in-run, never routed to re-invoke

Phase 3 offers *fix fully — author the new item(s) here* at position 1 when
the four-part criterion holds (purely additive, fully determined by the walk,
validator-provable, obligation chain closed in this run); Phase 4 states the
criterion and mechanics (`bump_artifact.py` every touched artifact, a new
task's embed copied from the source and proven by `reslice_embeds.py
--check`, `downstream_rerun: []`); a split finding is fixed half by half. The
findings schema and `validate_findings.py` gain `mode: additive` (v2: an
additive resolution that owes a re-run or records no downstream hop is
refused). Ledger IMP-060 (aicf LSN-019 + LSN-040); fixtures 16/17 + eval 11.

## 1.5 (2026-09-10) — `doctor.py` labels a FAIL row with the path the check ran on; the defect's file is a separate field

A validator that sweeps every sibling shard reports one shared error from
every invocation; relabelling each row with the file that error named printed
the same shard failing three times while the shards that actually ran
vanished. The row keeps its target, `located` (also in `--json`) names the
first defect's file, and the WHAT FAILED summary says both. Ledger IMP-069
(aicf LSN-047); `_smoke/doctor_selftest.py`.

## 1.4 (2026-09-09) — Phase 5 never regenerates a project-owned index; the doctor's fallback label says why; `hop: downstream`; Phase 6 states the queue's rules

Phase 5's regenerate line runs only through the project's installed
`docs_index.py` - absent means skip and say so, never the plugin's copy
(one project lost a 3000-line project-owned index); `doctor.py` derives the
read-only fallback's label from what is installed and names a
project-owned generator (IMP-043, aicf LSN-022/033/044; doctor_selftest +
evals case 8). FINDINGS `propagation.hop` gains `downstream` (IMP-047,
LSN-027; fixture 15). Phase 6 states the hop enum and the
duplicate_of/resolution compatibility rules (IMP-032, LSN-012; evals case
9) and never closes a re-invoke finding `resolved` with an empty
`downstream_rerun` at any queue version, counting it on the close card and
bumping a clean version-1 queue to 2 (IMP-054, LSN-045; evals case 10).

## 1.3 (2026-09-04) — `migrate_warnings.py` takes `--by <skill>`

`migrate_warnings.py` takes `--by <skill>`, so a conversion run by another
skill no longer credits `sdlc-repair` in that artifact's changelog; pair it
with `--no-bump` when the caller writes its own line. `located_stage` accepts
`brief` for a defect that lived in a hand-written upstream brief rather than in
any skill-authored artifact. Ledger IMP-030/IMP-031; regression
`_smoke/migrate_selftest.py` + `_smoke/14_brief_stage.yaml`.

## 1.2 (2026-09-02) — Never writes `CLAUDE.md` (it belongs to `/sdlc:setup`)

Never writes `CLAUDE.md` (it belongs to `/sdlc:setup`); ships `warning_item.py`
(the canonical typed-`WRN` parser every validator embeds) and
`migrate_warnings.py` (opt-in conversion of legacy warning strings); a `kind:
deferral` warning's `defers:` is now a structured coverage channel, and the
prose word-match is off at artifact version >= 2.0 (DATA-MODEL >= 3.0).

## 1.1 (2026-09-01) — Findings from every stage, plus a scripted surgical mode

Findings from every stage (`findings.py`, queue version 2, `--flag` intake);
scripted surgical mode (`bump_artifact.py` + `reslice_embeds.py`); blast-radius
checklist; doctor warning channel, accepted deviance and `--provenance`;
`--check --no-emit`; propagation hops; test-before-task re-invoke order; state
gains `baseline_checks` / `provenance_drift` / `lesson_notes`; EXIT records the
run.

## 1.0 — Initial

Initial.
