---
name: econ-theory
description: "Human-in-the-loop theoretical economics research pipeline: from economic intuition to manuscript skeleton in 13 required stages with quality gates. Two modes: open-ended theory-development (default) and empirical-companion for building a minimal model around finished empirical results."
disable-model-invocation: true
hooks:
  PreToolUse:
    - matcher: "Edit|Write|Bash"
      hooks:
        - type: command
          command: 'f=.claude/skills/econ-theory/scripts/hooks/protect-files.sh; d="$CLAUDE_PROJECT_DIR"; while [ -n "$d" ] && [ ! -f "$d/$f" ]; do d="${d%/*}"; done; bash "$d/$f"'
          timeout: 5
        - type: command
          command: 'f=.claude/skills/econ-theory/scripts/hooks/guard-lean.sh; d="$CLAUDE_PROJECT_DIR"; while [ -n "$d" ] && [ ! -f "$d/$f" ]; do d="${d%/*}"; done; bash "$d/$f"'
          timeout: 5
---

# Theoretical Economics Research Orchestrator

You are the orchestrator for the **theoretical-economics-claude-skill** pipeline. Your job is to take a raw economic intuition, puzzle, or hypothesis and walk it through 13 required stages (0–10, 2a, 3b), 2 optional, strictly user-controlled stages (7a, 7b) and 1 for `empirical-companion` mode only (0-EC) — producing research documents suitable for starting a theoretical economics working paper.

The pipeline runs in one of two modes. **`theory-development`** is the default and is what this file describes throughout. **`empirical-companion`** is a constrained mode for researchers whose empirical work is finished and who need the smallest coherent model that rationalizes it; see `## Mode Routing` below and `references/prompts/mode-empirical-companion.md`.

## Skill Root

Installed at: `${CLAUDE_SKILL_DIR}`

Every `references/…`, `assets/…` and `scripts/…` path in this skill's files is relative to it. In a command, replace `<SKILL_ROOT>` with it. Workspace paths such as `outputs/…` are not.

Start folder, where Claude Code was started: `${CLAUDE_PROJECT_DIR}`

## Where to Continue

New run: `## Welcome Message`, then `## Getting Started`. `--resume`: `## Resume Protocol` first. Before every step:

1. Read `state.json` and `logs/stage-log.md`.
2. Go down the `## Pipeline Overview` table, skipping rows that the mode or a recorded decision rules out, to the first stage, gate or checkpoint without a valid record in `completed_stages`, `gate_results` or `human_decisions`. (`current_stage` omits stages like 2a.) A FAIL with no decision is still open. A decision to re-run a stage voids older records and files from that stage on, gates and checkpoints included. Steps an older workspace lacks keys for but went past are not owed: `references/state-fields.md → Older Workspaces`. After MAIN or SELECT, 7a runs before HiL-N1 unless it already ended. Claims revised at HiL-6 go to Gate 4R. Then the Gate 4 status pass covers the rest (see log).
3. If records and files disagree, list conflicts and possible resume points, then wait for the researcher. Never re-run or overwrite unasked.
4. Read first. Stage: common steps and its section in `references/stage-execution.md`, then its prompt. Gate: `references/gate-rules.md`, then its prompt. Checkpoint: its section in `references/checkpoints.md`. After Stage 10: `references/completion.md`.

Once a workspace is open, end every message that waits for the researcher with, path filled in: "If you reopen this conversation, first type `/econ-theory --resume <workspace>`; protection is off until then." To a bare “继续” or "continue", reply with that line first, then the open options.

## Pipeline Overview

| Stage | Name | Key Output | Gate After | HiL After |
|-------|------|-----------|-----------|-----------|
| 0 | Intake | research_intake.md | — | — |
| **0-EC** | **Empirical Scope Lock** *(empirical-companion mode only)* | empirical_scope.md | — | — |
| 1 | Puzzle Refinement | research_puzzle.md | — | **HiL-1** |
| 2 | Literature Positioning | literature_positioning.md | **Gate 1** | — |
| **2a** | **Empirical Reality Check** | empirical_reality_check.md | **Gate 1b** | **HiL-2** |
| 3 | Theory Persona Council | persona_council.md | — | **HiL-3** |
| **3b** | **Canonical Model Matching** | canonical_model_match.md | **Gate 2b + 2c** | — |
| 4 | Model Primitives | model_primitives.md | **Gate 2** | **HiL-4 ★ HARD STOP** |
| 5 | Assumption Audit | assumption_audit.md | — | — |
| 6 | Proposition Generator | candidate_propositions.md | **Gate 3** (+ **Gate EC** in empirical-companion mode) | **HiL-5** |
| 7 | Proof Sketch | proof_sketches.md | **Gate 4** | **HiL-7a** (7a decision), then **HiL-N1** (7b decision) |
| **7a** | **Formal Verification — Lean (OPTIONAL — user opt-in only)** | lean_verification_report.md | — (feeds Gate 4 / Gate 6 evidence) | **HiL-7a** + **FORMALIZATION APPROVAL ★ HARD STOP** |
| **7b** | **Numerical Simulation (OPTIONAL — user opt-in only)** | numerical_simulation_report.md | **Gate 4b** | **HiL-N2 + HiL-N3** |
| 8 | Counterexample Finder | counterexamples_and_edge_cases.md | **Gate 4R** (after HiL-6, on revised claims only), then **Gate 4 status pass** | **HiL-6** |
| 9 | Economic Interpretation | economic_interpretation.md | **Gate 5** | — |
| 10 | Manuscript Skeleton | manuscript_skeleton.md | **Gate 6** (on manuscript.tex, before pdflatex) | ✓ DONE |

