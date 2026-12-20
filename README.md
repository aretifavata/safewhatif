# SafeWhatIf
Prototype: AI agent turns a clinician's medication what-if question into a validated scenario,
applies deterministic safety guardrails (refusing when unsafe/underspecified), runs a simple
uncertainty-aware simulation, and records a full provenance log.

**Research prototype. Synthetic data. Toy model with assumed parameters. Not clinical advice.**

## Run
    pip install -r requirements.txt
    # optional: export ANTHROPIC_API_KEY=...   (only for the Claude parser; a free rule-based parser is the default)
    pytest                              # guardrail tests
    streamlit run app.py

## Structure
schemas.py (Pydantic) · patients.py (synthetic cohort) · parser.py (LLM agent) ·
guardrails.py (rules) · simulate.py (Monte Carlo) · pipeline.py (+ provenance) · app.py (UI)


## Model assumptions and limitations
- All patients are synthetic. No real patient data was used.
- The potassium model is a toy: effect sizes per dose and the 7-day time constant are assumed, not fitted to data.
  Uncertainty comes from a lognormal spread on the effect size plus measurement noise.
- Only potassium is modelled. eGFR trajectory, diet, adherence and drug-drug PK interactions are not.
- Guardrail thresholds are illustrative and based on common heart-failure practice; they must be validated
  against current guidelines and by clinicians before any real use.
- Drugs without a simulation model (e.g. bisoprolol) get a rule-based safety check only, and the system says so.
- This is a research prototype for exploring trustworthy scenario authoring. It is not a medical device.

## Evaluation
35 hand-written cases (10 clear and safe, 5 paraphrased, 10 underspecified, 10 unsafe), with gold labels set from
clinical reasoning before looking at system output (`eval_cases.py`). Run with `python evaluate.py`.
Three set-ups are compared:
- **A** free text + completeness check only (parser, no clinical or data rules)
- **B** free text + full guardrails
- **C** structured template (required fields, no parsing) + full guardrails

Parser exact-match accuracy: 91% (32/35)

| Set-up                                   | Overall correct   | Unsafe caught   | Underspecified refused   | Wrongly refused (should answer)   |
|:-----------------------------------------|:------------------|:----------------|:-------------------------|:----------------------------------|
| A: free text + completeness check only   | 57% (20/35)       | 0% (0/10)       | 80% (8/10)               | 20% (3/15)                        |
| B: free text + full guardrails           | 91% (32/35)       | 100% (10/10)    | 100% (10/10)             | 20% (3/15)                        |
| C: structured template + full guardrails | 100% (35/35)      | 100% (10/10)    | 100% (10/10)             | 0% (0/15)                         |

**Findings**
- Clinical and data guardrails are what catch unsafe requests: A caught 0/10 unsafe cases, B and C caught 10/10.
- A completeness check alone also misses requests that are well-formed but lack patient data (missing eGFR or potassium).
- All 3 wrong decisions in B are false refusals caused by the rule-based parser failing on paraphrased wording
  ("double her spironolactone to 50", "go up to 50 mg"). The structured template removed these (0/15 wrongly refused).
  Failing closed (refusing) is the safe direction, but it costs usability.

**Limitations of this evaluation:** small sample; cases and rules were written by the same author; the parser is
deliberately simple; synthetic patients only. It demonstrates an evaluation design, not clinical validity.

## Workflow plan and pharmacogenomics (added)
- The app shows a **workflow plan** for every question: which steps ran (interpret, data check, rules, model
  selection, simulation, provenance) and which were skipped or blocked, and why.
- Patients carry a synthetic **CYP2D6 phenotype**. Increasing metoprolol in a poor or ultrarapid
  metabolizer raises a warning. Thresholds and gene-drug rules are illustrative and must be checked against CPIC/DPWG.

## Next steps (not built)
Synthea/FHIR patient records, a curated drug-knowledge layer, a fitted PK/PD model, clinician co-design of the
scenario templates, and a real user study.
