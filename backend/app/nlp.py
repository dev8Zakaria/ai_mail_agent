"""Analyse locale : tokenisation, entités (nom, CNE, date), urgence et sentiment."""
import re
from datetime import datetime
from functools import lru_cache

import dateparser
import spacy

CNE = re.compile(r"\b[A-Za-z]\d{9}\b")
_MOIS = "janvier|février|fevrier|mars|avril|mai|juin|juillet|août|aout|septembre|octobre|novembre|décembre|decembre"
DATE = re.compile(rf"\b(?:\d{{1,2}}[/-]\d{{1,2}}[/-]\d{{4}}|(?:1er|\d{{1,2}})\s+(?:{_MOIS})(?:\s+\d{{4}})?)\b", re.I)
_P = r"[A-ZÀ-Ý][a-zà-ÿ'’-]+"
# [ ] et non \s : un nom ne franchit jamais une fin de ligne.
NOM = re.compile(rf"(?:[Jj]e suis|[Jj]e m['’]appelle|[Mm]on nom est)[ ]+({_P}(?:[ ]+{_P}){{1,3}})")
SIGNATURE = re.compile(rf"^{_P}(?:[ ]+{_P}){{1,3}}$")

URGENT = re.compile(r"\burgen\w*|\bau plus vite\b|\bimm[ée]diat\w*|\bd[èe]s que possible\b|\baujourd['’]hui\b|\bdemain\b|\bavant le\b|\bau plus tard\b", re.I)
TRES_URGENT = re.compile(r"\burgen\w*|\bimm[ée]diat\w*|\bau plus vite\b", re.I)
NEGATIF = re.compile(r"inadmissible|scandaleu|d[ée]çu|m[ée]content|inacceptable|injuste|insupportable|abus[ée]|conteste|proteste|r[ée]clame|plains|refuse|exige|anormal", re.I)
POSITIF = re.compile(r"\bmerci (?:beaucoup|infiniment)|\bravo\b|\bexcellent|\bsatisfait|\breconnaissant", re.I)


@lru_cache(maxsize=1)
def _nlp():
    return spacy.load("fr_core_news_md", exclude=["lemmatizer"])


def _date_iso(text: str) -> str | None:
    d = dateparser.parse(text.lower().replace("1er", "1"), languages=["fr"],
                         settings={"DATE_ORDER": "DMY", "PREFER_DATES_FROM": "future"})
    return d.date().isoformat() if d else None


def entites(text: str) -> list[dict]:
    """Entités avec positions, pour les surligner dans l'interface."""
    out = []
    for m in CNE.finditer(text):
        out.append({"type": "CNE", "texte": m.group(), "valeur": m.group().upper(), "debut": m.start(), "fin": m.end()})
    for m in DATE.finditer(text):
        if iso := _date_iso(m.group()):
            out.append({"type": "DATE", "texte": m.group(), "valeur": iso, "debut": m.start(), "fin": m.end()})
    if m := NOM.search(text):
        out.append({"type": "NOM", "texte": m.group(1), "valeur": m.group(1), "debut": m.start(1), "fin": m.end(1)})
    else:
        pos = 0
        lignes = []
        for l in text.split("\n"):
            lignes.append((pos, l))
            pos += len(l) + 1
        for debut, l in [x for x in lignes if x[1].strip()][-2:]:
            s = l.strip()
            if SIGNATURE.match(s) and not s.lower().startswith(("bien ", "merci", "madame", "bonjour")):
                d = debut + l.index(s)
                out.append({"type": "NOM", "texte": s, "valeur": s, "debut": d, "fin": d + len(s)})
                break
        else:
            for e in _nlp()(text).ents:  # dernier recours : modèle statistique
                if e.label_ == "PER" and len(e.text.split()) >= 2 and "\n" not in e.text:
                    out.append({"type": "NOM", "texte": e.text, "valeur": e.text, "debut": e.start_char, "fin": e.end_char})
                    break
    return sorted(out, key=lambda e: e["debut"])


def urgence(text: str, today: datetime | None = None) -> dict:
    today = (today or datetime.now()).date()
    motifs = sorted({m.group().lower() for m in URGENT.finditer(text)})
    niveau = "haute" if TRES_URGENT.search(text) else "moyenne" if motifs else "normale"
    for m in DATE.finditer(text):
        if iso := _date_iso(m.group()):
            j = (datetime.fromisoformat(iso).date() - today).days
            if 0 <= j <= 3:
                niveau = "haute"
                motifs.append(f"échéance dans {j} j")
    return {"niveau": niveau, "motifs": motifs}


def sentiment(text: str) -> str:
    n, p = len(NEGATIF.findall(text)), len(POSITIF.findall(text))
    return "négatif" if n > p else "positif" if p > n else "neutre"


def analyser(text: str) -> dict:
    doc = _nlp()(text)
    ents = entites(text)

    def first(t):
        return next((e["valeur"] for e in ents if e["type"] == t), None)

    return {
        "nb_tokens": sum(not t.is_space for t in doc),
        "nb_phrases": sum(1 for _ in doc.sents),
        "tokens": [t.text for t in doc if not t.is_space][:60],
        "entites": ents,
        "nom": first("NOM"), "cne": first("CNE"), "date": first("DATE"),
        "urgence": urgence(text), "sentiment": sentiment(text),
    }