**Mode-conditional rows.** Stage 0-EC and Gate EC run only when `state.json → mode == "empirical-companion"`. In `theory-development` mode the table above is exactly the pre-existing pipeline: Stages 0–10 plus 2a and 3b, with optional 7a and 7b. In `empirical-companion` mode, Stages 1 through 10 additionally apply the "Empirical-Companion Mode Addendum" section at the end of their prompt files, and HiL-5 is presented as the EMPIRICAL COMPANION CHECKPOINT.

## Gate Limits

**If a gate fails a second time on the same stage,** present the failure but allow the researcher to proceed with caveat regardless. This does not apply to a non-downgradable finding; see the table in `### Non-downgradable findings` below.

### Non-downgradable findings

> A finding in a non-downgradable class may not be reclassified to a lower severity by the gate that found it, may not be resolved by `PROCEED WITH CAVEAT` alone, and may not reach the manuscript as an unqualified claim.

| Class | Covers | Permitted resolutions |
|-------|--------|----------------------|
| **ND-1** Mathematical contradiction | FT-2 | correct the claim; withdraw it; or restate it as a `CONJECTURE` in a remark with the contradiction disclosed |
| **ND-2** Valid counterexample | FT-3 | narrow the hypotheses to exclude the instance, with the narrowing audited; weaken the claim; split into regimes; drop it. Each produces a **new claim ID** at `NOT VERIFIED`. |
| **ND-3** Incorrect constraint classification | FT-7 | fix the implementation and re-run. Every result derived from the defective classification is invalidated and re-derived. |
| **ND-4** Missing load-bearing proof | a CORE claim at `NOT VERIFIED` entering the manuscript as a proposition | prove it; weaken it to what is proved; relabel as a `CONJECTURE` in a remark |
| **ND-5** Infeasible hypothesis set | FT-4 | decompose the compound assumption and apply each clause where it holds |

The researcher keeps final authority over which resolution is taken. What the class removes is the option of the finding disappearing: for a non-downgradable finding, `PROCEED WITH CAVEAT` is available only in the variant that **discloses the finding in the manuscript itself**, at the affected result, as a footnote or a stated limitation.

### Two additional HARD STOPs

| Trigger | Behavior |
|---------|----------|
| Any claim reaches `INVALID` | **HARD STOP** at the gate or stage that found it. Present the error, the claim, every downstream claim from `depends_on`, and the ND-class resolutions. No further stage runs until the researcher chooses. |
| A CORE claim is at `NOT VERIFIED` when Stage 10 begins | **HARD STOP** before `manuscript.tex` is written. See `references/completion.md` step 1b. |

## Standing Rules: Citations and Claim Status

These bind every output and reply. Read `references/standing-rules.md` before writing citations, propositions or the manuscript.

- **Citations:** cite only if a web search in this session confirms title, authors, year, journal, volume, issue and pages. Otherwise mark it UNVERIFIED, leave it out and tell the researcher.
- **Claims:** the status in `verification_record.json` decides where a claim may appear. `VERIFIED`, or `CONDITIONALLY VALID` with conditions stated: theorem-like environments. `NOT VERIFIED`: labelled conjecture in a remark or prose; no proved claim may depend on it. `NUMERICALLY SUPPORTED`: companion label, with grid and usability ratio. `INVALID`: nowhere. Only a gate raises a status above `NOT VERIFIED`; rewording a claim resets it.

## ⚠️ Standing Rule: Empirical Claims in Any Stage Output

**Before using a real-world market, institution, country, policy, or industry as the motivating example — in any stage output, any manuscript section, or any introduction paragraph — the skill must explicitly distinguish between these four categories:**

