import json, datetime, pathlib
from schemas import Patient, Scenario
import guardrails, simulate

LOG = pathlib.Path("provenance.jsonl")

def run(p: Patient, s: Scenario, raw_question: str = "", parser_info: dict | None = None):
    flags = guardrails.check(p, s)
    result = {"decision": "refused" if guardrails.blocked(flags) else
              ("answered_with_warnings" if flags else "answered"),
              "flags": [f.model_dump() for f in flags], "simulation": None}
    if result["decision"] != "refused" and s.drug.lower() in simulate.EFFECT_K:
        result["simulation"] = simulate.simulate(p, s)
    prov = {"timestamp": datetime.datetime.now(datetime.UTC).isoformat(), "question": raw_question,
            "patient": p.model_dump(), "scenario": s.model_dump(), "parser": parser_info or {},
            "rules_fired": [f.code for f in flags], "decision": result["decision"],
            "model_version": result["simulation"]["model_version"] if result["simulation"] else None}
    with LOG.open("a") as fh: fh.write(json.dumps(prov) + "\n")
    result["provenance"] = prov
    return result
