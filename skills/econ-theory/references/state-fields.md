## State Management

Initialize `state.json` from `assets/templates/state.json`. Update after every stage and gate.

**Two state files.** `state.json` holds pipeline position and researcher decisions. `verification_record.json` holds per-claim verification evidence and status; it is initialized from `assets/templates/verification_record.json` at Stage 6 and is defined in `references/prompts/verification-record.md`. `state.json → active_propositions` stays a list of claim IDs and indexes into the record. A workspace with no `verification_record.json` is read as every claim at `NOT VERIFIED`, so `--resume` on a workspace created before that file existed continues to work.

Key fields to maintain:
- `mode` — `"theory-development"` (default) or `"empirical-companion"`; set once at initialization from the `## Mode Routing` resolution in `SKILL.md` and never changed mid-run. A state file without this key is read as `"theory-development"`.
- `skill_version`, `skill_commit` — this skill's own release and the commit of the original pAI-Econ-claude it is based on, so a workspace can be attributed to the prompt revision that produced it. Copy both from `assets/version.json` when the file is created, here and in `verification_record.json`; the git history of the current folder is the paper's and says nothing about the skill. When resuming, keep the values already recorded.
- `verification_record` — relative path to the claim record, normally `"verification_record.json"`.
- `current_stage` — integer 0–10; update after each stage starts. Stage 0-EC is recorded as `"0-EC"` in `completed_stages` and leaves `current_stage` at 0.
- `stage_status` — `"in_progress"` | `"awaiting_hil"` | `"gate_failed"` | `"completed"`
- `completed_stages` — append stage name on completion
- `gate_results` — write `{"result": "<verdict>", "severity": "...", "reason": "..."}` per gate. The verdict is the one the gate gave, in its own words: `PASS`, `CONDITIONAL PASS`, `PASS WITH CORRECTIONS`, `FAIL` and so on
- `human_decisions` — record researcher responses at each HiL (including `hil_7a`, the Lean decision, and `hil_n1`, `hil_n2`, `hil_n3` when Stage 7b is entered)
- `caveats` — append when gate failure is overridden with caveat
- `numerical_simulation` — Stage 7b state: `decision` (`"YES"|"NO"|"PLAN_ONLY"|"CUSTOM"|null`), `plan_approved` (bool), `executed` (bool), `gate_4b` (verdict or null), `results_review` (HiL-N3 selections), `figures_authorized_for_manuscript` (`"main_text"|"appendix_only"|"none"|null`), `blocked_propositions` (proposition IDs blocked from Stage 10 by the Gate 4b counterexample rule)
- `lean_verification` — Stage 7a state: `decision` (`"SKIP"|"MAIN"|"SELECT"|null`), `environment` (`"AVAILABLE"|"ENVIRONMENT_UNAVAILABLE"|null`), `formalization_approved` (bool), `approved_by`, `claim_ids`, `status` (the Step 7a status vocabulary), `status_path` (normally `"verification/lean/lean_verification_status.json"`), `scope_note`. A state file without this key reads as `decision: null` and `status: "NOT_ATTEMPTED"`, so `--resume` on a workspace created before Stage 7a existed keeps working. After MAIN or SELECT, Stage 7a has ended, and HiL-N1 is next, when `environment` is `"ENVIRONMENT_UNAVAILABLE"`, when `outputs/lean_verification_report.md` exists, or when `logs/stage-log.md` has a `[STAGE 7a — Lean Verification]` entry or `SKIP LEAN VERIFICATION` at FORMALIZATION APPROVAL
- `empirical_companion` — `empirical-companion` mode state, inert in the default mode: `scope_locked` (bool), `scope_status` (`"LOCKED"|"REVISE"|null`), `target_hypotheses` (the H-labels from `empirical_scope.md`), `excluded_extensions`, `unmapped_propositions` (Gate EC check EC1), `underived_hypotheses` (Stage 7 / Gate 4 check EC-D)
- `gate_results.gate_ec` — Gate EC verdict; stays `null` in `theory-development` mode
- `gate_results.gate_4r` — Gate 4R verdict, one of `"PASS"`, `"FAIL"`, or `"NOT RUN — no revised claims"`. A state file without this key reads as `null`, and a resumed workspace without it that passed HiL-6 runs Gate 4R on its scope list before Stage 9
- `pdf_generation` — result of the last compile in `references/completion.md` step 3d: `"success"` | `"failed"` | `null` (not compiled yet)
- `finished` — set `true` in the last step of `references/completion.md`, never earlier

### Older Workspaces

A workspace made by an earlier version lacks the keys added since, and its run never met the gates and checkpoints behind them. For each missing key, take the first case that fits:

1. **Recorded elsewhere:** use that record and do not ask again. Look in `logs/stage-log.md` first; a gate also has its file under `gates/`. For `hil_7a`, look at `lean_verification.decision` and `outputs/formalization_audit.md` (it exists only if Lean was chosen). For `hil_n1`, look at `numerical_simulation.decision` and `outputs/numerical_simulation_decision.md`.
2. **Recorded nowhere, but a later step in `SKILL.md → Pipeline Overview` has a record** (HiL-N1 is later than HiL-7a, a gate later than its stage): the run went past this step before it existed. Stage 2a came with `gate_1b`, and Stage 3b with `gate_2b`: if the key is missing, treat the stage the same way. Do not go back or ask, and do not fill in a decision nobody made. Say in one line which steps this version added and that the researcher can still ask for them.
3. **Recorded nowhere, and nothing later is recorded:** this is the next step. Run it or ask as usual.

The Gate 4 status pass has no key in any version; its record is its log line. A run already past Stage 9 without one does it at `references/completion.md` step 1b.

This is about missing keys. A key that is present but `null` while later steps have records or outputs is a conflict: step 3 of `SKILL.md → Where to Continue`. So is a workspace with outputs from later stages and no record of any stage. A missing `gate_4r` follows its own rule above.

No `pdf_generation` key: earlier versions set `finished` before compiling, so `"finished": true` alone does not show that there is a PDF. If `finished` is `true` and `outputs/manuscript.pdf` exists, the run is finished: say so and change nothing. If `finished` is `true` and there is no PDF, follow **Resuming here** in `references/completion.md`.
