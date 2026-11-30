"""Recherche dans le règlement : embeddings si disponibles, sinon TF-IDF."""
import re
from functools import lru_cache

from sklearn.feature_extraction.text import TfidfVectorizer

from . import embeddings
from .config import DATA


@lru_cache(maxsize=1)
def articles():
    txt = (DATA / "reglement.md").read_text("utf-8")
    return [{"titre": t.strip(), "texte": c.strip()}
            for t, c in re.findall(r"^## (.+?)\n(.+?)(?=^## |\Z)", txt, re.S | re.M)]


@lru_cache(maxsize=1)
def _index():
    docs = [f"{a['titre']}. {a['texte']}" for a in articles()]
    if embeddings.available():
        return None, embeddings.encode(docs, "passage: ")
    v = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True, strip_accents="unicode")
    return v, v.fit_transform(docs)


def rechercher(query: str, k: int = 3) -> list[dict]:
    v, M = _index()
    s = (M @ v.transform([query]).T).toarray().ravel() if v else M @ embeddings.encode([query])[0]
    return [{**articles()[i], "score": round(float(s[i]), 3)} for i in s.argsort()[::-1][:k]]
