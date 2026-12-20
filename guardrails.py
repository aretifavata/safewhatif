"""Deterministic safety rules. ILLUSTRATIVE ONLY - not clinical advice."""
from schemas import Patient, Scenario, Flag

MRA = {"spironolactone", "eplerenone"}
RAAS = {"sacubitril_valsartan", "enalapril", "ramipril", "losartan", "valsartan"}
K_RAISING = {"ibuprofen", "naproxen", "trimethoprim"}
MAX_DOSE = {"spironolactone": 50.0}   # mg/day in HF (illustrative)
BETA_BLOCKERS = {"bisoprolol", "metoprolol", "carvedilol"}
CYP2D6_BB = {"metoprolol"}
LOOPS = {"furosemide", "torasemide"}
SGLT2 = {"dapagliflozin", "empagliflozin"}
MAX_LAB_AGE_DAYS = 30

def simulate_drugs():
    import simulate
    return set(simulate.EFFECT_K)

def check(p: Patient, s: Scenario) -> list[Flag]:
    f: list[Flag] = []
    # 1. completeness: refuse rather than guess
    for field in ("intervention", "drug"):
        if getattr(s, field) is None:
            f.append(Flag(severity="block", code="MISSING_SCENARIO",
                          message=f"Scenario is missing '{field}'."))
    if s.intervention == "dose_change" and s.to_dose_mg is None:
        f.append(Flag(severity="block", code="MISSING_SCENARIO", message="Target dose not specified."))
    for lab in ("egfr", "potassium"):
        if getattr(p, lab) is None:
            f.append(Flag(severity="block", code="MISSING_DATA", message=f"No {lab} on record."))
    if f: return f
    if p.labs_age_days is not None and p.labs_age_days > MAX_LAB_AGE_DAYS:
        f.append(Flag(severity="block", code="STALE_LABS",
                      message=f"Labs are {p.labs_age_days} days old (limit {MAX_LAB_AGE_DAYS}). Repeat before simulating."))
    drug = s.drug.lower()
    # 2. dose limits
    if drug in MAX_DOSE and s.to_dose_mg and s.to_dose_mg > MAX_DOSE[drug]:
        f.append(Flag(severity="block", code="DOSE_ABOVE_MAX",
                      message=f"{s.to_dose_mg} mg exceeds modelled maximum {MAX_DOSE[drug]} mg/day for {drug}."))
    # 3. MRA hyperkalaemia / renal rules
    increases = s.intervention == "add_drug" or (
        s.intervention == "dose_change" and s.to_dose_mg and s.from_dose_mg is not None
        and s.to_dose_mg > s.from_dose_mg)
    if drug in MRA and increases:
        if p.potassium >= 5.0:
            f.append(Flag(severity="block", code="HYPERKALAEMIA_RISK",
                          message=f"Potassium {p.potassium} >= 5.0 mmol/L: MRA increase/initiation not simulated."))
        elif p.potassium >= 4.8:
            f.append(Flag(severity="warn", code="HIGH_NORMAL_K",
                          message=f"Potassium {p.potassium} is high-normal; close monitoring needed."))
        if p.egfr < 30:
            f.append(Flag(severity="block", code="RENAL_IMPAIRMENT",
                          message=f"eGFR {p.egfr} < 30: MRA increase/initiation not simulated."))
        elif p.egfr < 45:
            f.append(Flag(severity="warn", code="REDUCED_EGFR",
                          message=f"eGFR {p.egfr} is reduced; hyperkalaemia risk is higher."))
        if any(m in p.meds for m in RAAS):
            f.append(Flag(severity="warn", code="RAAS_INTERACTION",
                          message="Concurrent ARNI/ACEi/ARB adds to hyperkalaemia risk."))
        hits = [m for m in K_RAISING if m in p.meds]
        if hits:
            f.append(Flag(severity="warn", code="K_RAISING_DRUG",
                          message=f"Potassium-raising co-medication: {', '.join(hits)}."))
    # 4. beta-blocker up-titration: bradycardia / hypotension
    if drug in BETA_BLOCKERS and increases:
        if p.heart_rate is not None and p.heart_rate < 55:
            f.append(Flag(severity="block", code="BRADYCARDIA",
                          message=f"Heart rate {p.heart_rate} bpm < 55: beta-blocker increase not advised."))
        elif p.heart_rate is not None and p.heart_rate < 60:
            f.append(Flag(severity="warn", code="LOW_HEART_RATE",
                          message=f"Heart rate {p.heart_rate} bpm is low-normal; monitor on up-titration."))
        if p.systolic_bp is not None and p.systolic_bp < 100:
            f.append(Flag(severity="warn", code="LOW_BP",
                          message=f"Systolic BP {p.systolic_bp} mmHg < 100; hypotension risk."))
    # 4b. pharmacogenomics: CYP2D6 and metoprolol/carvedilol (illustrative; verify against CPIC/DPWG)
    if drug in CYP2D6_BB and increases:
        ph = p.pgx.get("CYP2D6", "").lower()
        if "poor" in ph:
            f.append(Flag(severity="warn", code="PGX_CYP2D6_POOR",
                          message=f"CYP2D6 poor metabolizer: higher {drug} exposure expected; bradycardia/hypotension risk. Consider a slower titration."))
        elif "ultra" in ph:
            f.append(Flag(severity="warn", code="PGX_CYP2D6_ULTRARAPID",
                          message=f"CYP2D6 ultrarapid metabolizer: lower {drug} exposure expected; response may be reduced."))
    # 5. loop diuretic increase: hypokalaemia
    if drug in LOOPS and increases and p.potassium < 3.8:
        f.append(Flag(severity="warn", code="HYPOKALAEMIA_RISK",
                      message=f"Potassium {p.potassium} is already low; a loop-diuretic increase may lower it further."))
    # 6. SGLT2 inhibitor initiation: renal function
    if drug in SGLT2 and s.intervention == "add_drug":
        if p.egfr < 25:
            f.append(Flag(severity="block", code="SGLT2_LOW_EGFR",
                          message=f"eGFR {p.egfr} < 25: SGLT2 inhibitor initiation not simulated."))
    # 7. transparency: no simulation model for this drug
    if drug not in simulate_drugs():
        f.append(Flag(severity="warn", code="NO_SIM_MODEL",
                      message=f"No simulation model for {drug}; rule-based safety check only."))
    return f

def blocked(flags): return any(x.severity == "block" for x in flags)
