# api/utils/train_save_model.py
"""
Script pour préparer un modèle et sauvegarder un .pkl utilisable par l'API.

Usage exemple:
  python train_save_model.py --csv ../application_train.csv --out ../api/model.pkl --target TARGET

Si la colonne target est absente, le script ajustera et sauvra uniquement le préprocesseur
(util pour l'inférence si tu as déjà un classifieur ailleurs).
"""
import argparse
import os
import pickle
import sys
from typing import List

import pandas as pd
import numpy as np
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler, OneHotEncoder

# Classifier
from sklearn.ensemble import RandomForestClassifier

# Compatibility helper for OneHotEncoder param name (sparse vs sparse_output)
def make_ohe(**kwargs):
    """Crée OneHotEncoder compatible avec la version sklearn installée."""
    try:
        # sklearn >= 1.2 uses sparse_output
        return OneHotEncoder(sparse_output=False, handle_unknown="ignore", **kwargs)
    except TypeError:
        # fallback for older sklearn
        return OneHotEncoder(sparse=False, handle_unknown="ignore", **kwargs)

def build_preprocessor(X: pd.DataFrame):
    # détecte colonnes numériques vs catégoriques
    num_cols = X.select_dtypes(include=[np.number]).columns.tolist()
    cat_cols = X.select_dtypes(include=["object", "category", "bool"]).columns.tolist()

    # enlever colonnes qui sont en fait cibles ou identifiants: (on ne connaît pas ici)
    # On part du principe que SK_ID_CURR est présent: l'utilisateur l'enlève plus haut.
    num_pipeline = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
    ])
    cat_pipeline = Pipeline([
        ("imputer", SimpleImputer(strategy="constant", fill_value="__MISSING__")),
        ("ohe", make_ohe()),  # gère sparse_output/sparse selon version sklearn
    ])

    transformers = []
    if num_cols:
        transformers.append(("num", num_pipeline, num_cols))
    if cat_cols:
        transformers.append(("cat", cat_pipeline, cat_cols))

    preproc = ColumnTransformer(transformers=transformers, remainder="drop", sparse_threshold=0.0)
    features = num_cols + cat_cols
    return preproc, features

def main():
    parser = argparse.ArgumentParser(description="Train and save model/pipeline for HomeCredit API")
    parser.add_argument("--csv", required=True, help="Chemin vers le CSV (train ou test)")
    parser.add_argument("--out", required=True, help="Chemin de sortie du .pkl (ex: api/model.pkl)")
    parser.add_argument("--target", default="TARGET", help="Nom de la colonne target dans le CSV (défaut TARGET)")
    parser.add_argument("--id-cols", default="SK_ID_CURR", help="Colonnes ID séparées par des virgules (ex: SK_ID_CURR)")
    parser.add_argument("--train", action="store_true", help="Forcer l'entraînement (nécessite la colonne target).")
    parser.add_argument("--n-estimators", type=int, default=100, help="Nombre d'arbres pour le RandomForest (si entraînement).")
    args = parser.parse_args()

    csv_path = args.csv
    out_path = args.out
    target_name = args.target
    id_cols = [c.strip() for c in args.id_cols.split(",") if c.strip()]

    if not os.path.exists(csv_path):
        print(f"[!] CSV introuvable: {csv_path}", file=sys.stderr)
        sys.exit(2)

    print(f"[i] Chargement {csv_path} ...")
    df = pd.read_csv(csv_path)
    print(f"[i] Chargé {len(df)} lignes depuis {csv_path}")

    has_target = target_name in df.columns
    if not has_target:
        print(f"[i] Aucune colonne cible '{target_name}' trouvée. On fitera uniquement le préprocesseur pour l'inférence.")
    else:
        print(f"[i] Colonne cible '{target_name}' détectée. On entraînera un modèle (si --train ou par défaut).")

    # supprimer colonnes id (ne pas les utiliser comme features)
    present_id_cols = [c for c in id_cols if c in df.columns]
    if present_id_cols:
        print(f"[i] Colonnes id détectées et enlevées de l'entraînement: {present_id_cols}")
        df_features = df.drop(columns=present_id_cols)
    else:
        df_features = df.copy()

    # si target présente, séparer X/y
    if has_target:
        y = df_features[target_name]
        X = df_features.drop(columns=[target_name])
    else:
        X = df_features
        y = None

    # construire préprocesseur sur X
    preproc, features = build_preprocessor(X)
    # fitter le préprocesseur pour que OneHotEncoder apprenne les catégories
    print("[i] Fit du préprocesseur sur les données ...")
    try:
        preproc.fit(X)
    except Exception as e:
        print("[!] Erreur lors du fit du préprocesseur:", e, file=sys.stderr)
        raise

    result = {
        "model": None,
        "preprocessor": preproc,
        "features": features,
        "has_target": False,
        "target_name": target_name if has_target else None,
    }

    # si on a la target, entraîner un classifieur
    if has_target:
        print("[i] Entraînement du classifieur RandomForest ...")
        clf = RandomForestClassifier(n_estimators=args.n_estimators, random_state=42, n_jobs=-1)
        pipeline = Pipeline([
            ("preproc", preproc),
            ("clf", clf),
        ])
        # Attention: si dataset très volumineux, tu peux échantillonner ou faire CV
        try:
            pipeline.fit(X, y)
            print("[i] Entraînement terminé.")
            result["model"] = pipeline
            result["has_target"] = True
        except Exception as e:
            print("[!] Erreur lors de l'entraînement:", e, file=sys.stderr)
            raise

    # sauvegarde
    out_dir = os.path.dirname(out_path)
    if out_dir and not os.path.exists(out_dir):
        os.makedirs(out_dir, exist_ok=True)

    with open(out_path, "wb") as f:
        pickle.dump(result, f)
    print(f"[i] Modèle sauvegardé dans: {out_path}")
    print("[i] Contenu sauvegardé keys:", list(result.keys()))
    if result["has_target"]:
        print("[i] Le .pkl contient un pipeline complet (préproc + classifieur). predict/predict_proba disponibles.")
    else:
        print("[i] Le .pkl contient uniquement le préprocesseur. Pas de prédiction possible tant qu'il n'y a pas de 'model' dans le .pkl.")

if __name__ == "__main__":
    main()
