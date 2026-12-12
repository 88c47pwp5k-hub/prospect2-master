# -*- coding: utf-8 -*-
"""Mises en vedette DUES aux clients payants de DécoPatio, et alerte de capacité.

Demande de Benoit du 5 déc. 2026 (registre : demande-valeur-vedettes-forfaits-20261205) :
« Ajoute au dashboard un compteur des mises en vedette dues par client et une alerte si
on ne peut plus tenir la garantie. »

LES CHIFFRES DE LA GARANTIE ne sont pas choisis ici : ils viennent du texte approuvé par
Benoit le 5 déc. 2026 (manuel du vendeur, source gen_manuel.py, « Vedettes garanties /
an : 4 · 2 · 1 · 0 ») — Impact Accueil 4, Section 2, Catégorie 1, Premium 0 (une fiche
Premium peut être mise en vedette, ce n'est pas garanti). Capacité : environ 75 places
en vedette par année (3 publications par semaine, la moitié en vedette).

LECTURE SEULE, trois sources du Mac, aucune n'est écrite :
  * le registre des factures DécoPatio (factures_decopatio_source/factures.json) : un
    client payant = une facture « Fiche DécoPatio — <forfait> » à l'état « payée », sans
    annulation, dont la période (un an) couvre aujourd'hui ;
  * le lot des publications (publications/lot.json + etat.json) : une vedette FAITE est
    une « Entreprise en vedette » publiée (Facebook ou Instagram) dans la période ;
  * le registre des chantiers : l'ACCORD ÉCRIT (règle de Benoit du 7 déc. 2026). Sans
    lui, la vedette est due mais BLOQUÉE — ce compteur ne programme jamais rien ;
    programmer.py refuse de toute façon une vedette sans accord. Seule Solarium Pro
    fait exception.
Un chiffre qu'on ne peut pas lire n'est pas inventé : la case dit « pas encore mesuré ».
"""
import json
import math
import os
from datetime import date, datetime
from zoneinfo import ZoneInfo

FUSEAU = ZoneInfo("America/Toronto")
CAPACITE_ANNUELLE = 75
GARANTIES = (("impact accueil", "Forfait Impact Accueil", 4),
             ("section", "Forfait de Section", 2),
             ("catégorie", "Forfait de Catégorie", 1),
             ("categorie", "Forfait de Catégorie", 1),
             ("premium", "Fiche Premium", 0))
SOURCE_GARANTIES = ("Texte approuvé par Benoit le 5 déc. 2026 (manuel du vendeur) : "
                    "Impact Accueil 4 · Section 2 · Catégorie 1 · Premium 0")

_LIB = os.path.expanduser("~/Library")
FACTURES = os.environ.get("VEDETTES_FACTURES") or os.path.join(
    _LIB, "SolariumRapports/factures_decopatio_source/factures.json")
LOT = os.environ.get("VEDETTES_LOT") or os.path.join(_LIB, "SolariumDecoPatio/publications/lot.json")
ETAT = os.environ.get("VEDETTES_ETAT") or os.path.join(_LIB, "SolariumDecoPatio/publications/etat.json")
REGISTRE = os.environ.get("VEDETTES_REGISTRE") or os.path.join(_LIB, "SolariumChantiers/chantiers.json")


def _lire(chemin):
    with open(chemin, encoding="utf-8") as f:
        return json.load(f)


def _jour(txt):
    try:
        return date.fromisoformat(str(txt)[:10])
    except ValueError:
        return None


def forfait_de(ligne):
    """« Fiche DécoPatio — forfait Impact Accueil » → (libellé, garantie) ; None si inconnu."""
    t = (ligne or "").lower()
    if "décopatio" not in t and "decopatio" not in t:
        return None
    for cle, libelle, garantie in GARANTIES:
        if cle in t:
            return libelle, garantie
    return None


def est_solarium_pro(nom):
    return "solarium pro" in (nom or "").lower()


def _nom_client(f):
    c = f.get("client")
    return (c.get("nom") if isinstance(c, dict) else c) or ""


def est_payee(f):
    """« payée » avec un paiement daté fait foi. Un champ `annulation` peut être un reste :
    DP-2026-0001 (Solarium Pro) a été « annulée puis payée » le 5 déc. 2026 (paiement
    Stripe échoué puis réussi) — son journal le dit, la comptabilité porte REV-0001.
    L'annulation ne compte que si elle est postérieure au paiement, ou sans paiement."""
    if f.get("etat") != "payée":
        return False
    ann, pay = f.get("annulation"), f.get("paiement")
    if not ann:
        return True
    if not isinstance(pay, dict) or not pay.get("date"):
        return False
    d_ann, d_pay = _jour((ann or {}).get("date") if isinstance(ann, dict) else ""), _jour(pay.get("date"))
    return bool(d_pay) and (d_ann is None or d_pay >= d_ann)


def clients_payants(factures, jour):
    """Un client par entreprise ; la facture payée la plus récente fait foi."""
    out = {}
    for f in factures:
        if not est_payee(f):
            continue
        fo = forfait_de(f.get("ligne"))
        if not fo:
            continue
        debut, fin = _jour(f.get("periode_debut")), _jour(f.get("periode_fin"))
        if not debut or not fin or not (debut <= jour <= fin):
            continue
        nom = _nom_client(f).strip()
        if not nom:
            continue
        if nom.lower() in out and out[nom.lower()]["debut"] >= debut:
            continue
        out[nom.lower()] = {"client": nom, "forfait": fo[0], "garantie": fo[1],
                            "facture": f.get("numero"), "debut": debut, "fin": fin}
    return list(out.values())


