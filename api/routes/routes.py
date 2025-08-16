# api/routes/routes.py
from typing import Optional, Tuple, Any
import logging

from fastapi import APIRouter, Query, HTTPException
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse

import numpy as np

from api.database import collection_clients
from api.models.client import ClientModel
from api.utils.cleaning import clean_nan
from api.utils.modeling import load_model_once, predict_for_client

logger = logging.getLogger("homecredit.routes.clients")

router = APIRouter(prefix="/clients", tags=["Clients"])

MAX_LIMIT = 1000
_DEFAULT_LIMIT = 50

# charger le modèle (peut être None si pas trouvé/compatible)
_MODEL = None
try:
    _MODEL = load_model_once("api/model.pkl")
    logger.info("Model loaded for routes.")
except Exception:
    logger.exception("Impossible de charger le modèle au démarrage; prédictions désactivées.")


def _to_py_scalar(x: Any):
    """Convertit numpy scalars en types Python natifs."""
    if isinstance(x, np.generic):
        try:
            return x.item()
        except Exception:
            # dernier recours
            if np.issubdtype(type(x), np.integer):
                return int(x)
            if np.issubdtype(type(x), np.floating):
                return float(x)
    return x


@router.get("/")
def list_clients(
    skip: int = Query(0, ge=0, description="Offset"),
    limit: int = Query(_DEFAULT_LIMIT, ge=1, le=MAX_LIMIT, description=f"Limit (1..{MAX_LIMIT})"),
    q: Optional[str] = Query(None, description="Recherche simple sur le champ name (regex, insensible à la casse)")
):
    """
    Retourne une page de clients.
    - skip : offset
    - limit: nombre d'éléments
    - q : recherche texte (sur le champ 'name')
    """
    try:
        items = ClientModel.list(collection_clients, skip=skip, limit=limit, q=q)
        total = ClientModel.count(collection_clients, q=q)
    except Exception:
        logger.exception("Erreur DB lors de list_clients")
        raise HTTPException(status_code=500, detail="Erreur base de données")

    # Nettoyage JSON-safe de chaque item
    safe_items = []
    for it in items:
        if "_id" in it:
            it["id"] = str(it["_id"])
            del it["_id"]
        safe_items.append(clean_nan(it))

    payload = {"total_count": total, "items": safe_items, "skip": skip, "limit": limit}
    return JSONResponse(content=jsonable_encoder(payload))


@router.get("/{sk_id_curr}")
def get_client_and_predict(sk_id_curr: str):
    """
    Récupère un client par son SK_ID_CURR (ex: 100002) et renvoie les infos + prediction.
    """
    # 1) récupération du document client
    try:
        # essayer d'utiliser une méthode dédiée si présente
        if hasattr(ClientModel, "get_by_sk_id"):
            doc = ClientModel.get_by_sk_id(collection_clients, sk_id_curr)
        else:
            # fallback: chercher dans la collection par champ SK_ID_CURR
            # SK_ID_CURR est souvent stocké en int ; on tente la conversion
            try:
                key = int(sk_id_curr)
            except Exception:
                key = sk_id_curr
            doc = collection_clients.find_one({"SK_ID_CURR": key})
    except Exception:
        logger.exception("Erreur DB lors de get_by_sk_id(%s)", sk_id_curr)
        raise HTTPException(status_code=500, detail="Erreur base de données")

    if doc is None:
        raise HTTPException(status_code=404, detail="Client non trouvé")

    # remplacer _id par id (string)
    if "_id" in doc:
        doc["id"] = str(doc["_id"])
        del doc["_id"]

    # préparer données pour la prédiction
    # on donne une copie au prédicteur (selon implémentation il peut exiger np.nan pour valeurs manquantes)
    doc_for_pred = dict(doc)

    # 2) prédiction (si modèle disponible)
    prediction = None
    probability = None
    if _MODEL is not None:
        try:
            result = predict_for_client(_MODEL, doc_for_pred)
            # predict_for_client peut renvoyer (pred, proba) ou juste pred
            if isinstance(result, tuple) or isinstance(result, list):
                if len(result) >= 2:
                    raw_pred, raw_proba = result[0], result[1]
                elif len(result) == 1:
                    raw_pred, raw_proba = result[0], None
                else:
                    raw_pred, raw_proba = None, None
            else:
                raw_pred, raw_proba = result, None

            prediction = _to_py_scalar(raw_pred)
            probability = _to_py_scalar(raw_proba)
        except Exception:
            logger.exception("Erreur lors de la prédiction pour client %s", sk_id_curr)
            # on ne lève pas d'erreur 500 ici : on renvoie le client même si la prédiction échoue

    # 3) construire le document de sortie
    doc_out = dict(doc)  # contient déjà 'id' à la place de '_id'
    doc_out["prediction"] = prediction
    doc_out["probability"] = probability

    # nettoyage final (ObjectId -> str, np.nan/inf -> None, numpy scalars -> python)
    doc_clean = clean_nan(doc_out)

    # s'assurer dict
    if not isinstance(doc_clean, dict):
        logger.error("doc_clean n'est pas un dict (type=%s)", type(doc_clean))
        raise HTTPException(status_code=500, detail="Erreur interne: réponse invalide")

    return JSONResponse(content=jsonable_encoder(doc_clean))
