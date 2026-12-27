## Quality Gate Logic

Ten gates protect the pipeline, plus Gate 4b (optional, only if Stage 7b ran) and Gate EC (only in `empirical-companion` mode). Each gate runs immediately after its assigned stage (Gate 6 runs inside the Completion sequence, `references/completion.md`, after `manuscript.tex` is written and before pdflatex; Gate 4R runs after HiL-6 and costs nothing when no claim text changed). Read the gate prompt file, evaluate the preceding output, and produce a gate verdict.

**Gate PASS:** continue to the next stage.

**Gate FAIL:** do NOT automatically loop back. Instead, output:

```
⚠️  GATE [N] FAILED — [Gate Name]

Failure reason: [specific reason with evidence]
Severity: [MINOR | MAJOR | CRITICAL]
Recommended loopback: Stage [X] — [Stage Name]

To proceed with a caveat (accepting the risk), type: PROCEED WITH CAVEAT
To loop back and revise, type: LOOP BACK TO STAGE [X]
```

Then add the line about reopening the conversation from the start of `references/checkpoints.md`. Wait for the researcher's explicit decision. If they proceed with caveat, append a `⚠️ CAVEAT:` block to the relevant output file and continue. If they loop back, re-run the indicated stage before continuing.

This is the standard gate-failure protocol. Before offering `PROCEED WITH CAVEAT`, check the finding against `SKILL.md → Non-downgradable findings`. The rule for a second failure is in `SKILL.md → Gate Limits`, and two more stops are in `SKILL.md → Two additional HARD STOPs`.

### Objective FAIL triggers

A gate verdict is FAIL whenever any trigger below fires, independently of any WARNING-count arithmetic in that gate's own verdict rules. WARNING counts remain as a secondary path to CONDITIONAL PASS. **No verdict above FAIL may be issued while a trigger is live.**

| ID | Trigger | Gates |
|----|---------|-------|
| FT-1 | A claim's Entailment Ledger returns `FAIL` on any link | 3, 4, 4R, 6 |
| FT-2 | A claim is contradicted by an expression the gate itself verified | 4, 4R, 6 |
| FT-3 | A valid counterexample satisfying the claim's stated hypotheses | 4, 4b, 4R, 6 |
| FT-4 | `assumptions.satisfiability == "INFEASIBLE_AT_STATED_POINT"` for a claim in use | 3, 4, 4R, 6 |
| FT-5 | `assumptions.undeclared_but_used` non-empty for a CORE claim (assumption laundering) | 4, 4R |
| FT-6 | A `MISSING` support-checklist item that the claim's conclusion depends on | 3, 4, 4R, 6 |
| FT-7 | Constraint-status disagreement between the verifier's and the author's implementation at any grid point | 4b |
| FT-8 | `usability_ratio < 0.5`, or any grid exclusion with `derived_from_model: false` | 4b |
| FT-9 | `independence_grade` I3 or I4 offered as evidence for a `VERIFIED` status | 4, 4b, 4R, 6 |
| FT-10 | A `VERIFIED` or `CONDITIONALLY VALID` claim depends on a `CONJECTURE` | 4, 4R, 6 |
| FT-11 | A proof establishes a weaker claim than the statement asserts, strictness included | 6 |
| FT-12 | A claim whose `claim_text_sha256` changed since its last gate decision still carries a status other than `NOT VERIFIED` | 4, 4R, 6 |

The ledger, the support checklist, and the satisfiability procedure are defined in `references/prompts/entailment-ledger.md`. The independence grades and grid requirements are in `references/prompts/proof-code-independence.md`. Claim statuses are in `references/prompts/verification-record.md`.

### Recording a downgrade

Where a gate judges that a live FAIL trigger should not produce a FAIL, and the finding's class is downgradable:

1. Record the trigger by name in `verification_record.json → gate_decision.fail_conditions_hit`. **This field is filled whether or not a downgrade follows.**
2. Record `gate_decision.downgrades` with `from`, `to`, `rationale`, `class`, and `researcher_approved: false`.
3. Present this line in the gate output and at the next human checkpoint:

```
⚠️  FAIL CONDITION HIT AND DOWNGRADED
Trigger:   [FT-n] — [one-line description]
Downgrade: FAIL → [severity]
Reason:    [the gate's rationale]
Affected:  [claim IDs]

To accept the downgrade, type: APPROVE DOWNGRADE
To treat it as a FAIL, type: REVERSE DOWNGRADE
```

4. `researcher_approved` stays `false` until the researcher answers. **An unapproved downgrade blocks manuscript inclusion of the affected claim.**

A gate keeps its mathematical judgment and loses the ability to exercise it invisibly.

### Open obligations

Every WARNING, every ledger `GAP`, and every condition a gate attaches to a CONDITIONAL PASS is written to `verification_record.json → unresolved_issues` with a `discharge_condition` and `blocks_manuscript`.

**Every gate, before evaluating its own checks, reads every OPEN obligation on every claim in scope and records for each either `DISCHARGED` with an evidence path or `STILL OPEN`.** A gate may not pass with an obligation silently carried forward. A remedy that was applied is not thereby discharged: the discharge requires evidence that the remedy closed the defect the obligation was raised against.

### Gate list