def _publiee(etat_pub):
    return bool(etat_pub.get("ig_publie_le") or etat_pub.get("fb_post"))


def vedettes_publiees(lot, etat, maintenant):
    """[(entreprise, datetime)] des « Entreprise en vedette » déjà parues."""
    out = []
    for p in lot:
        if p.get("sujet") != "Entreprise en vedette":
            continue
        try:
            quand = datetime.fromisoformat(p["quand"]).replace(tzinfo=FUSEAU)
        except (KeyError, ValueError):
            continue
        if quand > maintenant or not _publiee(etat.get(str(p.get("no")), {})):
            continue
        nom = (p.get("entreprise") or "").strip()
        if not nom and "decopatio.ca/places/solarium-pro" in (p.get("texte") or ""):
            nom = "Solarium Pro"
        out.append((nom, quand))
    return out


def accord_ecrit(fiches, nom):
    """Id de la fiche du registre qui note l'accord écrit de cette entreprise, ou None."""
    n = nom.lower()
    for c in fiches:
        if not isinstance(c, dict):
            continue
        texte = json.dumps(c, ensure_ascii=False).lower()
        if "accord écrit" in texte and n in texte and "decopatio" in texte.replace("é", "e"):
            return c.get("id")
    return None


def calculer(maintenant=None):
    maintenant = maintenant or datetime.now(FUSEAU)
    jour = maintenant.date()
    res = {"ok": True, "mesure_le": maintenant.isoformat(timespec="minutes"),
           "capacite": CAPACITE_ANNUELLE, "source_garanties": SOURCE_GARANTIES,
           "clients": [], "manques": []}
    try:
        reg = _lire(FACTURES)
        factures = list((reg.get("factures") or {}).values()) if isinstance(reg.get("factures"), dict) \
            else list(reg.get("factures") or [])
    except (OSError, ValueError, AttributeError) as e:
        res.update(ok=False, erreur="registre des factures illisible : pas encore mesuré (%s)" % e.__class__.__name__)
        return res
    try:
        lot, etat = _lire(LOT), _lire(ETAT)
        publiees = vedettes_publiees(lot, etat, maintenant)
    except (OSError, ValueError):
        publiees = None
        res["manques"].append("vedettes publiées : pas encore mesuré (lot des publications illisible)")
    try:
        r = _lire(REGISTRE)
        fiches = r if isinstance(r, list) else r.get("chantiers", r.get("fiches", []))
    except (OSError, ValueError):
        fiches = None
        res["manques"].append("accords écrits : pas encore mesuré (registre illisible)")

    engagees = 0
    for c in sorted(clients_payants(factures, jour), key=lambda x: (-x["garantie"], x["client"])):
        g = c["garantie"]
        engagees += g
        duree = max((c["fin"] - c["debut"]).days, 1)
        ecoule = min(max((jour - c["debut"]).days, 0), duree)
        attendu = math.floor(g * ecoule / duree)
        faites = None
        if publiees is not None:
            faites = sum(1 for nom, q in publiees
                         if nom.lower() == c["client"].lower() and c["debut"] <= q.date() <= c["fin"])
        if est_solarium_pro(c["client"]):
            accord = "exception (Solarium Pro, règle du 7 déc. 2026)"
        elif fiches is None:
            accord = None
        else:
            accord = accord_ecrit(fiches, c["client"])
        # Sans accord lu (absent, ou registre illisible) : bloquée, par prudence.
        bloquee = g > 0 and not accord
        restantes = None if faites is None else max(g - faites, 0)
        if g == 0:
            etat_txt = "aucune vedette garantie"
        elif faites is None:
            etat_txt = "pas encore mesuré"
        elif restantes == 0:
            etat_txt = "garantie tenue"
        elif bloquee:
            etat_txt = "bloquée : accord écrit absent du registre"
        elif faites < attendu:
            etat_txt = "en retard"
        else:
            etat_txt = "à jour"
        res["clients"].append({
            "client": c["client"], "forfait": c["forfait"], "facture": c["facture"],
            "periode": "%s au %s" % (c["debut"].isoformat(), c["fin"].isoformat()),
            "garantie": g, "faites": faites, "restantes": restantes, "attendues_a_date": attendu,
            "accord": accord, "bloquee": bool(bloquee), "etat": etat_txt})

    res["engagees"] = engagees
    res["nb_clients"] = len(res["clients"])
    res["places_restantes"] = CAPACITE_ANNUELLE - engagees
    if engagees > CAPACITE_ANNUELLE:
        res["alerte"] = ("ALERTE : %d mises en vedette garanties pour %d places par année — "
                         "on ne peut plus tenir la garantie. Ne plus vendre de forfait avec vedettes "
                         "avant d'avoir décidé." % (engagees, CAPACITE_ANNUELLE))
        res["niveau"] = "rouge"
    elif engagees >= 0.9 * CAPACITE_ANNUELLE:
        res["alerte"] = ("Attention : %d places sur %d déjà promises (90 %% ou plus)."
                         % (engagees, CAPACITE_ANNUELLE))
        res["niveau"] = "jaune"
    else:
        res["alerte"] = None
        res["niveau"] = "vert"
    return res
