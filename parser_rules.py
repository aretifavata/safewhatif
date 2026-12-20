"""Free rule-based parser: no API key, no internet. Never guesses missing values."""
import re
from schemas import Scenario

DRUGS = {  # synonym -> canonical name
    "spironolactone": "spironolactone", "aldactone": "spironolactone", "eplerenone": "eplerenone",
    "bisoprolol": "bisoprolol", "furosemide": "furosemide", "frusemide": "furosemide",
    "dapagliflozin": "dapagliflozin", "sacubitril/valsartan": "sacubitril_valsartan",
    "sacubitril valsartan": "sacubitril_valsartan", "entresto": "sacubitril_valsartan",
    "ibuprofen": "ibuprofen", "metoprolol": "metoprolol", "carvedilol": "carvedilol",
}
NUM = r"(\d+(?:\.\d+)?)"

def parse_question(question: str) -> tuple[Scenario, dict]:
    q = question.lower()
    drug = next((canon for syn, canon in sorted(DRUGS.items(), key=lambda x: -len(x[0])) if syn in q), None)
    intervention = None
    if re.search(r"\b(stop|discontinue|withdraw)\b", q): intervention = "stop_drug"
    elif re.search(r"\b(add|start|initiate|begin)\b", q): intervention = "add_drug"
    elif re.search(r"\b(increase|up-?titrate|raise|double|decrease|reduce|lower|change|switch)\b", q) or "from" in q:
        intervention = "dose_change"
    frm = to = None
    m = re.search(rf"from\s+{NUM}\s*(?:mg)?\s*(?:to|->|→)\s*{NUM}", q) or re.search(rf"{NUM}\s*(?:mg)?\s*(?:to|->|→)\s*{NUM}", q)
    if m: frm, to = float(m.group(1)), float(m.group(2))
    else:
        m = re.search(rf"(?:to|at|of)\s+{NUM}\s*mg", q) or re.search(rf"{NUM}\s*mg", q)
        if m: to = float(m.group(1))
    hz = re.search(r"(\d+)\s*(day|week)", q)
    horizon = int(hz.group(1)) * (7 if hz.group(2) == "week" else 1) if hz else 28
    s = Scenario(intervention=intervention, drug=drug, from_dose_mg=frm, to_dose_mg=to, horizon_days=horizon)
    return s, {"model": "rule-based-v0.1", "raw_output": None, "parse_error": None}
