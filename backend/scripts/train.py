"""Entraîne et évalue les classifieurs : python -m scripts.train (depuis backend/)."""
import time

from app import embeddings, intent

t = time.time()
print("embeddings disponibles :", embeddings.available(), f"({time.time() - t:.1f} s)", flush=True)
m = intent.entrainer()
print("modèle retenu :", m["modele_retenu"], f"({time.time() - t:.1f} s)")
for k, v in m["modeles"].items():
    print(f"{k:11} exactitude={v['accuracy']:.3f} macro-F1={v['macro_f1']:.3f}",
          {p["intent"]: round(p["f1"], 2) for p in v["par_intention"]})
print("entités :", {k: {a: round(b, 3) for a, b in v.items()} for k, v in m["entites"].items()})
