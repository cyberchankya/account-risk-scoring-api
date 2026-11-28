# Account Risk Scoring API

AI-based account compromise detection with SHAP explanations.

## Endpoints
- `GET  /health`
- `POST /score`
- `POST /batch-score`

## Run
python -m uvicorn main:app --reload --port 8000

## Test
python -m pytest -v

## Known limitations
Trained on 5 synthetic accounts, 1 positive — overfit by construction.
