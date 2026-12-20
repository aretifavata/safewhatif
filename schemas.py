from typing import Literal, Optional
from pydantic import BaseModel, Field

class Patient(BaseModel):
    id: str
    age: int
    sex: Literal["F", "M"]
    egfr: Optional[float] = None            # mL/min/1.73m2
    potassium: Optional[float] = None       # mmol/L
    labs_age_days: Optional[int] = None     # how old the labs are
    heart_rate: Optional[int] = None        # bpm
    systolic_bp: Optional[int] = None       # mmHg
    meds: dict[str, float] = Field(default_factory=dict)  # drug -> daily dose mg
    pgx: dict[str, str] = Field(default_factory=dict)     # gene -> phenotype, e.g. {"CYP2D6": "poor metabolizer"}

class Scenario(BaseModel):
    """Structured what-if produced from the clinician's question."""
    intervention: Optional[Literal["dose_change", "add_drug", "stop_drug"]] = None
    drug: Optional[str] = None
    from_dose_mg: Optional[float] = None
    to_dose_mg: Optional[float] = None
    horizon_days: int = 28

class Flag(BaseModel):
    severity: Literal["block", "warn"]
    code: str
    message: str
