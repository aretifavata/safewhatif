import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
import evaluate
def test_evaluation_runs_and_full_guardrails_catch_all_unsafe():
    df = evaluate.run()
    assert len(df) == 35
    assert df[df.cat == "unsafe"].B_refuse.all()
