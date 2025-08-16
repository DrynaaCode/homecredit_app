# api/utils/modeling.py
"""
Chargement du .pkl et prédiction pour un client.
- gère les pkls qui contiennent:
    dict {
        'preprocessor': ColumnTransformer,
        'features': [...],
        'has_target': bool,
        'target_name': str (opt)
        'model': pipeline ou estimator (opt)
    }
- accepte aussi si le .pkl est directement un estimator/pipeline (legacy).
- tolère les colonnes manquantes en les ajoutant (NaN) avant prédiction.
"""
import logging
import pickle
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

logger = logging.getLogger("homecredit.utils.modeling")

_MODEL_CACHE: Optional[Dict[str, Any]] = None


def load_model_once(path: str = "api/model.pkl") -> Optional[Dict[str, Any]]:
    """
    Charge le pkl et le met en cache. Retourne le dict chargé (ou None si introuvable).
    """
    global _MODEL_CACHE
    if _MODEL_CACHE is not None:
        return _MODEL_CACHE
    p = Path(path)
    if not p.exists():
        logger.warning("Model file not found: %s", path)
        return None
    try:
        with p.open("rb") as f:
            data = pickle.load(f)
        # normalize: si pkl contient directement un pipeline/estimator, wrap dans dict
        if not isinstance(data, dict):
            data = {"model": data, "features": None, "has_target": True}
        # ensure keys
        data.setdefault("features", None)
        data.setdefault("preprocessor", None)
        data.setdefault("has_target", bool(data.get("has_target", False)))
        _MODEL_CACHE = data
        logger.info("Model loaded from: %s", path)
        return _MODEL_CACHE
    except Exception as e:
        logger.exception("Erreur lors du chargement du model: %s", e)
        return None


def _ensure_features_df(features: Optional[List[str]], client: Dict[str, Any]) -> pd.DataFrame:
    """
    Construit un DataFrame à 1 ligne contenant toutes les colonnes attendues.
    Si features est None, on prend toutes les clés du client.
    Pour les colonnes manquantes on ajoute np.nan.
    """
    # start from client keys
    if features is None:
        cols = list(client.keys())
    else:
        cols = list(features)

    # build row dict ensuring all columns exist
    row = {}
    for c in cols:
        if c in client:
            row[c] = client[c]
        else:
            # manque -> mettre NaN (le préproc / imputer gérera)
            row[c] = np.nan

    df = pd.DataFrame([row], columns=cols)
    return df


def predict_for_client(pkl: Dict[str, Any], client: Dict[str, Any]) -> Tuple[Optional[Any], Optional[float]]:
    """
    pkl : dict retourné par load_model_once
    client : dict plat (les champs du document mongodb nettoyés)
    Retour: (prediction, probability) :
      - prediction peut être la classe prédite (ou score) ou None si impossible
      - probability est la probabilité de la classe positive (float) si disponible sinon None
    """
    if pkl is None:
        logger.warning("predict_for_client: aucun pkl fourni")
        return None, None

    model = pkl.get("model", None)
    features = pkl.get("features", None)

    # si on a un pipeline + modèle dans 'model'
    if model is None:
        logger.info("predict_for_client: pas de modèle de classification dans le pkl (seulement preproc?).")
        return None, None

    # construire DataFrame conforme aux features attendues
    X = _ensure_features_df(features, client)

    # Attempt to predict_proba -> if not available, try predict -> if pipeline expects extra columns, handle accordingly
    try:
        # si model est un pipeline (sklearn Pipeline) il attend les colonnes raw (donc X doit contenir features)
        proba = None
        pred = None

        # prefer predict_proba
        if hasattr(model, "predict_proba"):
            # sklearn pipeline.predict_proba attend un DataFrame avec les colonnes exactes du fit
            try:
                probs = model.predict_proba(X)
                # si binaire, proba[:,1], sinon none
                if probs.shape[1] >= 2:
                    proba = float(probs[:, 1][0])
                else:
                    proba = None
                # set pred if available
                if hasattr(model, "predict"):
                    pred = model.predict(X)[0]
                return pred, proba
            except Exception as e:
                logger.debug("predict_proba error, will try to diagnose: %s", e)
                # tenter d'identifier colonnes manquantes (sklearn soulève ValueError avec message)
                raise

        # fallback to predict only
        if hasattr(model, "predict"):
            try:
                pred = model.predict(X)[0]
                return pred, None
            except Exception as e:
                logger.exception("Erreur predict: %s", e)
                return None, None

        logger.warning("Modèle non compatible: pas de predict/proba.")
        return None, None
    except Exception as e:
        # diagnostic: si l'erreur vient de colonnes manquantes dans ColumnTransformer
        msg = str(e)
        logger.exception("Erreur predict_for_client: %s", msg)
        # si message contient "columns are missing", on renvoie info utile
        if "columns are missing" in msg or "columns are not in the dataframe" in msg:
            logger.error("predict_for_client: colonnes manquantes détectées. features attendues=%s", features)
        return None, None
