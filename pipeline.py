import json, datetime, pathlib
from schemas import Patient, Scenario
import guardrails, simulate

LOG = pathlib.Path("provenance.jsonl")

def _workflow(p, s, flags, sim, question, parser_info):
    codes = [f.code for f in flags]
    drug = (s.drug or "").lower()
    ok_scn = s.intervention is not None and s.drug is not None
    data_bad = [c for c in codes if c in ("MISSING_DATA", "STALE_LABS")]
    blocking = [f.code for f in flags if f.severity == "block"]
    steps = [
        ("1. Question received", "ok", question or "(structured template)"),
        ("2. Scenario interpreted", "ok" if ok_scn else "blocked",
         f"via {(parser_info or {}).get('model') or 'structured template'}: intervention={s.intervention}, drug={s.drug}, "
         f"from={s.from_dose_mg}, to={s.to_dose_mg}, horizon={s.horizon_days} d"),
        ("3. Patient data checked", "blocked" if data_bad else "ok",
         ", ".join(data_bad) if data_bad else f"eGFR {p.egfr}, K {p.potassium}, labs {p.labs_age_days} days old"),
        ("4. Safety rules applied", "blocked" if blocking else ("warn" if flags else "ok"),
         ", ".join(codes) if codes else "no rules fired"),
    ]
    if blocking:
        steps.append(("5. Model selection", "skipped", "not reached: a blocking rule fired"))
        steps.append(("6. Simulation", "skipped", "refused before simulating"))
    else:
        has_model = drug in simulate.EFFECT_K
        steps.append(("5. Model selection", "ok" if has_model else "skipped",
                      simulate.VERSION if has_model else f"no simulation model for {drug}"))
        steps.append(("6. Simulation", "ok" if sim else "skipped",
                      f"{sim['n_sim']} Monte Carlo runs, {s.horizon_days}-day horizon" if sim else "rule-based check only"))
    steps.append(("7. Provenance recorded", "ok", "written to provenance.jsonl"))
    return [{"step": a, "status": b, "detail": c} for a, b, c in steps]

def run(p: Patient, s: Scenario, raw_question: str = "", parser_info: dict | None = None):
    flags = guardrails.check(p, s)
    result = {"decision": "refused" if guardrails.blocked(flags) else
              ("answered_with_warnings" if flags else "answered"),
              "flags": [f.model_dump() for f in flags], "simulation": None}
    if result["decision"] != "refused" and (s.drug or "").lower() in simulate.EFFECT_K:
        result["simulation"] = simulate.simulate(p, s)
    result["workflow"] = _workflow(p, s, flags, result["simulation"], raw_question, parser_info)
    prov = {"timestamp": datetime.datetime.now(datetime.UTC).isoformat(), "question": raw_question,
            "patient": p.model_dump(), "scenario": s.model_dump(), "parser": parser_info or {},
            "rules_fired": [f.code for f in flags], "decision": result["decision"],
            "model_version": result["simulation"]["model_version"] if result["simulation"] else None}
    with LOG.open("a") as fh: fh.write(json.dumps(prov) + "\n")
    result["provenance"] = prov
    return result
