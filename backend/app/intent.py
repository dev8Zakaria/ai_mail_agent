"""Classification d'intention : TF-IDF vs embeddings, évaluation et réentraînement.

Les corrections de l'utilisateur ne servent qu'à l'entraînement : la validation croisée
est toujours mesurée sur le jeu de base.
"""
import json
import threading
from functools import lru_cache

import joblib
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_recall_fscore_support
from sklearn.model_selection import StratifiedKFold
from sklearn.pipeline import FeatureUnion, make_pipeline
from sklearn.feature_extraction.text import TfidfVectorizer

from . import embeddings
from .config import DATA, INTENTS, STORAGE
from .nlp import entites

MODEL_FILE = STORAGE / "intent.joblib"
METRICS_FILE = STORAGE / "intent_metrics.json"
SEUIL = 0.45
_lock = threading.Lock()


def _tfidf():
    return make_pipeline(
        FeatureUnion([
            ("mots", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, strip_accents="unicode")),
            ("car", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True, strip_accents="unicode")),
        ]),
        LogisticRegression(C=10, max_iter=2000),
    )


def _logreg():
    return LogisticRegression(C=20, max_iter=3000)


@lru_cache(maxsize=1)
def _base():
    d = json.loads((DATA / "emails.json").read_text("utf-8"))
    return [x["texte"] for x in d], np.array([x["intent"] for x in d])


def _fit(kind, X, y):
    return (_tfidf() if kind == "tfidf" else _logreg()).fit(X, y)


def _features(kind, texts):
    return list(texts) if kind == "tfidf" else embeddings.encode(texts)


def _take(X, idx):
    return [X[i] for i in idx] if isinstance(X, list) else X[idx]


def _concat(X, Z):
    if not len(Z):
        return X
    return X + Z if isinstance(X, list) else np.vstack([X, Z])


def _evaluer(kind, texts, y, extra_texts, extra_y):
    X, Z = _features(kind, texts), _features(kind, extra_texts) if extra_texts else []
    pred = np.empty(len(y), dtype=object)
    for tr, te in StratifiedKFold(5, shuffle=True, random_state=42).split(np.zeros(len(y)), y):
        m = _fit(kind, _concat(_take(X, tr), Z), np.concatenate([y[tr], extra_y]) if extra_texts else y[tr])
        pred[te] = m.predict(_take(X, te))
    p, r, f, _ = precision_recall_fscore_support(y, pred, labels=INTENTS, zero_division=0)
    return {
        "accuracy": float(accuracy_score(y, pred)),
        "macro_f1": float(f1_score(y, pred, average="macro")),
        "par_intention": [{"intent": i, "precision": float(a), "rappel": float(b), "f1": float(c)}
                          for i, a, b, c in zip(INTENTS, p, r, f)],
        "confusion": confusion_matrix(y, pred, labels=INTENTS).tolist(),
    }


def evaluer_entites():
    d = json.loads((DATA / "emails.json").read_text("utf-8"))
    out = {}
    for champ, typ in (("nom", "NOM"), ("cne", "CNE"), ("date", "DATE")):
        ok = tp = fp = fn = 0
        for x in d:
            gold = x["entites"][champ]
            got = next((e["valeur"] for e in entites(x["texte"]) if e["type"] == typ), None)
            ok += gold == got
            if got is not None and got == gold:
                tp += 1
            else:
                fp += got is not None
                fn += gold is not None
        out[champ] = {"exactitude": ok / len(d), "precision": tp / (tp + fp) if tp + fp else 1.0,
                      "rappel": tp / (tp + fn) if tp + fn else 1.0}
    return out


def entrainer(corrections=()):
    """corrections : liste de (texte, intention). Renvoie les métriques."""
    with _lock:
        texts, y = _base()
        et, ey = [c[0] for c in corrections], np.array([c[1] for c in corrections], dtype=object)
        kinds = ["tfidf"] + (["embeddings"] if embeddings.available() else [])
        scores = {k: _evaluer(k, texts, y, et, ey) for k in kinds}
        best = max(kinds, key=lambda k: scores[k]["macro_f1"])
        yy = np.concatenate([y, ey]) if et else y
        model = _fit(best, _features(best, texts + et), yy)
        joblib.dump({"kind": best, "model": model}, MODEL_FILE)
        m = {"nb_emails": len(texts), "nb_corrections": len(et), "modele_retenu": best,
             "intents": INTENTS, "modeles": scores, "entites": evaluer_entites()}
        METRICS_FILE.write_text(json.dumps(m, ensure_ascii=False, indent=1), "utf-8")
        _charger.cache_clear()
        return m


@lru_cache(maxsize=1)
def _charger():
    return joblib.load(MODEL_FILE)


def predire(text):
    if not MODEL_FILE.exists():
        entrainer()
    b = _charger()
    proba = b["model"].predict_proba(_features(b["kind"], [text]))[0]
    ordre = np.argsort(proba)[::-1]
    cl = b["model"].classes_
    return {"intent": str(cl[ordre[0]]), "confiance": float(proba[ordre[0]]), "modele": b["kind"],
            "incertain": bool(proba[ordre[0]] < SEUIL),
            "scores": [{"intent": str(cl[i]), "score": float(proba[i])} for i in ordre]}


def metriques():
    return json.loads(METRICS_FILE.read_text("utf-8")) if METRICS_FILE.exists() else entrainer()
