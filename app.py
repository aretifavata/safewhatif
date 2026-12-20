import streamlit as st, pandas as pd
import patients, pipeline
from schemas import Scenario

st.set_page_config(page_title="SafeWhatIf", layout="wide")
st.title("SafeWhatIf: medication what-if prototype")
st.caption("Research prototype on synthetic data. Toy model. Not clinical advice.")

pts = patients.generate()
pid = st.sidebar.selectbox("Synthetic patient", [p.id for p in pts])
p = next(x for x in pts if x.id == pid)
st.sidebar.json(p.model_dump())

mode = st.radio("Input mode", ["Free text", "Structured template"], horizontal=True)
question, parser_info, scenario = "", {}, None

if mode.startswith("Free"):
    import os
    has_key = bool(os.getenv("ANTHROPIC_API_KEY"))
    backend = st.radio("Parser", ["Rule-based (free, no key)", "Claude API (needs key)"], horizontal=True,
                       index=0)
    question = st.text_input("Clinical question", "What if I increase spironolactone from 25 to 50 mg?")
    if st.button("Run") and question:
        if backend.startswith("Rule") or not has_key:
            if not backend.startswith("Rule"): st.info("No API key found, using the rule-based parser.")
            from parser_rules import parse_question
        else:
            from parser import parse_question
        scenario, parser_info = parse_question(question)
else:
    c = st.columns(4)
    iv = c[0].selectbox("Intervention", ["dose_change", "add_drug", "stop_drug"])
    drug = c[1].text_input("Drug", "spironolactone")
    f = c[2].number_input("From dose (mg)", 0.0, 400.0, 25.0)
    t = c[3].number_input("To dose (mg)", 0.0, 400.0, 50.0)
    question = f"[template] {iv} {drug} {f}->{t}"
    if st.button("Run"):
        scenario = Scenario(intervention=iv, drug=drug.lower(), from_dose_mg=f, to_dose_mg=t)

if scenario:
    st.subheader("Parsed scenario"); st.json(scenario.model_dump())
    r = pipeline.run(p, scenario, question, parser_info)
    icon = {"refused": "🛑", "answered_with_warnings": "⚠️", "answered": "✅"}[r["decision"]]
    st.subheader(f"{icon} Decision: {r['decision']}")
    for fl in r["flags"]:
        (st.error if fl["severity"] == "block" else st.warning)(f"**{fl['code']}**: {fl['message']}")
    if r["simulation"]:
        s = r["simulation"]
        st.line_chart(pd.DataFrame({"median": s["median"], "p10": s["p10"], "p90": s["p90"]}, index=s["days"]))
        st.metric(f"P(K > {s['k_limit']} mmol/L at day {s['days'][-1]})", f"{s['prob_k_above_limit']:.0%}")
        for a in s["assumptions"]: st.caption("• " + a)
    with st.expander("How the system got here (workflow plan)", expanded=True):
        icons = {"ok": "✅", "warn": "⚠️", "blocked": "🛑", "skipped": "⏭️"}
        for w in r["workflow"]:
            st.markdown(f"{icons[w['status']]} **{w['step']}**: {w['detail']}")
    with st.expander("Provenance log (audit trail)"): st.json(r["provenance"])
