"""Toy potassium-response model with Monte Carlo uncertainty. ILLUSTRATIVE ONLY."""
import numpy as np
from schemas import Patient, Scenario

N_SIM, TAU_DAYS, K_LIMIT = 2000, 7.0, 5.5
VERSION = "toy-k-model-0.2"
# assumed change in serum K (mmol/L) per reference dose; negative = lowers K. Illustrative values.
EFFECT_K = {"spironolactone": (0.25, 25.0), "eplerenone": (0.20, 25.0), "furosemide": (-0.12, 20.0)}

def simulate(p: Patient, s: Scenario, seed=0):
    rng = np.random.default_rng(seed)
    drug = s.drug.lower()
    current = s.from_dose_mg if s.from_dose_mg is not None else p.meds.get(drug, 0.0)
    target = 0.0 if s.intervention == "stop_drug" else (s.to_dose_mg or 0.0)
    d_dose = target - (0.0 if s.intervention == "add_drug" else current)
    per_ref, ref_dose = EFFECT_K[drug]
    # assumed effect: ~+0.25 mmol/L per 25 mg, scaled up when renal function is lower
    renal = (60.0 / max(p.egfr, 10.0)) ** 0.5
    raas = 1.3 if any(m in p.meds for m in ("sacubitril_valsartan", "enalapril", "ramipril", "losartan", "valsartan")) else 1.0
    base = per_ref * (d_dose / ref_dose) * renal * raas
    delta = base * rng.lognormal(0, 0.4, N_SIM)       # parameter uncertainty
    t = np.arange(0, s.horizon_days + 1)
    traj = p.potassium + delta[:, None] * (1 - np.exp(-t / TAU_DAYS))[None, :]
    traj += rng.normal(0, 0.15, traj.shape)            # measurement noise
    return {
        "days": t.tolist(),
        "median": np.median(traj, 0).round(2).tolist(),
        "p10": np.percentile(traj, 10, 0).round(2).tolist(),
        "p90": np.percentile(traj, 90, 0).round(2).tolist(),
        "prob_k_above_limit": float((traj[:, -1] > K_LIMIT).mean()),
        "k_limit": K_LIMIT, "model_version": VERSION, "n_sim": N_SIM,
        "assumptions": ["Toy model: effect size and time constant are assumed, not fitted to data.",
                        "Potassium only; no eGFR trajectory, diet or adherence."],
    }
