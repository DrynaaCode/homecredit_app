# api/routes/clients.py
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Query, Path, HTTPException
import logging

import pandas as pd

from api.database import collection_clients
from api.models.client import ClientModel  # suppose que tu as ClientModel.list/get_by_sk_id
from api.utils.cleaning import normalize_mongo_doc
from api.utils.modeling import load_model_once, predict_for_client

router = APIRouter(prefix="/clients", tags=["Clients"])
logger = logging.getLogger("homecredit.routes.clients")

DEFAULT_LIMIT = 50
MAX_LIMIT = 1000

# charge le modèle à la première requête (singleton)
MODEL_PATH = "data/model.pkl"
MODEL = load_model_once(MODEL_PATH)


@router.get("/", summary="Lister les clients", description="Retourne une page de clients")
def list_clients(
    skip: int = Query(0, ge=0, description="Offset"),
    limit: int = Query(DEFAULT_LIMIT, ge=1, le=MAX_LIMIT, description=f"Limit (1..{MAX_LIMIT})"),
    q: Optional[str] = Query(None, description="Recherche texte simple sur le champ 'name' (regex, case-insensitive)")
) -> Dict[str, Any]:
    """
    Récupère une page de clients depuis la collection Mongo.
    """
    try:
        items = ClientModel.list(collection_clients, skip=skip, limit=limit, q=q)
    except Exception:
        logger.exception("Erreur DB lors de list_clients")
        raise HTTPException(status_code=500, detail="Erreur lors de la lecture en base")

    # Nettoyage + renommer _id -> id
    items_clean = [normalize_mongo_doc(doc) for doc in items]

    try:
        total = ClientModel.count(collection_clients, q=q)
    except Exception:
        logger.exception("Erreur count clients")
        total = len(items_clean)  # fallback

    return {"total_count": total, "items": items_clean, "skip": skip, "limit": limit}


@router.get("/{client_id}", summary="Infos client + prediction",
            description="Récupère les infos du client par SK_ID_CURR (entier) ou par _id (hex string).")
def get_client_and_predict(
    client_id: str = Path(..., description="SK_ID_CURR (int) ou ObjectId hex string")
) -> Dict[str, Any]:
    """
    Récupère un client puis effectue la prédiction (si modèle disponible).
    - Si client_id est convertible en int, on cherche par SK_ID_CURR.
    - Sinon on cherche par _id (ObjectId string).
    """
    # 1) Récupérer le doc
    try:
        # essayer SK_ID_CURR (cas d'usage fréquent dans ton projet)
        try:
            sk = int(client_id)
            doc = ClientModel.get_by_sk_id(collection_clients, sk)
        except ValueError:
            # pas un int -> tenter par _id / ObjectId string
            doc = ClientModel.get_by_id(collection_clients, client_id)
    except Exception:
        logger.exception("Erreur DB lors de get_by_id/get_by_sk_id(%s)", client_id)
        raise HTTPException(status_code=500, detail="Erreur lors de la récupération en base")

    if doc is None:
        raise HTTPException(status_code=404, detail="Client non trouvé")

    # 2) Nettoyage document (NaN->None, ObjectId->str, renommer _id -> id)
    doc_clean = normalize_mongo_doc(doc)

    # 3) Calculer prediction si modèle chargé
    prediction = None
    proba = None
    if MODEL is not None:
        try:
            # predict_for_client renvoie (score, prob) -> score can be model output, prob probability (0..1) if available
            score, prob = predict_for_client(MODEL, doc_clean)
            prediction = score
            proba = prob
        except Exception:
            logger.exception("Erreur lors de la prédiction pour client %s", client_id)
            # on ne lève pas d'erreur 500: on renvoie les infos client sans la prediction
            prediction = None
            proba = None

    result = {"client": doc_clean, "prediction": prediction, "probability": proba}
    return result
