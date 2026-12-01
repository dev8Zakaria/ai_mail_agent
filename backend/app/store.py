"""Persistance SQLite : étudiants, traitements, tickets, attestations, corrections."""
import json
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime

from .config import DATA, STORAGE

DB = STORAGE / "app.db"
SCHEMA = """
CREATE TABLE IF NOT EXISTS etudiants(cne TEXT PRIMARY KEY, nom TEXT, filiere TEXT, niveau TEXT, statut TEXT, valide INTEGER);
CREATE TABLE IF NOT EXISTS runs(id TEXT PRIMARY KEY, cree TEXT, email TEXT, statut TEXT, intent TEXT, intent_corrige TEXT, data TEXT);
CREATE TABLE IF NOT EXISTS tickets(id TEXT PRIMARY KEY, run_id TEXT, cree TEXT, categorie TEXT, priorite TEXT, titre TEXT, description TEXT, statut TEXT);
CREATE TABLE IF NOT EXISTS attestations(id TEXT PRIMARY KEY, run_id TEXT, cree TEXT, cne TEXT, type TEXT, fichier TEXT);
"""


@contextmanager
def db():
    c = sqlite3.connect(DB, timeout=10)
    c.row_factory = sqlite3.Row
    try:
        with c:
            yield c
    finally:
        c.close()


def init():
    with db() as c:
        c.executescript(SCHEMA)
        for e in json.loads((DATA / "students.json").read_text("utf-8")):
            c.execute("INSERT OR IGNORE INTO etudiants VALUES(:cne,:nom,:filiere,:niveau,:statut,:valide)", e)


def _now():
    return datetime.now().isoformat(timespec="seconds")


def new_id(prefix):
    return f"{prefix}-{uuid.uuid4().hex[:8].upper()}"


def etudiant(cne):
    with db() as c:
        r = c.execute("SELECT * FROM etudiants WHERE cne=?", (cne.upper(),)).fetchone()
        return dict(r) if r else None


def creer_run(email):
    rid = new_id("RUN")
    with db() as c:
        c.execute("INSERT INTO runs VALUES(?,?,?,?,?,?,?)", (rid, _now(), email, "en_cours", None, None, "{}"))
    return rid


def maj_run(rid, statut=None, intent=None, data=None):
    with db() as c:
        if statut:
            c.execute("UPDATE runs SET statut=? WHERE id=?", (statut, rid))
        if intent:
            c.execute("UPDATE runs SET intent=? WHERE id=?", (intent, rid))
        if data is not None:
            c.execute("UPDATE runs SET data=? WHERE id=?", (json.dumps(data, ensure_ascii=False), rid))


def reclamer_run(rid):
    """Passe « attente » → « execution » de façon atomique : empêche une double approbation."""
    with db() as c:
        return c.execute("UPDATE runs SET statut='execution' WHERE id=? AND statut='attente'", (rid,)).rowcount == 1


def corriger_intent(rid, intent):
    with db() as c:
        return c.execute("UPDATE runs SET intent_corrige=? WHERE id=?", (intent, rid)).rowcount == 1


def corrections():
    with db() as c:
        return [(r["email"], r["intent_corrige"]) for r in
                c.execute("SELECT email,intent_corrige FROM runs WHERE intent_corrige IS NOT NULL AND intent_corrige<>intent")]


def run(rid):
    with db() as c:
        r = c.execute("SELECT * FROM runs WHERE id=?", (rid,)).fetchone()
        return {**dict(r), "data": json.loads(r["data"])} if r else None


def runs():
    with db() as c:
        return [dict(r) for r in c.execute(
            "SELECT id,cree,substr(email,1,160) AS extrait,statut,intent,intent_corrige FROM runs ORDER BY cree DESC, rowid DESC LIMIT 200")]


def creer_ticket(run_id, categorie, priorite, titre, description):
    tid = new_id("TCK")
    with db() as c:
        c.execute("INSERT INTO tickets VALUES(?,?,?,?,?,?,?,?)",
                  (tid, run_id, _now(), categorie, priorite, titre, description, "ouvert"))
    return tid


def tickets():
    with db() as c:
        return [dict(r) for r in c.execute("SELECT * FROM tickets ORDER BY cree DESC, rowid DESC")]


def maj_ticket(tid, statut):
    with db() as c:
        return c.execute("UPDATE tickets SET statut=? WHERE id=?", (statut, tid)).rowcount == 1


def creer_attestation(aid, run_id, cne, type_, fichier):
    with db() as c:
        c.execute("INSERT INTO attestations VALUES(?,?,?,?,?,?)", (aid, run_id, _now(), cne, type_, fichier))


def attestations():
    with db() as c:
        return [dict(r) for r in c.execute(
            "SELECT a.id,a.run_id,a.cree,a.cne,a.type,e.nom,e.filiere,e.niveau FROM attestations a "
            "LEFT JOIN etudiants e ON e.cne=a.cne ORDER BY a.cree DESC, a.rowid DESC")]


def etudiants():
    with db() as c:
        return [dict(r) for r in c.execute("SELECT * FROM etudiants ORDER BY cne")]


def attestation(aid):
    with db() as c:
        r = c.execute("SELECT * FROM attestations WHERE id=?", (aid,)).fetchone()
        return dict(r) if r else None
