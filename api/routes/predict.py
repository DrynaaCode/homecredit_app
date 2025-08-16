# api/routes/predict.py
from typing import Dict, Any, Optional
from fastapi import APIRouter, HTTPException
import logging

from api.utils.modeling import load_model_once, predict_for_client

router = APIRouter(prefix="/predict", tags=["Predict"])
logger = logging.getLogger("homecredit.routes.predict")

MODEL_PATH = "data/model.pkl"
_MODEL = load_model_once(MODEL_PATH)


@router.post("/", summary="Prédiction à partir d'un document client JSON")
def predict_client(client: Dict[str, Any]) -> Dict[str, Optional[float]]:
    if _MODEL is None:
        raise HTTPException(status_code=500, detail="Modèle non chargé")

    try:
        pred, prob = predict_for_client(_MODEL, client)
        return {"prediction": pred, "probability": prob}
    except Exception:
        logger.exception("Erreur pendant la prédiction")
        raise HTTPException(status_code=500, detail="Erreur lors de la prédiction")
