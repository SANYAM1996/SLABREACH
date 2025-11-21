from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
import joblib
import os
import pandas as pd

# ---------- 1. Pydantic schema ----------

class FundOnboardingFeatures(BaseModel):
    fund_type: str
    jurisdiction: str
    client_segment: str
    project_manager_seniority: str
    kickoff_month: int
    num_subfunds: int
    num_share_classes: int
    complexity_score: int
    kyc_missing_count: int
    num_regulatory_touchpoints: int
    assigned_team_load: float
    early_blocker_count: int
    sla_days: int


# ---------- 2. Load model (same as training env) ----------

BASE_DIR = os.path.dirname(os.path.abspath(__file__))      # /app/src in Docker
PROJECT_ROOT = os.path.join(BASE_DIR, "..")                # /app
MODEL_PATH = os.path.join(PROJECT_ROOT, "models", "fund_delay_risk_model.pkl")

model = joblib.load(MODEL_PATH)


# ---------- 3. FastAPI app & templates ----------

app = FastAPI(
    title="Fund Onboarding Delay Risk API",
    description="Predicts risk of SLA breach for fund onboarding projects.",
    version="1.0.0",
)

# templates/ folder lives at project root: /app/templates
templates = Jinja2Templates(directory="templates")


# ---------- 4. UI route (home) ----------

@app.get("/", response_class=HTMLResponse)
def ui_home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


# ---------- 5. Health check ----------

@app.get("/health")
def health_check():
    return {"status": "ok"}


# ---------- 6. Prediction endpoint ----------

@app.post("/predict")
def predict_delay_risk(features: FundOnboardingFeatures):
    # Build DataFrame exactly like in your local test
    row = {
        "fund_type": features.fund_type,
        "jurisdiction": features.jurisdiction,
        "client_segment": features.client_segment,
        "project_manager_seniority": features.project_manager_seniority,
        "kickoff_month": features.kickoff_month,
        "num_subfunds": features.num_subfunds,
        "num_share_classes": features.num_share_classes,
        "complexity_score": features.complexity_score,
        "kyc_missing_count": features.kyc_missing_count,
        "num_regulatory_touchpoints": features.num_regulatory_touchpoints,
        "assigned_team_load": features.assigned_team_load,
        "early_blocker_count": features.early_blocker_count,
        "sla_days": features.sla_days,
    }

    df_input = pd.DataFrame([row])

    probs = model.predict_proba(df_input)[0]
    prob_no_breach = float(probs[0])
    prob_breach = float(probs[1])

    if prob_breach >= 0.6:
        risk_label = "High"
    elif prob_breach >= 0.3:
        risk_label = "Medium"
    else:
        risk_label = "Low"

    return {
        "breach_probability": prob_breach,
        "no_breach_probability": prob_no_breach,
        "risk_label": risk_label,
        "input": row,
    }
