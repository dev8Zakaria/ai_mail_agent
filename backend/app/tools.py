"""Outils de l'agent : schémas Pydantic, règles métier et exécution."""
import unicodedata
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

from . import certificate, rag, store
from .config import STORAGE


class _Base(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class _Action(_Base):
    reply_subject: str = Field(min_length=3, max_length=150, description="Objet de la réponse à l'étudiant, en français")
    reply_body: str = Field(min_length=20, max_length=3000, description="Réponse complète et polie à l'étudiant, en français")


class search_rules(_Base):
    """Cherche dans le règlement de la scolarité. À utiliser avant d'affirmer une règle, un délai ou un horaire."""
    query: str = Field(min_length=3, max_length=300, description="Question ou mots-clés en français")


class create_certificate(_Action):
    """Crée une attestation PDF. Exige que l'email contienne le nom complet ET le CNE."""
    cne: str = Field(pattern=r"^[A-Za-z]\d{9}$", description="CNE exact lu dans l'email")
    full_name: str = Field(min_length=3, max_length=100, description="Nom complet lu dans l'email")
    cert_type: Literal["scolarite", "reussite"] = Field(description="Type d'attestation")

    @field_validator("cne")
    @classmethod
    def _maj(cls, v):
        return v.upper()


class create_ticket(_Action):
    """Transmet au service compétent une demande nécessitant un humain : réclamation, absence, relevé, erreur de dossier."""
    category: Literal["notes", "absence", "inscription", "reclamation", "support", "autre"]
    priority: Literal["basse", "normale", "haute"]
    title: str = Field(min_length=3, max_length=120)
    description: str = Field(min_length=10, max_length=2000, description="Résumé factuel pour le service")


class draft_reply(_Action):
    """Prépare une simple réponse : information générale, ou demande des informations manquantes."""
    missing_info: list[str] = Field(default_factory=list, max_length=6, description="Informations à demander à l'étudiant")


ACTIONS = {c.__name__: c for c in (create_certificate, create_ticket, draft_reply)}
TOOLS = {"search_rules": search_rules, **ACTIONS}
LIBELLES = {"search_rules": "Recherche dans le règlement", "create_certificate": "Créer une attestation",
            "create_ticket": "Créer un ticket", "draft_reply": "Répondre à l'étudiant"}


def _norm(s):
    s = unicodedata.normalize("NFD", s.lower())
    return sorted("".join(ch for ch in s if not unicodedata.combining(ch)).replace("-", " ").split())


def valider(outil: str, args: dict, email: str | None = None) -> tuple[dict | None, list[str]]:
    """Valide le schéma puis les règles métier. `email` sert à refuser un CNE inventé par le LLM."""
    if outil not in TOOLS:
        return None, [f"Outil inconnu : {outil}"]
    try:
        a = TOOLS[outil].model_validate(args).model_dump()
    except ValidationError as e:
        return None, [f"{'.'.join(map(str, x['loc']))} : {x['msg']}" for x in e.errors()]
    err = []
    if outil == "create_certificate":
        e = store.etudiant(a["cne"])
        if email is not None and a["cne"] not in email.upper():
            err.append("Le CNE ne figure pas dans l'email : demander le CNE à l'étudiant.")
        if not e:
            err.append("Aucun étudiant avec ce CNE : demander une vérification à l'étudiant.")
        else:
            if _norm(e["nom"]) != _norm(a["full_name"]):
                err.append("Le nom ne correspond pas au CNE : demander une vérification à l'étudiant.")
            if e["statut"] != "inscrit":
                err.append("Étudiant non régulièrement inscrit : attestation impossible (article 1).")
            if a["cert_type"] == "reussite" and not e["valide"]:
                err.append("Année non validée : attestation de réussite impossible (article 2).")
    return (None, err) if err else (a, [])


def executer(outil: str, a: dict, run_id: str) -> dict:
    """Exécute une action déjà validée et approuvée. Aucun email n'est réellement envoyé."""
    res = {"outil": outil, "reponse": {"objet": a["reply_subject"], "corps": a["reply_body"]}}
    if outil == "create_certificate":
        aid = store.new_id("ATT")
        (STORAGE / "attestations").mkdir(exist_ok=True)
        path = STORAGE / "attestations" / f"{aid}.pdf"
        certificate.generer(path, aid, a["cert_type"], store.etudiant(a["cne"]))
        store.creer_attestation(aid, run_id, a["cne"], a["cert_type"], path.name)
        res["attestation"] = aid
    elif outil == "create_ticket":
        res["ticket"] = store.creer_ticket(run_id, a["category"], a["priority"], a["title"], a["description"])
    return res


def chercher(args):
    return rag.rechercher(args["query"])
