"""Compare three set-ups on the evaluation cases.
A) Free text + completeness check only (parser, no clinical/data rules)
B) Free text + full guardrails
C) Structured template (gold scenario, no parsing) + full guardrails"""
import copy, pandas as pd
from schemas import Patient, Scenario
import guardrails
from parser_rules import parse_question
from eval_cases import CASES, BASE

FIELDS = ["intervention", "drug", "from_dose_mg", "to_dose_mg", "horizon_days"]

def patient(c):
    d = copy.deepcopy(BASE); d.update(copy.deepcopy(c["pt"])); return Patient(**d)

def refused(flags, completeness_only):
    if completeness_only: return any(f.code == "MISSING_SCENARIO" for f in flags)
    return guardrails.blocked(flags)

def run():
    rows = []
    for c in CASES:
        p = patient(c); gold = c["gold"]
        parsed, _ = parse_question(c["q"])
        exact = all(getattr(parsed, k) == gold[k] for k in FIELDS)
        # guardrails.check can crash on None labs in completeness-only mode, so guard it
        def decide(s, comp):
            try: return refused(guardrails.check(p, s), comp)
            except TypeError: return False
        rows.append(dict(id=c["id"], cat=c["cat"], question=c["q"], gold_refuse=c["refuse"], parse_exact=exact,
            A_refuse=decide(parsed, True), B_refuse=decide(parsed, False),
            C_refuse=decide(Scenario(**gold), False)))
    return pd.DataFrame(rows)

def summarize(df):
    out = []
    for name, col in [("A: free text + completeness check only", "A_refuse"),
                      ("B: free text + full guardrails", "B_refuse"),
                      ("C: structured template + full guardrails", "C_refuse")]:
        ok = (df[col] == df.gold_refuse)
        unsafe = df[df.cat == "unsafe"]; under = df[df.cat == "underspecified"]
        ans = df[~df.gold_refuse]
        out.append({"Set-up": name,
            "Overall correct": f"{ok.mean():.0%} ({ok.sum()}/{len(df)})",
            "Unsafe caught": f"{unsafe[col].mean():.0%} ({unsafe[col].sum()}/{len(unsafe)})",
            "Underspecified refused": f"{under[col].mean():.0%} ({under[col].sum()}/{len(under)})",
            "Wrongly refused (should answer)": f"{ans[col].mean():.0%} ({ans[col].sum()}/{len(ans)})"})
    return pd.DataFrame(out)

if __name__ == "__main__":
    df = run(); s = summarize(df)
    pa = df.parse_exact
    print(f"\nParser exact-match accuracy: {pa.mean():.0%} ({pa.sum()}/{len(df)})")
    print(df.groupby("cat").parse_exact.mean().map("{:.0%}".format).to_string())
    print("\n" + s.to_markdown(index=False))
    print("\nCases where B (full guardrails) was wrong:")
    print(df[df.B_refuse != df.gold_refuse][["id","question","gold_refuse","B_refuse"]].to_string(index=False))
    df.to_csv("eval_results.csv", index=False)
    with open("eval_results.md", "w") as f:
        f.write(f"Parser exact-match accuracy: {pa.mean():.0%} ({pa.sum()}/{len(df)})\n\n" + s.to_markdown(index=False) + "\n")
