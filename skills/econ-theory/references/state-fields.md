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
- `lean_verification` — Stage 7a state: `decision` (`"SKIP"|"MAIN"|"SELECT"|null`), `environment` (`"AVAILABLE"|"ENVIRONMENT_UNAVAILABLE"|null`), `formalization_approved` (bool), `approved_by`, `claim_ids`, `status` (the Step 7a status vocabulary), `status_path` (normally `"verification/lean/lean_verification_status.json"`), `scope_note`. A state file without this key reads as `decision: null` and `status: "NOT_ATTEMPTED"`, so `--resume` on a workspace created before Stage 7a existed keeps working
- `empirical_companion` — `empirical-companion` mode state, inert in the default mode: `scope_locked` (bool), `scope_status` (`"LOCKED"|"REVISE"|null`), `target_hypotheses` (the H-labels from `empirical_scope.md`), `excluded_extensions`, `unmapped_propositions` (Gate EC check EC1), `underived_hypotheses` (Stage 7 / Gate 4 check EC-D)
- `gate_results.gate_ec` — Gate EC verdict; stays `null` in `theory-development` mode
- `gate_results.gate_4r` — Gate 4R verdict, one of `"PASS"`, `"FAIL"`, or `"NOT RUN — no revised claims"`. A state file without this key reads as `null`, and a resumed workspace without it that passed HiL-6 runs Gate 4R on its scope list before Stage 9
- `pdf_generation` — result of the last compile in `references/completion.md` step 3d: `"success"` | `"failed"` | `null` (not compiled yet)
- `finished` — set `true` in the last step of `references/completion.md`, never earlier
