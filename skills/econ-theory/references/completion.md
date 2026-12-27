## Completion

**Resuming here.** If the log has a `[CHANGE AFTER COMPLETION]` line and not every step it lists is logged after it, go to **Changes after the Paper Is Finished** and continue at the first one missing; the rest of this paragraph is for a run without one. Do step 1b first. It stops here as usual, except for a claim whose decision is already in `logs/stage-log.md`: do not ask about that one again. Then start at the first step whose record is missing: step 2, `outputs/references_verified.md`; step 3b, `outputs/manuscript.tex`; step 3c, `gate_results.gate_6`. If a stage was re-run after a loop-back, records and files from before it do not count. After a Gate 6 `FAIL` that was sent back to an earlier stage, that covers `outputs/references_verified.md`, `outputs/manuscript.tex` and the Gate 6 result: once Stage 10 is done again, start at step 2 and write the manuscript anew in step 3b. Do not review or patch the old one. If Gate 6 passed and `pdf_generation` is `null`, `"failed"` or missing, go to step 3d; if it is `"success"`, go to step 4. Compile `outputs/manuscript.tex` as Gate 6 reviewed it: do not rewrite, reformat or extend it, and do not repeat the steps before. If you find an error in its mathematics, stop and tell the researcher. If you only think it could be longer or better, finish steps 3d to 5 first, then say so. After `"failed"`, compile once before anything else, since the researcher may have fixed it; if it fails again, follow step 3f.

When Stage 10 completes:
1. Leave `"finished": false` in `state.json` until step 5

1b. **⚠️ CLAIM STATUS HARD STOP — mandatory before `manuscript.tex` is written.**

   If `logs/stage-log.md` has no current `[GATE 4 — Status Pass]` line and there is no `outputs/manuscript.tex` that still counts (see **Resuming here**), run that pass first: `references/prompts/gate-04-proof-integrity.md → After Stage 8: Status Pass`. A claim already decided at this step keeps its decision.

   Read `verification_record.json` and compute three counts:

   - CORE claims at `NOT VERIFIED`
   - claims at `INVALID`
   - OPEN obligations with `blocks_manuscript: true`

   If all three are zero, continue to step 2. Otherwise **stop and present**:

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  ★ HARD STOP | Claim Status Before Manuscript
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

CORE claims at NOT VERIFIED entering the manuscript:  [n]
  [P_id] — [what is missing: which ledger link, which support item, which search]
Claims at INVALID:                [n]
  [P_id] — [the error or the counterexample]
Open obligations blocking:        [n]
  [OBL-id] — [discharge condition]
Unapproved downgrades:            [n]
Gate 4R:                          [PASS / FAIL / NOT RUN — no revised claims]
CORE claims with SEARCH NOT PERFORMED against current text:  [n]
Checks not performed:             [named]

A claim at NOT VERIFIED may not appear in a proposition, lemma, theorem or
corollary environment. A claim at INVALID may not appear at all.

For each, please choose:
  PROVE [P_n]            — Loop back to Stage 7; I will attempt the proof
  WEAKEN [P_n]           — Reduce the claim to what is established; specify or let me propose
  CONJECTURE [P_n]       — Keep it as a labelled conjecture in a remark or in prose
  DROP [P_n]             — Remove it from the manuscript
  DISCLOSE [P_n]         — Keep the claim and state the gap in the manuscript at that result
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

   Record each decision in `logs/stage-log.md` and in `verification_record.json`. `DISCLOSE` is the `PROCEED WITH CAVEAT` variant required for a non-downgradable finding, and the disclosure must appear in the manuscript at the affected result.

2. **⚠️ REFERENCE VERIFICATION GATE — mandatory before writing any bibliography.**

   This step must be completed before writing `manuscript.tex`. It cannot be skipped.

   a. Collect every citation you intend to include in the manuscript bibliography.

   b. For each citation, use WebSearch to verify it exists. Specifically confirm:
      - The exact title (not a plausible paraphrase)
      - Author names and year
      - Journal/publisher, volume, issue, page numbers

   c. Classify each citation:
      - **VERIFIED** — web search returned a matching result (record the source URL in `outputs/references_verified.md`)
      - **HALLUCINATED / UNCERTAIN** — web search found no matching result, or found a different paper with similar details

   d. **Only include VERIFIED citations in the manuscript bibliography.** Remove all UNCERTAIN or unverifiable ones, even if they look plausible. A citation that cannot be confirmed by web search does not belong in the paper.

   e. Write `outputs/references_verified.md` listing every proposed citation, its verification status, and the confirmation source or reason for exclusion.

   **Why this matters:** LLMs generate convincing-looking but nonexistent citations, especially for applied China literature and niche empirical papers. Author names, journal names, and years are often correct while the title, volume, or page numbers are fabricated. The only safe check is an external web search — internal confidence is not sufficient evidence.

