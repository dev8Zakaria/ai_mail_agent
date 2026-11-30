"""Évalue les 20 scénarios : python -m scripts.run_scenarios --provider demo|gemini|groq

Rien n'est exécuté : on s'arrête à la proposition soumise à l'approbation humaine.
"""
import argparse
import json
import time
import uuid

from langgraph.checkpoint.memory import MemorySaver

from app import agent, config, store


def conforme(s, p):
    if not p or p["outil"] != s["outil"]:
        return False
    return all(p["args"].get(k) in (v if isinstance(v, list) else [v]) for k, v in s["args"].items())


def main(provider, pause):
    store.init()
    g = agent.construire(MemorySaver())
    # Reprise : chaque résultat est enregistré dès qu'il est obtenu. Seules les pannes du fournisseur sont rejouées.
    partiel = config.STORAGE / f"scenarios_{provider}_partiel.json"
    res = [r for r in json.loads(partiel.read_text("utf-8")) if r["erreur"] in (None, "À traiter manuellement.")] if partiel.exists() else []
    faits = {r["titre"] for r in res}
    tous = json.loads((config.DATA / "scenarios.json").read_text("utf-8"))
    for s in tous:
        if s["titre"] in faits:
            continue
        t, rid = time.time(), uuid.uuid4().hex
        g.invoke({"run_id": rid, "email": s["email"], "force": provider}, agent.conf(rid))
        snap = g.get_state(agent.conf(rid))
        v = snap.values
        p, a = v.get("decision"), v["analyse"]
        res.append({"titre": s["titre"], "attendu": s["outil"], "obtenu": p["outil"] if p else None,
                    "ok": conforme(s, p), "intent_ok": a["intent"] == s["intent"], "intent": a["intent"],
                    "entites_ok": {k: a[k] == x for k, x in s["entites"].items()},
                    "erreur": next((e["detail"] for e in v["etapes"] if e["type"] == "erreur"), None),
                    "appels": v["nb"], "duree": round(time.time() - t, 2)})
        partiel.write_text(json.dumps(res, ensure_ascii=False, indent=1), "utf-8")
        r = res[-1]
        print("OK " if r["ok"] else "KO ", r["titre"], "|", r["attendu"], "→", r["obtenu"], "| intent", r["intent"], r["erreur"] or "", flush=True)
        time.sleep(pause)
    n = len(res)
    ordre = {s["titre"]: i for i, s in enumerate(tous)}
    res.sort(key=lambda r: ordre[r["titre"]])
    f = config.STORAGE / "scenarios_resultats.json"
    tout = json.loads(f.read_text("utf-8")) if f.exists() else {}
    tout[provider] = {"reussite": sum(r["ok"] for r in res) / n, "intent": sum(r["intent_ok"] for r in res) / n,
                      "entites": {k: sum(r["entites_ok"][k] for r in res) / n for k in ("nom", "cne", "date")},
                      "duree_moyenne": round(sum(r["duree"] for r in res) / n, 2), "details": res,
                      "date": time.strftime("%Y-%m-%d %H:%M")}
    f.write_text(json.dumps(tout, ensure_ascii=False, indent=1), "utf-8")
    partiel.unlink(missing_ok=True)
    print({k: v for k, v in tout[provider].items() if k != "details"})


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--provider", choices=["demo", "gemini", "groq"], required=True)
    ap.add_argument("--pause", type=float, default=None, help="secondes entre scénarios (quotas gratuits)")
    x = ap.parse_args()
    main(x.provider, x.pause if x.pause is not None else (0 if x.provider == "demo" else 15))