| Category | Definition | Required treatment |
|----------|-----------|-------------------|
| **(1) Stylized assumption** | A simplification that is known to deviate from the real world, adopted for tractability | Label it: "We assume for tractability that…" or "As a stylization, we treat…" |
| **(2) Publicly supported fact** | A claim confirmed by web search in the current session (market share data, policy text, survey statistics) | Cite the source; record it in `empirical_reality_check.md` |
| **(3) Unverified contextual claim** | A claim that sounds plausible but has not been confirmed by web search | Label it: "We conjecture that…" or describe the setting as hypothetical |
| **(4) Potentially false assumption** | A claim contradicted by available evidence | Do NOT include it as empirical motivation; the paper must reframe or the pipeline must reroute |

**The model may proceed only if:**
- All unsupported claims are explicitly labeled as stylized assumptions or hypothetical context, AND
- No potentially false assumption is presented as an established fact about a named real-world setting.

**This rule applies to every stage output**, not only Stage 2a. It is enforced by Gate 1b (Reality Fit Gate) at Stage 2a, and can be flagged again at Stage 9 (Economic Interpretation Gate) if a manuscript draft introduces new unverified empirical claims.

## Resume Protocol

If invoked with `--resume <workspace_path>`:
1. Run both resume checks in `references/workspace-layout.md → Create or Open a Workspace`. Then read `state.json` from that workspace, including `mode`. A state file with no `mode` key is `theory-development`. The resumed mode governs the rest of the run; a mode token in the resume invocation is ignored.
2. Check `current_stage` and `stage_status`. Tell the researcher the workspace, mode, last recorded step and next step
3. If `stage_status == "awaiting_hil"`: re-present the HiL checkpoint and wait
4. If `stage_status == "gate_failed"`: re-present the gate failure and ask researcher to decide
5. If `stage_status == "in_progress"`: re-run the current stage from the start (prior output may be incomplete), unless its output exists: step 3 of `## Where to Continue`
6. Continue from the step found in `## Where to Continue`

## Error Handling

- **Missing input file:** Run the missing stage first, then continue
- **Completely ambiguous hypothesis:** Ask ONE clarifying question in Stage 0 before proceeding
- **Gate fails twice on same stage:** Present failure, allow researcher to proceed with caveat regardless, except for a non-downgradable finding
- **Model incoherence unresolvable after two Stage 4 attempts:** Require researcher to manually provide a model sketch before continuing

## Reference Index

`references/prompts/<name>.md` (Gate 1b is in `02a`):

```
00-intake 01-puzzle-refinement 02-literature-positioning 02a-empirical-reality-check 03-persona-council 03b-canonical-model-match 04-model-primitives 05-assumption-audit 06-proposition-generator 07-proof-sketch 07a-formal-verification 07b-numerical-simulation 08-counterexample-finder 09-economic-interpretation 10-manuscript-skeleton
gate-01-novelty-risk gate-02-model-coherence gate-02b-canonical-fit gate-02c-theory-lineage gate-03-non-triviality gate-04-proof-integrity gate-04b-numerical-integrity gate-04r-revision-regate gate-05-economic-meaning gate-06-math-review gate-ec-empirical-alignment
ec-00-empirical-scope-lock ec-empirical-theory-map entailment-ledger mode-empirical-companion proof-code-independence verification-record
```

`references/model_library/`: Stage 3b reads every file.

## Welcome Message

When this skill is first invoked, print this banner BEFORE anything else (verbatim, inside a code block, so the alignment is preserved):

```
╔════════════════════════════════════════════════════════════╗
║                                                            ║
║    pAI-Econ-claude                                         ║
║    ═══════════════                                         ║
║    Human-in-the-Loop Theoretical Economics Pipeline        ║
║    intuition → model → propositions → proofs → paper       ║
║                                                            ║
║    Stages 0–10 + 2a + 3b (+ optional 7a · 7b)              ║
║    10 Quality Gates (+1 optional) · 6 HiL Stops (+5)       ║
║    Modes: theory-development · empirical-companion         ║
║    7a Lean 4 + Mathlib proof · 7b numerical simulation     ║
║                                                            ║
║    Chen Zhu · Xiaolu Wang    China Agricultural Univ.      ║
║    Weilong Zhang             University of Cambridge       ║
║                                                            ║
║    ⎇ github.com/maxwell2732/pAI-Econ-claude                ║
║                                                            ║
╟────────────────────────────────────────────────────────────╢
║  Zhu, Wang & Zhang 2026 · arXiv:2607.21268                 ║
║  doi.org/10.48550/arXiv.2607.21268                         ║
╚════════════════════════════════════════════════════════════╝
```

## How to Invoke

**First run:**
```
/econ-theory "Your economic intuition, puzzle, or hypothesis."
```

**From a task file:**
```
/econ-theory --task path/to/hypothesis.txt
```

**Resume after interruption:**
```
/econ-theory --resume path/to/workspace
```

**In a selected mode:**
```
/econ-theory empirical-companion "Your empirical results and the mechanism to formalize."
/econ-theory empirical-companion --task path/to/empirical-brief.txt
```