3. **Generate the manuscript PDF** by writing a complete LaTeX file and compiling with pdflatex:

   a. **Title**: Use the format `"<brief description of the research problem>: A Theoretical Framework"`. The description should be one short phrase (≤ 8 words) that names the core question, not the key finding. Example: "Education Investment under China's Hukou System: A Theoretical Framework". Do NOT use a long descriptive title that will exceed 2 lines.

   b. **Write `outputs/manuscript.tex`** as a complete academic paper (not a skeleton). Follow this style exactly:

   ```latex
   \documentclass[12pt]{article}
   \usepackage[margin=1.2in]{geometry}
   \usepackage{amsmath,amsthm,amssymb}
   \usepackage{microtype}
   \usepackage[authoryear,round]{natbib}
   \usepackage{xcolor}
   \definecolor{linkgreen}{RGB}{0,120,100}
   \usepackage[colorlinks=true,linkcolor=linkgreen,citecolor=linkgreen,urlcolor=linkgreen]{hyperref}

   % Use \Large (not default \LARGE) so title fits in 2 lines
   \makeatletter
   \renewcommand{\maketitle}{%
     \begin{center}%
       {\Large\bfseries \@title \par}%
       \vskip 1.5em%
       {\normalsize \@author \par}%
       \vskip 0.8em%
       {\normalsize \@date}%
     \end{center}%
     \vskip 2em%
   }
   \makeatother

   \theoremstyle{plain}
   \newtheorem{proposition}{Proposition}
   \newtheorem{lemma}{Lemma}
   \newtheorem{corollary}{Corollary}
   \theoremstyle{definition}
   \newtheorem{assumption}{Assumption}
   \newtheorem{definition}{Definition}
   \theoremstyle{remark}
   \newtheorem{remark}{Remark}

   \title{<Brief problem description>: A Theoretical Framework}
   \author{%
     \texttt{pAI-Econ-claude} (\texttt{theoretical-economics-claude-skill})\\[4pt]
     \small\url{https://github.com/maxwell2732/pAI-Econ-claude}\\[2pt]
     \small <ACTUAL MODEL NAME>%
   }
   \date{Draft: <Month DD, YYYY>}
   ```

   **⚠️ Model attribution:** Replace `<ACTUAL MODEL NAME>` with the name of the Claude model actually running this pipeline session (e.g., "Claude Fable 5", "Claude Opus 4.8"), as stated in your own system context. NEVER hardcode or copy a model name from an earlier project's manuscript — a paper generated by one model must not be attributed to another.

   The paper body should contain real academic prose: Introduction, Model (with subsections), Results (Propositions/Lemmas with proofs or proof sketches), Comparative Statics, Welfare, Boundary Cases, Testable Predictions, and a `thebibliography` section. Do NOT write a skeleton outline or include meta-commentary. See `references/standing-rules.md → PDF Output Standard` for the style rules.

   c. **⚠️ GATE 6 — MATHEMATICAL REVIEW GATE (mandatory before compiling).**
      Read `references/prompts/gate-06-math-review.md` and review `manuscript.tex` top to bottom:
      - **Statement classification**: equilibrium conditions, FOCs, definitions, and identities must NOT sit in `proposition`/`lemma`/`corollary` environments; every theorem-like environment must contain the kind of statement its label claims.
      - **Independent re-derivation**: re-derive every displayed derivation (FOCs, closed forms, comparative-statics signs) from `model_primitives.md` WITHOUT consulting the manuscript's steps, then compare term by term.
      - **Notation consistency**, **statement–proof match**, and **domain/boundary sanity**.
      - **Prose summaries**: compare every sentence that states a result with the claim it rests on, and narrow any that says more. Show the researcher each narrowed sentence, before and after, without pausing, and carry the change into `manuscript_skeleton.md` and `economic_interpretation.md`.

      Fix TYPO-LEVEL and LOW errors directly and back-propagate the fixes to `manuscript_skeleton.md`, `candidate_propositions.md`, and `proof_sketches.md`. A SUBSTANTIVE error (wrong sign or content under re-derivation, proof that fails to establish its claim) is a gate FAIL: apply the standard gate-failure protocol (`references/gate-rules.md → Quality Gate Logic`) and do NOT compile. Write the verdict to `gates/gate-06-math-review.md`, log it in `logs/stage-log.md`, and record `gate_results.gate_6` in `state.json`. Compile only on PASS or PASS WITH CORRECTIONS.

   d. **Compile** with pdflatex (twice for cross-references). Run this as written (a `'` inside the path becomes `'\''`), so that the PDF lands in the workspace's `outputs/`:
   ```bash
   (
     cd '<WORKSPACE>/outputs' || { echo "PDF FAILED (no outputs folder)"; exit 1; }
     mark="$(mktemp)"
     pdflatex -interaction=nonstopmode manuscript.tex > /dev/null
     pdflatex -interaction=nonstopmode manuscript.tex > /dev/null; code=$?
     errors="$(LC_ALL=C grep -ac '^!' manuscript.log)"
     new="$(find . -maxdepth 1 -name manuscript.pdf -newer "$mark")"; rm -f "$mark"
     [ "$code" -eq 0 ] && [ "${errors:-1}" -eq 0 ] && [ -n "$new" ] && echo "PDF OK" && exit 0
     echo "PDF FAILED (exit code $code, ${errors:-no log, so unknown} error lines, new PDF: ${new:-none})"; exit 1
   )
   ```
   It checks the exit code, the lines beginning with `!` (fatal errors) in the `.log` file, and that this run wrote the PDF. Warnings about rerunning are expected on the first pass and safe to ignore.

   e. `PDF OK` is the only sign of success; an existing `manuscript.pdf` may be left over from an earlier run. Record `"pdf_generation": "success"` in `state.json`.

   f. Otherwise, record `"pdf_generation": "failed"` in `state.json`, print the error lines from the `.log` file, and note what the researcher must fix manually. Leave `finished` at `false` and stop here. Go on to step 4 only after a later compile prints `PDF OK`.

