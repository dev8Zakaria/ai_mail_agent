"""API FastAPI. Démarrage : uvicorn app.main:app --port 8000 (depuis backend/)."""
import io
import json
import logging
from contextlib import asynccontextmanager
from typing import Literal

from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.responses import FileResponse, StreamingResponse
from langgraph.types import Command
from pydantic import BaseModel, Field
from pypdf import PdfReader

from . import agent, config, embeddings, intent, llm, nlp, store, tools

log = logging.getLogger(__name__)
MAX_UPLOAD = 5 * 1024 * 1024


@asynccontextmanager
async def lifespan(app):
    store.init()
    intent.predire("préchauffage")
    nlp.analyser("préchauffage")
    yield


app = FastAPI(title="Agent de scolarité", lifespan=lifespan)


class Email(BaseModel):
    email: str = Field(min_length=3, max_length=config.MAX_EMAIL_CHARS)


class Decision(BaseModel):
    decision: Literal["approuver", "rejeter"]
    args: dict | None = None


class Correction(BaseModel):
    intent: Literal["attestation", "notes", "absence", "inscription", "reclamation", "question"]


class StatutTicket(BaseModel):
    statut: Literal["ouvert", "en_cours", "resolu"]


def sauver(rid):
    v = agent.vue(rid)
    store.maj_run(rid, v["statut"], (v["analyse"] or {}).get("intent"), v)
    return v


@app.get("/api/health")
def health():
    f = llm.fournisseurs()
    return {"fournisseurs": f, "demo": f == ["demo"], "modeles": {"gemini": config.GEMINI_MODEL, "groq": config.GROQ_MODEL},
            "embeddings": embeddings.available()}


@app.get("/api/exemples")
def exemples():
    d = json.loads((config.DATA / "scenarios.json").read_text("utf-8"))
    return [{"titre": x["titre"], "email": x["email"]} for x in d[:8]]


@app.post("/api/extraire")
def extraire(fichier: UploadFile):
    b = fichier.file.read(MAX_UPLOAD + 1)
    if len(b) > MAX_UPLOAD:
        raise HTTPException(413, "Fichier trop volumineux (5 Mo maximum).")
    nom = (fichier.filename or "").lower()
    try:
        if nom.endswith(".pdf"):
            t = "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(b)).pages[:10])
        elif nom.endswith(".txt"):
            t = b.decode("utf-8")
        else:
            raise HTTPException(415, "Formats acceptés : PDF et TXT.")
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(422, "Fichier illisible.")
    if not t.strip():
        raise HTTPException(422, "Aucun texte trouvé (PDF scanné ?).")
    return {"texte": t.strip()[:config.MAX_EMAIL_CHARS]}


@app.post("/api/runs")
def lancer(body: Email):
    rid = store.creer_run(body.email)

    def flux():
        def sse(ev, data):
            return f"event: {ev}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"
        yield sse("run", {"run_id": rid})
        try:
            for maj in agent.graphe().stream({"run_id": rid, "email": body.email}, agent.conf(rid), stream_mode="updates"):
                for noeud, v in maj.items():
                    if noeud == "__interrupt__":
                        continue
                    if v.get("analyse"):
                        yield sse("analyse", v["analyse"])
                    for e in v.get("etapes", []):
                        yield sse("etape", e)
            yield sse("fin", sauver(rid))
        except Exception:
            log.exception("échec du traitement %s", rid)
            store.maj_run(rid, "erreur")
            yield sse("erreur", {"message": "Erreur interne pendant le traitement."})

    return StreamingResponse(flux(), media_type="text/event-stream", headers={"Cache-Control": "no-cache"})


def _run(rid):
    r = store.run(rid)
    if not r:
        raise HTTPException(404, "Traitement introuvable.")
    return r


@app.post("/api/runs/{rid}/decision")
def decider(rid: str, body: Decision):
    r = _run(rid)
    if body.decision == "approuver":  # valider avant de consommer l'interruption : l'utilisateur peut corriger
        p = r["data"].get("proposition")
        if p:
            _, err = tools.valider(p["outil"], body.args or p["args"], None)
            if err:
                raise HTTPException(422, " ".join(err))
    if not store.reclamer_run(rid):
        raise HTTPException(409, "Ce traitement n'attend pas (ou plus) de décision.")
    try:
        agent.graphe().invoke(Command(resume=body.model_dump()), agent.conf(rid))
    except Exception:
        log.exception("échec de l'exécution %s", rid)
        store.maj_run(rid, "erreur")
        raise HTTPException(500, "L'exécution a échoué.")
    return sauver(rid)


@app.get("/api/runs")
def liste():
    return store.runs()


@app.get("/api/runs/{rid}")
def detail(rid: str):
    return _run(rid)


@app.post("/api/runs/{rid}/intention")
def corriger(rid: str, body: Correction):
    _run(rid)
    store.corriger_intent(rid, body.intent)
    return {"corrections": len(store.corrections())}


@app.get("/api/tickets")
def tickets():
    return store.tickets()


@app.patch("/api/tickets/{tid}")
def maj_ticket(tid: str, body: StatutTicket):
    if not store.maj_ticket(tid, body.statut):
        raise HTTPException(404, "Ticket introuvable.")
    return {"ok": True}


@app.get("/api/attestations")
def attestations():
    return store.attestations()


@app.get("/api/etudiants")
def etudiants():
    return store.etudiants()


@app.get("/api/attestations/{aid}")
def attestation(aid: str):
    a = store.attestation(aid)
    if not a:
        raise HTTPException(404, "Attestation introuvable.")
    return FileResponse(config.STORAGE / "attestations" / a["fichier"], media_type="application/pdf",
                        filename=f"{aid}.pdf", content_disposition_type="inline")


@app.get("/api/evaluation")
def evaluation():
    f = config.STORAGE / "scenarios_resultats.json"
    return {"classification": intent.metriques(), "scenarios": json.loads(f.read_text("utf-8")) if f.exists() else {},
            "corrections_en_attente": len(store.corrections())}


@app.post("/api/reentrainer")
def reentrainer():
    return intent.entrainer(store.corrections())
