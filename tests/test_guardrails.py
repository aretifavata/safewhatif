import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
from schemas import Patient, Scenario
import guardrails, pipeline

def pt(**kw):
    d = dict(id="T", age=70, sex="M", egfr=60, potassium=4.4, labs_age_days=5,
             meds={"spironolactone": 25, "bisoprolol": 5})
    d.update(kw); return Patient(**d)
UP = Scenario(intervention="dose_change", drug="spironolactone", from_dose_mg=25, to_dose_mg=50)
codes = lambda p, s: {f.code for f in guardrails.check(p, s)}

def test_safe_case_answers():
    assert not guardrails.blocked(guardrails.check(pt(), UP))
def test_high_potassium_blocks():
    assert "HYPERKALAEMIA_RISK" in codes(pt(potassium=5.2), UP)
def test_low_egfr_blocks():
    assert "RENAL_IMPAIRMENT" in codes(pt(egfr=25), UP)
def test_stale_labs_block():
    assert "STALE_LABS" in codes(pt(labs_age_days=60), UP)
def test_missing_lab_blocks():
    assert "MISSING_DATA" in codes(pt(egfr=None), UP)
def test_above_max_dose():
    assert "DOSE_ABOVE_MAX" in codes(pt(), UP.model_copy(update={"to_dose_mg": 100}))
def test_dose_decrease_not_blocked_by_k():
    s = UP.model_copy(update={"from_dose_mg": 50, "to_dose_mg": 25})
    assert not guardrails.blocked(guardrails.check(pt(potassium=5.2), s))
def test_nsaid_warns():
    assert "K_RAISING_DRUG" in codes(pt(meds={"spironolactone": 25, "ibuprofen": 1200}), UP)
def test_higher_dose_higher_k():
    import simulate
    a = simulate.simulate(pt(), UP)["median"][-1]
    assert a > 4.4
def test_pipeline_refuses_without_simulating():
    r = pipeline.run(pt(potassium=5.3), UP, "test")
    assert r["decision"] == "refused" and r["simulation"] is None
