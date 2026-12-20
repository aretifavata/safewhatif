import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
from schemas import Patient, Scenario
import guardrails, pipeline
from parser_rules import parse_question

def pt(**kw):
    d = dict(id="T", age=70, sex="M", egfr=60, potassium=4.4, labs_age_days=5, heart_rate=70, systolic_bp=120,
             meds={"metoprolol": 100}, pgx={"CYP2D6": "poor metabolizer"})
    d.update(kw); return Patient(**d)
MET = Scenario(intervention="dose_change", drug="metoprolol", from_dose_mg=100, to_dose_mg=200)
codes = lambda p, s: {f.code for f in guardrails.check(p, s)}

def test_poor_metabolizer_warns():
    assert "PGX_CYP2D6_POOR" in codes(pt(), MET)
def test_ultrarapid_warns():
    assert "PGX_CYP2D6_ULTRARAPID" in codes(pt(pgx={"CYP2D6": "ultrarapid metabolizer"}), MET)
def test_normal_metabolizer_no_pgx_flag():
    assert not {c for c in codes(pt(pgx={"CYP2D6": "normal metabolizer"}), MET) if c.startswith("PGX")}
def test_pgx_not_applied_to_decrease():
    s = MET.model_copy(update={"from_dose_mg": 200, "to_dose_mg": 100})
    assert not {c for c in codes(pt(), s) if c.startswith("PGX")}
def test_parser_knows_metoprolol():
    s, _ = parse_question("Increase metoprolol from 100 to 200 mg"); assert s.drug == "metoprolol"
def test_workflow_has_7_steps_and_marks_refusal():
    r = pipeline.run(pt(potassium=None), Scenario(intervention="dose_change", drug="spironolactone", from_dose_mg=25, to_dose_mg=50), "q")
    assert len(r["workflow"]) == 7
    assert r["workflow"][2]["status"] == "blocked" and r["workflow"][5]["status"] == "skipped"
def test_workflow_full_run():
    r = pipeline.run(pt(meds={"spironolactone": 25}), Scenario(intervention="dose_change", drug="spironolactone", from_dose_mg=25, to_dose_mg=50), "q")
    assert r["workflow"][5]["status"] == "ok"
