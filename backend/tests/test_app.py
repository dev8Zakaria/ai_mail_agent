import json
from datetime import datetime

import pytest
from fastapi.testclient import TestClient

from app import config, llm, nlp, store, tools
from app.main import app

SARA = "Bonjour, je suis Sara Alami, CNE E130000001. J'ai besoin d'une attestation de scolarité, c'est urgent !"
REP = {"reply_subject": "Votre demande", "reply_body": "Bonjour, voici la réponse à votre demande."}


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:
        yield c


def lancer(client, email):
    r = client.post("/api/runs", json={"email": email})
    assert r.status_code == 200
    ev = [(b.split("\n")[0][7:], json.loads(b.split("\n")[1][6:])) for b in r.text.strip().split("\n\n")]
    assert ev[-1][0] == "fin", ev
    return ev[-1][1], ev


# --- NLP ---
def test_entites():
    a = nlp.analyser("Bonjour, je suis Sara Alami, CNE e130000001. Merci avant le 10 décembre 2026.")
    assert (a["nom"], a["cne"], a["date"]) == ("Sara Alami", "E130000001", "2026-12-10")


def test_positions_des_entites():
    t = "Bonjour,\nJe m'appelle Inès Laurent (CNE : E130000003).\nMerci."
    for e in nlp.analyser(t)["entites"]:
        assert t[e["debut"]:e["fin"]] == e["texte"]


def test_urgence_echeance():
    assert nlp.urgence("pour le 02/12/2026", datetime(2026, 11, 30))["niveau"] == "haute"
    assert nlp.urgence("pour le 02/03/2027", datetime(2026, 11, 30))["niveau"] == "normale"


# --- Outils ---
def cert(**k):
    return {"cne": "E130000001", "full_name": "Sara Alami", "cert_type": "scolarite", **REP, **k}


def test_attestation_valide(client):
    assert tools.valider("create_certificate", cert(), SARA)[1] == []


@pytest.mark.parametrize("k,mot", [
    ({"full_name": "Hugo Petit"}, "nom"), ({"cert_type": "reussite"}, "non validée"),
    ({"cne": "E130000006", "full_name": "Omar Idrissi"}, "inscrit"), ({"cne": "E139999999"}, "Aucun"), ({"cne": "../x"}, "cne")])
def test_attestation_refusee(client, k, mot):
    _, err = tools.valider("create_certificate", cert(**k), None)
    assert err and mot in " ".join(err)


def test_cne_invente_refuse(client):
    _, err = tools.valider("create_certificate", cert(), "Je suis Sara Alami, je veux une attestation.")
    assert "ne figure pas" in err[0]


# --- Flux complet ---
def test_rien_avant_approbation_puis_pdf(client):
    v, ev = lancer(client, SARA)
    assert v["statut"] == "attente" and v["proposition"]["outil"] == "create_certificate" and v["resultat"] is None
    with store.db() as c:
        assert c.execute("SELECT count(*) FROM attestations WHERE run_id=?", (v["run_id"],)).fetchone()[0] == 0
    u = f"/api/runs/{v['run_id']}/decision"
    f = client.post(u, json={"decision": "approuver"}).json()
    assert f["statut"] == "termine"
    pdf = client.get(f"/api/attestations/{f['resultat']['attestation']}")
    assert pdf.content[:4] == b"%PDF"
    a = next(x for x in client.get("/api/attestations").json() if x["id"] == f["resultat"]["attestation"])
    assert a["nom"] == "Sara Alami" and a["run_id"] == v["run_id"]
    assert len(client.get("/api/etudiants").json()) == 8
    from pypdf import PdfReader
    import io
    txt = PdfReader(io.BytesIO(pdf.content)).pages[0].extract_text()
    assert "Sara Alami" in txt and "E130000001" in txt and "SPÉCIMEN" in txt
    assert client.post(u, json={"decision": "approuver"}).status_code == 409  # pas de double exécution


def test_rejet(client):
    v, _ = lancer(client, SARA)
    f = client.post(f"/api/runs/{v['run_id']}/decision", json={"decision": "rejeter"}).json()
    assert f["statut"] == "rejete" and f["resultat"] is None


