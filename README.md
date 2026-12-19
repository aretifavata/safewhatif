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

## Evaluation
(Day 3: free-text vs structured template, parsing accuracy and unsafe-case detection.)

## Model assumptions and limitations
- All patients are synthetic. No real patient data was used.
- The potassium model is a toy: effect sizes per dose and the 7-day time constant are assumed, not fitted to data.
  Uncertainty comes from a lognormal spread on the effect size plus measurement noise.
- Only potassium is modelled. eGFR trajectory, diet, adherence and drug-drug PK interactions are not.
- Guardrail thresholds are illustrative and based on common heart-failure practice; they must be validated
  against current guidelines and by clinicians before any real use.
- Drugs without a simulation model (e.g. bisoprolol) get a rule-based safety check only, and the system says so.
- This is a research prototype for exploring trustworthy scenario authoring. It is not a medical device.