| Gate | Name | Prompt File | Runs After | Recommended Loopback |
|------|------|------------|-----------|----------------------|
| 1 | Novelty Risk Gate | `references/prompts/gate-01-novelty-risk.md` | Stage 2 | Stage 1 (reframe puzzle) |
| 1b | Reality Fit Gate | `references/prompts/02a-empirical-reality-check.md` (Gate 1b section) | Stage 2a | Stage 1 (restate context) or Stage 3b (change model family) |
| 2b | Canonical Fit Gate | `references/prompts/gate-02b-canonical-fit.md` | Stage 3b | Stage 3b (revise matching) |
| 2c | Theory Lineage Gate | `references/prompts/gate-02c-theory-lineage.md` | Stage 3b | Stage 3b (complete lineage) |
| 2 | Model Coherence Gate | `references/prompts/gate-02-model-coherence.md` | Stage 4 | Stage 4 (revise primitives) |
| 3 | Non-triviality Gate | `references/prompts/gate-03-non-triviality.md` | Stage 6 | Stage 5 or 4 |
| 4 | Proof Integrity Gate | `references/prompts/gate-04-proof-integrity.md` | Stage 7 | Stage 6 (revise propositions) |
| 4b | Numerical Integrity Gate (optional) | `references/prompts/gate-04b-numerical-integrity.md` | Stage 7b (only if simulation ran) | Stage 7b (fix code/parameters) or Stage 6 (revise proposition) |
| 4R | Revision Re-gate | `references/prompts/gate-04r-revision-regate.md` | HiL-6, before Stage 9 (revised claims only) | Stage 8 (the resolution was wrong) or Stage 6 (the claim needs restating) |
| 5 | Economic Meaning Gate | `references/prompts/gate-05-economic-meaning.md` | Stage 9 | Stage 9 (deepen interpretation) |
| 6 | Mathematical Review Gate | `references/prompts/gate-06-math-review.md` | Stage 10 completion (after `manuscript.tex` is written, before pdflatex) | Stage 6 (proposition wrong as stated) or Stage 7 (proof wrong) |
| EC | Empirical–Theory Alignment Gate (`empirical-companion` mode only) | `references/prompts/gate-ec-empirical-alignment.md` | Stage 6, after Gate 3 and before HiL-5 | Stage 6 (EC1/EC2/EC5), Stage 4 (EC3/EC4), Stage 3b or 4 (EC6) |

**Gate 4 status pass:** after HiL-6 and Gate 4R, and before Stage 9, Gate 4 assigns statuses again with the counterexample search on record. The standard of evidence and the Gate 4 verdict do not change. Scope and rules: `references/prompts/gate-04-proof-integrity.md → After Stage 8: Status Pass`.

**Gate 4R scope:** Gate 4R runs Gate 4's Checks 1, 3, 7 and 8 on **changed claim text only**, plus a check that the counterexample a revision was meant to exclude is actually excluded by the new hypotheses. Its scope list is every claim whose `claim_text_sha256` differs from the value at its last gate decision, every claim created by a weaken / narrow / split / relabel resolution, every claim depending on one of those, and, after a change to a finished paper, every claim that rests on a changed definition or assumption. With an empty scope list it records `NOT RUN — no revised claims` and costs nothing. It has no CONDITIONAL PASS. It exists because a claim rewritten at Stage 8 or HiL-6 previously reached `manuscript.tex` with Gate 6 as its first reader, which is the last gate in the pipeline. See `references/prompts/gate-04r-revision-regate.md`.

**Gate 6 correction exception:** Gate 6 checks objective mathematics (statement classification, independent re-derivation, notation, statement–proof match, domain sanity, entailment). TYPO-LEVEL and LOW errors (e.g., an equilibrium condition mislabeled as a Proposition, an algebra slip that changes no claim's direction) are fixed directly in `manuscript.tex`, back-propagated to the source outputs, and logged in the gate file WITHOUT pausing for researcher input. Only SUBSTANTIVE errors (a result's sign or content contradicted by independent re-derivation, a proof that fails to establish its claim) trigger the standard gate-failure protocol above. A prose summary that says more than its claim (Check M7) is LOW where narrowing the sentence cures it, and SUBSTANTIVE otherwise. See `references/prompts/gate-06-math-review.md` for the severity definitions.

**Limits on that exception.** The self-correction authority covers notation, labels, LaTeX, algebra slips that change no claim's direction, and narrowing a prose summary to its claim under Check M7. It does NOT extend to:
- any change to a claim's hypotheses, quantifiers, or strictness;
- any reclassification of a statement that reduces the count of genuine CORE results;
- any edit that would resolve an Entailment Ledger `FAIL` or `GAP`;
- any M7 edit to a claim or a proof, or one that makes a sentence say more than before.

Those are SUBSTANTIVE by definition and go to the researcher. Gate 6 is the last reviewer in the pipeline and it may edit the manuscript, so without this limit it could rewrite the claims it is reviewing.

**Gate EC (`empirical-companion` mode only):** Gate EC audits the correspondence between the model and the empirical paper — proposition coverage (EC1), hypothesis derivability (EC2), mechanism parsimony (EC3), assumption economy (EC4), heterogeneity correspondence (EC5), and mechanism object identity (EC6). It uses the standard PASS / CONDITIONAL PASS / FAIL vocabulary and the standard failure protocol. One exception: **an EC6 failure cannot be downgraded to a CONDITIONAL PASS.** If the empirical result is claimed to test mechanism M while the model's M is a different latent object, the paper's central claim does not hold, and the researcher must either loop back or accept a caveat that is disclosed in the manuscript as a stated limitation. See `references/prompts/gate-ec-empirical-alignment.md`.
