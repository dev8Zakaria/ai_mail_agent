"""Construit data/emails.json : une enveloppe (salutation, identité, date) par corps rédigé.

Chaque corps n'est utilisé qu'une fois : aucun corps n'est partagé entre plis de validation.
"""
import json
import random
from pathlib import Path

D = Path(__file__).resolve().parents[1] / "data"
R = random.Random(42)
corps = json.loads((D / "corps.json").read_text("utf-8"))
noms = ["Sara Alami", "Youssef Bennani", "Inès Laurent", "Karim Tazi", "Camille Moreau", "Omar Idrissi",
        "Lina Berrada", "Thomas Girard", "Nadia El Fassi", "Hugo Petit", "Salma Chraibi", "Mehdi Ouazzani"]
saluts = ["Bonjour,", "Bonjour Madame, Monsieur,", "Bonsoir,", "Madame, Monsieur,", "Salut,", ""]
fins = ["Cordialement,", "Merci d'avance.", "Bien à vous,", "Merci.", "Respectueusement,"]
idents = ["Je suis {n}, CNE {c}.", "Je m'appelle {n} (CNE : {c}).", "Mon nom est {n} et mon code est {c}."]
dates = [("10 décembre 2026", "2026-12-10"), ("05/01/2027", "2027-01-05"), ("15 janvier 2027", "2027-01-15")]
phrases = ["J'en ai besoin avant le {d}.", "Merci de répondre avant le {d}.", "La date concernée est le {d}."]

out = []
for intent, items in corps.items():
    assert len(items) == len(set(items)) == 30, intent
    for body in items:
        parts, g = [R.choice(saluts)], {"nom": None, "cne": None, "date": None}
        nom, cne = R.choice(noms), f"E13{R.randrange(10**7):07d}"
        mode = R.random()
        if mode < .5:
            parts.append(R.choice(idents).format(n=nom, c=cne))
            g.update(nom=nom, cne=cne)
        parts.append(body)
        if R.random() < .35:
            txt, iso = R.choice(dates)
            parts.append(R.choice(phrases).format(d=txt))
            g["date"] = iso
        parts.append(R.choice(fins))
        if .5 <= mode < .8:
            parts.append(nom)
            g["nom"] = nom
        out.append({"id": len(out) + 1, "texte": "\n".join(p for p in parts if p), "intent": intent, "entites": g})

(D / "emails.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), "utf-8")
print(len(out), "emails")