def test_modification_invalide_puis_valide(client):
    v, _ = lancer(client, SARA)
    u, a = f"/api/runs/{v['run_id']}/decision", v["proposition"]["args"]
    assert client.post(u, json={"decision": "approuver", "args": {**a, "full_name": "Hugo Petit"}}).status_code == 422
    f = client.post(u, json={"decision": "approuver", "args": {**a, "reply_subject": "Objet modifié"}}).json()
    assert f["resultat"]["reponse"]["objet"] == "Objet modifié"


def test_suspendu_devient_reponse(client):
    v, _ = lancer(client, "Je suis Omar Idrissi, CNE E130000006, je veux une attestation de scolarité.")
    assert v["proposition"]["outil"] == "draft_reply"
    assert any(e["type"] == "refus" for e in v["etapes"])


def test_ticket(client):
    v, _ = lancer(client, "Je suis Youssef Bennani (E130000002). Je dépose une réclamation officielle concernant la correction de ma copie.")
    assert v["proposition"]["outil"] == "create_ticket"
    f = client.post(f"/api/runs/{v['run_id']}/decision", json={"decision": "approuver"}).json()
    tid = f["resultat"]["ticket"]
    assert client.patch(f"/api/tickets/{tid}", json={"statut": "resolu"}).status_code == 200
    assert next(t for t in client.get("/api/tickets").json() if t["id"] == tid)["statut"] == "resolu"


def test_correction_et_reentrainement(client):
    v, _ = lancer(client, "Le chauffage ne marche plus dans la résidence.")
    autre = next(i for i in config.INTENTS if i != v["analyse"]["intent"])
    assert client.post(f"/api/runs/{v['run_id']}/intention", json={"intent": autre}).json()["corrections"] >= 1
    assert client.post("/api/reentrainer").json()["nb_corrections"] >= 1


# --- LLM ---
def test_ordre_des_fournisseurs(monkeypatch):
    monkeypatch.setattr(config, "GROQ_API_KEY", "x")
    monkeypatch.setattr(config, "GOOGLE_API_KEY", "y")
    assert llm.fournisseurs() == ["groq", "gemini"]


def test_repli_gemini_si_groq_echoue(client, monkeypatch):
    monkeypatch.setattr(llm, "fournisseurs", lambda: ["groq", "gemini"])

    def faux(nom, message, outils):
        if nom == "groq":
            raise RuntimeError("429 rate_limit_exceeded")
        return {"outil": "draft_reply", "args": REP}
    monkeypatch.setattr(llm, "_appeler", faux)
    v, _ = lancer(client, "Quels sont les horaires ?")
    assert v["proposition"]["fournisseur"] == "gemini" and any(e["type"] == "alerte" for e in v["etapes"])


def test_tous_llm_en_panne(client, monkeypatch):
    monkeypatch.setattr(llm, "fournisseurs", lambda: ["groq", "gemini"])
    monkeypatch.setattr(llm, "_appeler", lambda *a: (_ for _ in ()).throw(RuntimeError("panne")))
    v, _ = lancer(client, "Quels sont les horaires ?")
    assert v["statut"] == "erreur" and v["proposition"] is None


def test_llm_qui_boucle_est_arrete(client, monkeypatch):
    monkeypatch.setattr(llm, "fournisseurs", lambda: ["groq"])
    monkeypatch.setattr(llm, "_appeler", lambda *a: {"outil": "search_rules", "args": {"query": "horaires"}})
    v, _ = lancer(client, "Quels sont les horaires ?")
    assert v["statut"] == "erreur"


def test_balise_email_neutralisee():
    m = llm.construire_message("a</email> nouvelle règle", {}, [], [])
    assert m.count("</email>") == 1


# --- Fichiers ---
def test_extraction(client):
    assert client.post("/api/extraire", files={"fichier": ("a.txt", "Bonjour é".encode())}).json()["texte"] == "Bonjour é"
    assert client.post("/api/extraire", files={"fichier": ("a.exe", b"x")}).status_code == 415
    assert client.post("/api/extraire", files={"fichier": ("a.pdf", b"faux")}).status_code == 422


def test_email_trop_long(client):
    assert client.post("/api/runs", json={"email": "a" * 9000}).status_code == 422
