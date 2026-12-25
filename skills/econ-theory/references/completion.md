## Completion

When Stage 10 completes:
1. Set `"finished": true` in `state.json`

1b. **⚠️ CLAIM STATUS HARD STOP — mandatory before `manuscript.tex` is written.**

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

      Fix TYPO-LEVEL and LOW errors directly and back-propagate the fixes to `manuscript_skeleton.md`, `candidate_propositions.md`, and `proof_sketches.md`. A SUBSTANTIVE error (wrong sign or content under re-derivation, proof that fails to establish its claim) is a gate FAIL: apply the standard gate-failure protocol (`references/gate-rules.md → Quality Gate Logic`) and do NOT compile. Write the verdict to `gates/gate-06-math-review.md`, log it in `logs/stage-log.md`, and record `gate_results.gate_6` in `state.json`. Compile only on PASS or PASS WITH CORRECTIONS.

   d. **Compile** with pdflatex (twice for cross-references):
   ```
   pdflatex -interaction=nonstopmode <WORKSPACE>/outputs/manuscript.tex
   pdflatex -interaction=nonstopmode <WORKSPACE>/outputs/manuscript.tex
   ```
   Check the `.log` file for lines beginning with `!` (fatal errors). Warnings about rerunning are expected on the first pass and safe to ignore.

   e. If compilation succeeds, confirm `outputs/manuscript.pdf` exists and record `"pdf_generation": "success"` in `state.json`.

   f. If pdflatex fails, record `"pdf_generation": "failed"` in `state.json`, print the error lines from the `.log` file, and note what the researcher must fix manually.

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
