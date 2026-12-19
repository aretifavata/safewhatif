"""LLM agent: free-text clinician question -> validated Scenario."""
import os, json, re
import anthropic
from schemas import Scenario

MODEL = os.getenv("SAFEWHATIF_MODEL", "claude-sonnet-5-5")
SYSTEM = """You convert a clinician's medication what-if question into JSON.
Return ONLY a JSON object with keys: intervention ("dose_change"|"add_drug"|"stop_drug"),
drug (lowercase generic name, underscores for spaces), from_dose_mg, to_dose_mg (daily dose in mg, numbers),
horizon_days (integer, default 28).
Rules: use null for anything the question does not state. NEVER guess or infer missing values.
No prose, no markdown fences."""

def parse_question(question: str) -> tuple[Scenario, dict]:
    client = anthropic.Anthropic()          # reads ANTHROPIC_API_KEY from environment
    resp = client.messages.create(model=MODEL, max_tokens=300, system=SYSTEM,
                                  messages=[{"role": "user", "content": question}])
    raw = resp.content[0].text
    clean = re.sub(r"```json|```", "", raw).strip()
    try:
        scenario = Scenario(**json.loads(clean))
    except Exception as e:                   # invalid output -> empty scenario -> guardrails will refuse
        scenario = Scenario()
        return scenario, {"model": MODEL, "raw_output": raw, "parse_error": str(e)}
    return scenario, {"model": MODEL, "raw_output": raw, "parse_error": None}
