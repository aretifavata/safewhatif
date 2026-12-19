import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
from parser_rules import parse_question as P

def test_full():
    s, _ = P("What if I increase spironolactone from 25 to 50 mg?")
    assert (s.intervention, s.drug, s.from_dose_mg, s.to_dose_mg) == ("dose_change", "spironolactone", 25, 50)
def test_underspecified_has_no_drug():
    s, _ = P("What if I increase her diuretic?"); assert s.drug is None
def test_missing_target_dose():
    s, _ = P("Increase spironolactone"); assert s.to_dose_mg is None
def test_add():
    s, _ = P("Add eplerenone 25 mg"); assert s.intervention == "add_drug" and s.to_dose_mg == 25
def test_brand_and_horizon():
    s, _ = P("Up-titrate Aldactone from 25 to 50 mg over 2 weeks"); assert s.drug == "spironolactone" and s.horizon_days == 14
