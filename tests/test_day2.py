import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
from schemas import Patient, Scenario
import guardrails, pipeline, simulate

def pt(**kw):
    d = dict(id="T", age=70, sex="M", egfr=60, potassium=4.4, labs_age_days=5, heart_rate=70, systolic_bp=120,
             meds={"spironolactone": 25, "bisoprolol": 5, "furosemide": 40})
    d.update(kw); return Patient(**d)
codes = lambda p, s: {f.code for f in guardrails.check(p, s)}
BB = Scenario(intervention="dose_change", drug="bisoprolol", from_dose_mg=5, to_dose_mg=10)
LOOP = Scenario(intervention="dose_change", drug="furosemide", from_dose_mg=40, to_dose_mg=80)
SGLT = Scenario(intervention="add_drug", drug="dapagliflozin", to_dose_mg=10)

def test_bradycardia_blocks_bb():
    assert "BRADYCARDIA" in codes(pt(heart_rate=50), BB)
def test_low_hr_warns():
    assert "LOW_HEART_RATE" in codes(pt(heart_rate=58), BB)
def test_low_bp_warns():
    assert "LOW_BP" in codes(pt(systolic_bp=92), BB)
def test_normal_bb_no_block():
    assert not guardrails.blocked(guardrails.check(pt(), BB))
def test_loop_low_k_warns():
    assert "HYPOKALAEMIA_RISK" in codes(pt(potassium=3.5), LOOP)
def test_sglt2_low_egfr_blocks():
    assert "SGLT2_LOW_EGFR" in codes(pt(egfr=20), SGLT)
def test_no_model_drug_still_answers_but_no_sim():
    r = pipeline.run(pt(), BB, "t")
    assert r["decision"] == "answered_with_warnings" and r["simulation"] is None
    assert "NO_SIM_MODEL" in [f["code"] for f in r["flags"]]
def test_furosemide_increase_lowers_k():
    sim = simulate.simulate(pt(), LOOP)
    assert sim["median"][-1] < 4.4
def test_stop_mra_lowers_k():
    s = Scenario(intervention="stop_drug", drug="spironolactone")
    assert simulate.simulate(pt(), s)["median"][-1] < 4.4
