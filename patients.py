"""Synthetic heart-failure patients. No real data."""
import numpy as np
from schemas import Patient

BASE = ["sacubitril_valsartan", "bisoprolol", "furosemide", "dapagliflozin"]

def generate(n=40, seed=7):
    rng = np.random.default_rng(seed)
    out = []
    for i in range(n):
        meds = {"bisoprolol": float(rng.choice([2.5, 5, 10])),
                "furosemide": float(rng.choice([20, 40, 80]))}
        if rng.random() < 0.7: meds["sacubitril_valsartan"] = float(rng.choice([100, 200, 400]))
        if rng.random() < 0.5: meds["dapagliflozin"] = 10.0
        if rng.random() < 0.6: meds["spironolactone"] = float(rng.choice([12.5, 25]))
        if rng.random() < 0.15: meds["ibuprofen"] = 1200.0
        out.append(Patient(
            id=f"P{i:03d}", age=int(rng.integers(45, 90)), sex=str(rng.choice(["F", "M"])),
            egfr=round(float(np.clip(rng.normal(55, 22), 12, 110)), 0),
            potassium=round(float(np.clip(rng.normal(4.5, 0.5), 3.3, 6.0)), 1),
            labs_age_days=int(rng.choice([3, 7, 14, 45, 90], p=[.3, .3, .2, .15, .05])),
            heart_rate=int(np.clip(rng.normal(70, 12), 42, 110)),
            systolic_bp=int(np.clip(rng.normal(118, 18), 80, 170)),
            meds=meds))
    return out