4. Print completion summary:

```
================================================================
  [COMPLETE] Theoretical Economics Pipeline Finished
================================================================
  Workspace: Exploration/Project_NNN_<ModelAbbrev>/
  Mode: [theory-development / empirical-companion]
  Stages completed: 13 (0–10 + 2a + 3b) [+1 if Stage 7a ran] [+1 if Stage 7b ran] [+1 if Stage 0-EC ran]
  Gate results:
    Gate 1  (Novelty Risk):       [PASS / FAIL+caveat]
    Gate 1b (Reality Fit):        [PASS / REFRAME / FAIL+caveat]
    Gate 2b (Canonical Fit):      [PASS / FAIL+caveat]
    Gate 2c (Theory Lineage):     [PASS / FAIL+caveat]
    Gate 2  (Model Coherence):    [PASS / FAIL+caveat]
    Gate 3  (Non-triviality):     [PASS / FAIL+caveat]
    Gate 4  (Proof Integrity):    [PASS / FAIL+caveat]
    Gate 4b (Numerical Integrity): [PASS / CONDITIONAL / FAIL+caveat / NOT RUN — user skipped 7b]
    Gate 4R (Revision Re-gate):   [PASS / FAIL+caveat / NOT RUN — no revised claims]
    Gate 5  (Economic Meaning):   [PASS / FAIL+caveat]
    Gate 6  (Math Review):        [PASS / PASS WITH CORRECTIONS / FAIL+caveat]
    Gate EC (Empirical Alignment): [PASS / CONDITIONAL PASS / FAIL+caveat / NOT RUN — theory-development mode]

  Output files:
    [if empirical-companion mode:]
    outputs/empirical_scope.md            ← Stage 0-EC scope contract
    outputs/minimality_check.md           ← Stage 4/6
    outputs/empirical_theory_map.md       ← Stage 4/6
    outputs/scope_notes.md                ← Stages 4–8, deferred findings
    outputs/research_puzzle.md
    outputs/literature_positioning.md
    outputs/empirical_reality_check.md
    outputs/persona_council.md
    outputs/canonical_model_match.md
    outputs/model_primitives.md
    outputs/assumption_audit.md
    outputs/candidate_propositions.md
    outputs/proof_sketches.md
    [if Stage 7b ran:]
    outputs/numerical_simulation_decision.md
    outputs/numerical_simulation_plan.md
    outputs/parameter_definitions.md
    outputs/numerical_simulation_report.md
    outputs/numerical_code/ · numerical_results/ · numerical_figures/ (PNG + PDF)
    outputs/counterexamples_and_edge_cases.md
    outputs/economic_interpretation.md
    outputs/manuscript_skeleton.md
    outputs/manuscript.tex                   ← LaTeX source (pdflatex)
    outputs/manuscript.pdf                   ← Academic PDF (Computer Modern)

  Suggested next steps:
    - Open manuscript.pdf to review the theoretical framework paper
    - Formalize proof sketches into complete proofs
    - Expand comparative statics with numerical calibration
    - Run literature search using literature_positioning.md keywords
    - Extend manuscript.tex with empirical motivation or extensions
================================================================
```

