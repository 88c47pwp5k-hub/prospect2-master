# -*- coding: utf-8 -*-
"""Onglet « Factures » du dashboard de Prospect 2.0 — la liste des factures ÉMISES
par Prospect 2.0 (9477-9782 Québec inc.), une ligne par facture, avec son PDF.

Demande de Benoit du 20 déc. 2026 (registre demande-onglet-factures-p2-20261220) :
« Je ne trouve pas mes factures Prospect 2.0 dans le dashboard (ni dans Revenus, ni
dans Comptabilité) […] Corrige l'affichage pour que je les trouve dans un onglet
« Factures » clair, avec le PDF de chacune. »

LECTURE SEULE. Une seule source : le registre unique des factures,
~/Library/SolariumRapports/factures_decopatio_source/factures.json (le même que lit
revenus.py), et les PDF rangés à côté sous « Facture <numéro>.pdf ». Rien n'est
recopié ni recalculé : les montants sont ceux du registre.
"""
import json
import os
import re

_SOURCE = os.path.expanduser("~/Library/SolariumRapports/factures_decopatio_source")
FACTURES = os.environ.get("FACTURES_P2_REGISTRE") or os.path.join(_SOURCE, "factures.json")
PDF_DIR = os.environ.get("FACTURES_P2_PDF_DIR") or os.path.dirname(FACTURES)

# Un numéro de facture de Prospect 2.0 : DP-AAAA-NNNN (avant le 11 déc. 2026) ou
# FAC-AAAA-NNNN (suite unique depuis). Rien d'autre ne sert jamais de nom de fichier.
NUMERO = re.compile(r"^(DP|FAC)-\d{4}-\d{4}$")

ACTIVITES = {"decopatio": "DécoPatio", "nano": "Nano Protection",
             "accompagnement": "Accompagnement", "mise_en_place": "Accompagnement",
             "configurateur": "Accompagnement", "general": "Général"}


def _activite(cle, f):
    if f.get("activite"):
        return f["activite"]
    c = str(cle).upper()
    if c.isdigit():
        return "decopatio"
    if c.startswith("SM-") or "NANO" in c:
        return "nano"
    if "CFG" in c or "CONFIG" in c or "MODULE" in c:
        return "configurateur"
    return "general"


def _client(c):
    if isinstance(c, dict):
        return c.get("nom") or ""
    return str(c or "")


def chemin_pdf(numero):
    """Chemin du PDF d'une facture, ou None. Refuse tout ce qui n'est pas un numéro."""
    if not isinstance(numero, str) or not NUMERO.match(numero):
        return None
    p = os.path.join(PDF_DIR, "Facture %s.pdf" % numero)
    return p if os.path.isfile(p) else None


def lister():
    with open(FACTURES, encoding="utf-8") as fh:
        reg = json.load(fh)
    lignes = []
    for cle, f in (reg.get("factures") or {}).items():
        numero = f.get("numero") or ""
        act = _activite(cle, f)
        paiement = f.get("paiement") or {}
        etat = f.get("etat") or ""
        lignes.append({
            "numero": numero,
            "date": f.get("date") or "",
            "client": _client(f.get("client")),
            "description": f.get("ligne") or f.get("description") or "",
            "activite": act,
            "activite_libelle": ACTIVITES.get(act, act),
            "avant_taxes": f.get("montant_ht"),
            "tps": f.get("tps"),
            "tvq": f.get("tvq"),
            "total": f.get("total"),
            "etat": etat,
            "annulee": etat.startswith("annul"),
            "paye_le": paiement.get("date") if isinstance(paiement, dict) else None,
            "mode_paiement": paiement.get("mode") if isinstance(paiement, dict) else None,
            "reference_paiement": paiement.get("reference") if isinstance(paiement, dict) else None,
            "periode_debut": f.get("periode_debut"),
            "periode_fin": f.get("periode_fin"),
            "pdf": bool(chemin_pdf(numero)),
        })

    def ordre(l):
        m = re.search(r"(\d{4})-(\d{4})$", l["numero"])
        return (m.group(1), m.group(2)) if m else ("9999", l["numero"])
    lignes.sort(key=ordre, reverse=True)

    valides = [l for l in lignes if not l["annulee"]]
    somme = lambda ls, k: round(sum(float(l[k] or 0) for l in ls), 2)  # noqa: E731
    payees = [l for l in valides if l["etat"].startswith("pay")]
    a_payer = [l for l in valides if not l["etat"].startswith("pay")]
    return {
        "factures": lignes,
        "totaux": {
            "emises": len(valides), "annulees": len(lignes) - len(valides),
            "facture_ttc": somme(valides, "total"), "facture_ht": somme(valides, "avant_taxes"),
            "paye_ttc": somme(payees, "total"), "nb_payees": len(payees),
            "a_payer_ttc": somme(a_payer, "total"), "nb_a_payer": len(a_payer),
            "sans_pdf": [l["numero"] for l in lignes if not l["pdf"]],
        },
        "source": FACTURES,
    }
