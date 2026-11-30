"""Graphe LangGraph : analyser → décider → (chercher ↺) → approbation humaine → exécuter."""
import operator
import sqlite3
from datetime import datetime
from typing import Annotated, TypedDict

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from . import intent, llm, nlp, tools
from .config import MAX_SEARCHES, MAX_STEPS, STORAGE


class Etat(TypedDict, total=False):
    run_id: str
    email: str
    force: str | None
    analyse: dict
    observations: Annotated[list, operator.add]
    erreurs: Annotated[list, operator.add]
    etapes: Annotated[list, operator.add]
    nb: int
    decision: dict | None
    proposition: dict | None
    resultat: dict | None
    statut: str


def etape(type_, titre, detail="", **k):
    return {"type": type_, "titre": titre, "detail": detail, "heure": datetime.now().isoformat(timespec="seconds"), **k}


def n_analyser(s):
    a = nlp.analyser(s["email"])
    p = intent.predire(s["email"])
    a.update(intent=p["intent"], confiance=p["confiance"], incertain=p["incertain"], scores=p["scores"], modele_intent=p["modele"])
    return {"analyse": a, "nb": 0, "etapes": [etape("analyse", "Analyse NLP locale",
            f"{a['intent']} ({a['confiance']:.0%}), urgence {a['urgence']['niveau']}, {len(a['entites'])} entité(s)")]}


def n_decider(s):
    ok = len(s.get("observations", [])) < MAX_SEARCHES and s["nb"] < MAX_STEPS - 1
    try:
        d = llm.decider(s["email"], s["analyse"], s.get("observations", []), s.get("erreurs", []), ok, s.get("force"))
    except llm.LLMIndisponible as e:
        return {"statut": "erreur", "decision": None, "nb": s["nb"] + 1,
                "etapes": [etape("erreur", "Aucun LLM disponible", str(e))]}
    et = [etape("alerte", f"{x['fournisseur']} a échoué, passage au suivant", x["erreur"]) for x in d["echecs"]]
    et.append(etape("decision", f"Outil choisi : {tools.LIBELLES.get(d['outil'], d['outil'])}",
                    d["args"].get("query", ""), fournisseur=d["fournisseur"]))
    if d["outil"] == "search_rules" and not ok:
        return {"decision": None, "proposition": None, "nb": s["nb"] + 1, "etapes": et,
                "erreurs": ["Nombre maximal de recherches atteint : choisis une action."]}
    args, err = tools.valider(d["outil"], d["args"], s["email"])
    if err:
        et.append(etape("refus", "Proposition refusée par la validation", " ".join(err)))
        return {"decision": None, "nb": s["nb"] + 1, "etapes": et, "erreurs": [f"{d['outil']} : {e}" for e in err]}
    return {"decision": {"outil": d["outil"], "args": args, "fournisseur": d["fournisseur"]}, "nb": s["nb"] + 1, "etapes": et}


def route(s):
    if s.get("statut") == "erreur":
        return END
    d = s.get("decision")
    if d:
        return "chercher" if d["outil"] == "search_rules" else "approuver"
    return "decider" if s["nb"] < MAX_STEPS else "abandon"


def n_chercher(s):
    q = s["decision"]["args"]
    r = tools.chercher(q)
    return {"observations": [{"query": q["query"], "resultats": r}], "decision": None,
            "etapes": [etape("recherche", "Règlement consulté", " · ".join(x["titre"] for x in r), resultats=r)]}


def n_approuver(s):
    """Suspend le graphe : aucune action d'écriture sans décision humaine."""
    rep = interrupt(s["decision"])
    if rep["decision"] == "rejeter":
        return {"statut": "rejete", "proposition": s["decision"], "decision": None,
                "etapes": [etape("rejet", "Action rejetée par l'utilisateur")]}
    d = s["decision"]
    # L'humain peut corriger les champs ; les règles métier sont revérifiées (email=None : il peut saisir un CNE).
    args, err = tools.valider(d["outil"], rep.get("args") or d["args"], None)
    if err:
        return {"statut": "erreur", "decision": None, "etapes": [etape("erreur", "Modification invalide", " ".join(err))]}
    modif = args != d["args"]
    return {"statut": "approuve", "proposition": {**d, "args": args},
            "etapes": [etape("approbation", "Action approuvée" + (" après modification" if modif else ""))]}


def n_executer(s):
    p = s["proposition"]
    r = tools.executer(p["outil"], p["args"], s["run_id"])
    det = r.get("attestation") or r.get("ticket") or "Réponse enregistrée comme brouillon"
    return {"resultat": r, "statut": "termine", "etapes": [etape("execution", "Action exécutée", det)]}


def n_abandon(s):
    return {"statut": "erreur", "etapes": [etape("erreur", "Aucune action valide proposée", "À traiter manuellement.")]}


def construire(checkpointer):
    g = StateGraph(Etat)
    for n, f in (("analyser", n_analyser), ("decider", n_decider), ("chercher", n_chercher),
                 ("approuver", n_approuver), ("executer", n_executer), ("abandon", n_abandon)):
        g.add_node(n, f)
    g.add_edge(START, "analyser")
    g.add_edge("analyser", "decider")
    g.add_conditional_edges("decider", route, ["chercher", "approuver", "decider", "abandon", END])
    g.add_edge("chercher", "decider")
    g.add_conditional_edges("approuver", lambda s: "executer" if s["statut"] == "approuve" else END, ["executer", END])
    g.add_edge("executer", END)
    g.add_edge("abandon", END)
    return g.compile(checkpointer=checkpointer)


_graphe = None


def graphe():
    global _graphe
    if _graphe is None:
        _graphe = construire(SqliteSaver(sqlite3.connect(STORAGE / "graphe.db", check_same_thread=False)))
    return _graphe


def conf(rid):
    return {"configurable": {"thread_id": rid}, "recursion_limit": 40}


def vue(rid):
    """État lisible par l'interface."""
    snap = graphe().get_state(conf(rid))
    v = snap.values
    attente = bool(snap.next) and snap.next[0] == "approuver"
    return {"run_id": rid, "statut": "attente" if attente else v.get("statut", "en_cours"),
            "analyse": v.get("analyse"), "etapes": v.get("etapes", []),
            "proposition": v.get("decision") if attente else v.get("proposition"), "resultat": v.get("resultat")}