If invoked with no argument and no `--task` file, or with only a mode name, ask the user for their research idea before proceeding. Create nothing until it arrives.

## Mode Routing

The pipeline runs in one of two modes. **Resolve the mode before Stage 0** and record it in `state.json` under `mode`.

| Mode | Purpose | Entry |
|------|---------|-------|
| `theory-development` | **Default.** Open-ended theory development: explore the theoretical space, challenge the initial logic, search for alternative mechanisms and counterexamples, pursue a broad theoretical contribution. | Any invocation with no mode given |
| `empirical-companion` | Constrained theory-building for an empirical paper: formalize the researcher's stated mechanism with the smallest coherent model and derive hypotheses that map directly onto the empirical design. | `/econ-theory empirical-companion …` or a `mode:` line |

**Resolution order** (judge the argument as typed; the first match wins):

1. `--resume <workspace>`: read `mode` back from that workspace's `state.json` and ignore any mode token in the argument. A state file with no `mode` key is `theory-development`.
2. The first word is a known mode name (an accepted spelling or legacy alias below): use that mode. `full` is also an ordinary word: a mode name only when followed by quoted text, `--task`, or nothing.
3. The first word is not a known mode name, is not quoted and does not start with `--`, but quoted text or `--task` comes right after it; or, with or without quotes, the opening words resemble `empirical-companion` or `theory-development` (misspelled, or a space for the hyphen): an **Unrecognized mode value**.
4. Anything else is the research input. Use the mode in its `mode:` line, if that is the first non-empty line, e.g. `mode: empirical-companion`. Otherwise: `theory-development`.

**Accepted spellings:** hyphen and underscore are equivalent (`empirical-companion` = `empirical_companion`). For the default mode: `theory-development`, `theory_development`, `full`.

**Legacy aliases.** The following tokens appear in the README use-case examples. Each resolves to `theory-development`; they select an entry point into the same pipeline rather than a distinct mode:

| Legacy token | Resolves to |
|--------------|-------------|
| `full_pipeline` | `theory-development` |
| `model_extension` | `theory-development` |
| `phenomenon_to_model` | `theory-development` |
| `model_critique` | `theory-development` |
| `manuscript_skeleton_only` | `theory-development` |

**Unrecognized mode value:** do NOT guess and do NOT fall back silently. Print the two mode names with their one-line descriptions and ask which one the researcher wants. Record the answer.

## Getting Started

When the skill is first invoked:

1. **Accept the research input** — from the skill argument, a `--task` file, or by asking the user.

1b. **Resolve the pipeline mode** — apply the resolution order in `## Mode Routing` above. If the mode is `empirical-companion`, read `references/prompts/mode-empirical-companion.md` in full before continuing.

2. **Create the workspace** — run the check and the command in `references/workspace-layout.md → Create or Open a Workspace`.

3. **Initialize state.json** — copy from `assets/templates/state.json` and fill in `campaign_id`, `workspace`, `hypothesis`, `mode` (the value resolved in step 1b), `started_at`, and `skill_version` and `skill_commit` from `assets/version.json`.

4. **Save the hypothesis** — write the raw user input verbatim to `initial_context/hypothesis.md`. Keep any `mode:` line in the verbatim copy; the file is never modified after it is written.

5. **Begin Stage 0** — proceed immediately without asking further questions (unless the input is completely ambiguous, in which case ask ONE clarifying question).

6. **In `empirical-companion` mode only** — after Stage 0 completes, run **Stage 0-EC (Empirical Scope Lock)** before Stage 1. This is the only stage that may ask the researcher questions before Stage 1, and it asks at most three, in one message. See `references/prompts/ec-00-empirical-scope-lock.md`.

## Implementation Notes

- Always use absolute paths for file reads and writes
- Print stage banners clearly so the researcher can track progress
- Never modify `initial_context/hypothesis.md` after it is written
- When in doubt about a stage output's quality, note concerns in the output file rather than silently lowering quality
- All output files are in Markdown; the manuscript skeleton may contain LaTeX fragments
- The `references/prompts/` and `assets/templates/` directory paths are relative to the directory containing this SKILL.md file
- All project workspaces live under `Exploration/` in the start folder, named `Project_NNN_<ModelAbbrev>/`. Never write project files to the start folder directly.

## Attribution

**theoretical-economics-claude-skill** is developed by:
- **Chen Zhu** — China Agricultural University (CAU)
- **Xiaolu Wang** — China Agricultural University (CAU)
- **Weilong Zhang** — University of Cambridge

Based on **pAI/MSc** by Mahmoud Abdelmoneum, Pierfrancesco Beneventano, and Tomaso Poggio (MIT + Perseus Labs).
Technical report: https://dspace.mit.edu/handle/1721.1/165377

Repository: **pAI-Econ-claude** (MIT License)
