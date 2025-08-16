# api/utils/cleaning.py
import math
import numbers
from typing import Any
from bson import ObjectId

import numpy as np
import pandas as pd

def _to_python_scalar(x: Any):
    """
    Convertit un scalaire numpy/pandas en type python natif (int/float/bool/str),
    ou retourne None pour NaN/inf.
    """
    # numpy scalar (np.int64, np.float64, np.bool_)
    if isinstance(x, np.generic):
        try:
            py = x.item()  # convertit en python natif
        except Exception:
            py = float(x)
        # traiter inf/nan
        try:
            if isinstance(py, float) and not math.isfinite(py):
                return None
        except Exception:
            pass
        return py

    # pandas NA (pd.NA)
    if x is pd.NA:
        return None

    # pandas Timestamp
    if isinstance(x, pd.Timestamp):
        return x.isoformat()

    # numpy arrays -> list
    if isinstance(x, (np.ndarray,)):
        return [_to_python_scalar(v) for v in x.tolist()]

    return x


def clean_nan(obj: Any) -> Any:
    """
    Nettoie récursivement :
    - bson.ObjectId -> str
    - numpy / pandas scalars -> python natifs
    - np.nan / inf / pd.NA -> None
    - pandas Timestamps -> ISO strings
    Retour safe pour JSON / FastAPI.
    """
    # dict
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            out[k] = clean_nan(v)
        return out

    # list / tuple / set
    if isinstance(obj, (list, tuple, set)):
        return [clean_nan(v) for v in obj]

    # ObjectId -> str
    if isinstance(obj, ObjectId):
        return str(obj)

    # numpy / pandas scalars and arrays
    obj = _to_python_scalar(obj)

    # numbers: check for inf/nan
    if isinstance(obj, numbers.Number):
        try:
            if not math.isfinite(float(obj)):
                return None
        except Exception:
            return None
        # convert numpy numbers again (safe-guard)
        if isinstance(obj, (np.integer,)):
            return int(obj)
        if isinstance(obj, (np.floating,)):
            return float(obj)
        return obj

    # strings, booleans, None
    if obj is None:
        return None

    # Catch pandas 'NA'-like reprs
    if isinstance(obj, str) and obj == "<NA>":
        return None

    return obj