5. Set `"finished": true` in `state.json`. This is the last step of the run.

## Changes after the Paper Is Finished

Use this once the paper has its PDF and the researcher asks for a change. Change nothing they did not ask for.

| What changes | What to redo, in this order |
|---|---|
| Wording only: no claim, condition, number or reference changes | edit `manuscript.tex`; Gate 6 on the changed passages; compile |
| A reference is added or replaced | step 2 for it; if it bears on what is new, or on where the model comes from, update `literature_positioning.md` and run Gate 1 and Gate 2c again; edit `manuscript.tex`; Gate 6 on the changed passages; compile |
| The text of a claim | the researcher must approve the new text first; update `candidate_propositions.md`, where it gets a new ID; Stage 7 for it if the argument changes; Stage 8's search on it and every claim that depends on it; HiL-6 if that finds something to decide; Gate 4R on the same claims; the Gate 4 status pass for the rest; Stage 9 and Gate 5 on what the paper says about them; step 1b; edit `manuscript.tex`; Gate 6; compile |
| A definition or assumption | list every claim that uses it, directly or through a result it cites; update `model_primitives.md` and `assumption_audit.md`; Gate 2 and Gate 3 again; then the row above for every listed claim. One whose own text stays the same keeps its ID and needs no new approval, but it goes back to `NOT VERIFIED`, gets a new derivation and goes through Gate 4R all the same |
| The mechanism, timing, payoffs or equilibrium concept | go back to Stage 4 and run everything from there, as for any decision to re-run a stage |

1. **Classify.** Take the lowest row that fits, and when in doubt the lower one. For several changes at once, combine their rows and run each step once, in pipeline order.
2. **Ask.** Before touching a file, tell the researcher in plain words which kind of change this is, which claims it reaches and what you will redo, then wait for the researcher's yes. For a claim, show the old and new text side by side.
3. **Archive.** Copy `manuscript.tex`, `manuscript.pdf`, `state.json`, `verification_record.json` and every other file the change will touch to `logs/superseded_rev<N>/`, `<N>` being the next free number.
4. **Record.** Log `[CHANGE AFTER COMPLETION] <ts> | <what changes> | redo: <every step above that applies, in order, edits to files included> | archive: <folder> | researcher: <their words>` and set `"finished": false`. Only the listed steps are open again; all other records and files stand. The last row is the exception: it voids everything from Stage 4 on.
5. **Redo** the listed steps, each by its own rules, and log each one, edits included. Replace a gate's old verdict only with its new one. If a gate fails, stop and use the standard protocol. If the change turns out to belong to a lower row, stop and ask again.
6. **Lean and numerics.** An approved Lean statement counts for a changed claim only if it still says what the claim now says. Do not edit it to make it fit: a new statement needs the researcher's approval as in Stage 7a, and without one the claim goes on without Lean evidence. A Stage 7b figure or number that rests on what changed is out of date: ask whether to run it again under Stage 7b's approvals or to take it out of the paper.
7. Compile by step 3d, print what changed and what was checked again, then do step 5 of `## Completion`.
