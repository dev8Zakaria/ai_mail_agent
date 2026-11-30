"""Attestation PDF à gabarit fixe. Le LLM ne contrôle ni la mise en page ni le texte."""
from datetime import date
from xml.sax.saxutils import escape

from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

MOIS = "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split()
TITRES = {"scolarite": "ATTESTATION DE SCOLARITÉ", "reussite": "ATTESTATION DE RÉUSSITE"}


def generer(path, aid: str, type_: str, e: dict, jour: date | None = None):
    jour = jour or date.today()
    debut = jour.year if jour.month >= 9 else jour.year - 1
    base = ParagraphStyle("b", fontName="Helvetica", fontSize=11.5, leading=19)
    centre = ParagraphStyle("c", parent=base, alignment=TA_CENTER)
    nom, cne, fil, niv = (escape(str(e[k])) for k in ("nom", "cne", "filiere", "niveau"))
    if type_ == "scolarite":
        corps = (f"est régulièrement inscrit(e) en <b>{niv}</b>, filière <b>{fil}</b>, "
                 f"au titre de l'année universitaire {debut}-{debut + 1}.")
    else:
        corps = f"a validé son année de <b>{niv}</b>, filière <b>{fil}</b>."
    le = f"{'1er' if jour.day == 1 else jour.day} {MOIS[jour.month - 1]} {jour.year}"
    SimpleDocTemplate(str(path), pagesize=A4, margins=2.5 * cm, title=TITRES[type_], author="Université fictive").build([
        Paragraph("<b>UNIVERSITÉ FICTIVE</b><br/>Service de la scolarité", base), Spacer(1, 2.5 * cm),
        Paragraph(f"<b>{TITRES[type_]}</b>", ParagraphStyle("t", parent=centre, fontSize=18, leading=24)), Spacer(1, 1.6 * cm),
        Paragraph(f"Le service de la scolarité atteste que <b>{nom}</b>, CNE <b>{cne}</b>, {corps}", base), Spacer(1, .8 * cm),
        Paragraph("Cette attestation est délivrée à la demande de l'intéressé(e) pour servir et valoir ce que de droit.", base),
        Spacer(1, 1.5 * cm),
        Paragraph(f"Fait le {le}<br/>Réf. {escape(aid)}", ParagraphStyle("r", parent=base, alignment=TA_RIGHT)), Spacer(1, 4 * cm),
        Paragraph("<font size=9 color='#777777'>SPÉCIMEN — document de démonstration sans valeur officielle</font>", centre),
    ])
