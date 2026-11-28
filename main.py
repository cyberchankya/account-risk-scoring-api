# main.py
from fastapi import FastAPI
from schemas import ScoreRequest, ScoreResponse, BatchRequest, BatchResponse
from model import score_one, score_batch

app = FastAPI(
    title="Account Risk Scoring API",
    description="AI-based account compromise risk scoring with SHAP explanations.",
    version="0.1.0",
)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/score", response_model=ScoreResponse)
def score(req: ScoreRequest):
    payload = req.model_dump(exclude={"user"})
    result = score_one(payload)
    result["user"] = req.user
    return result


@app.post("/batch-score", response_model=BatchResponse)
def batch_score(req: BatchRequest):
    users = [u.model_dump() for u in req.users]
    return {"results": score_batch(users)}
