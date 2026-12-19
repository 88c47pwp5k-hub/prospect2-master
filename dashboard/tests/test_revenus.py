# -*- coding: utf-8 -*-
"""Onglet « Revenus » (maquette du 11 déc. 2026, approuvée le 13 déc., décision 14).

Données ÉCRITES ICI dans un dossier temporaire : aucun vrai fichier n'est lu ni écrit.
    /usr/bin/python3 -B tests/test_revenus.py
"""
import json
import os
import shutil
import sys
import tempfile
from datetime import date, datetime
from zoneinfo import ZoneInfo

T = tempfile.mkdtemp(prefix="essai-revenus-")
ICI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def ecrire(nom, contenu):
    p = os.path.join(T, nom)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(contenu, f, ensure_ascii=False)
    return p


os.environ["PROSPECT2_COMPTA"] = ecrire("comptabilite.json", {"version": 1, "revenus": [
    {"id": "REV-0001", "date": "2026-12-05", "activite": "decopatio", "avant_taxes": 1000.0, "tps": 50, "tvq": 99.75,
     "total": 1149.75, "client": "Solarium Pro"}], "depenses": [
    {"id": "DEP-0001", "date": "2026-12-02", "activite": "decopatio", "avant_taxes": 75.65},
    {"id": "DEP-0002", "date": "2026-12-05", "activite": "decopatio", "avant_taxes": 33.64, "categorie": "frais bancaires"}]})
os.environ["REVENUS_FACTURES"] = ecrire("factures.json", {"factures": {
    "65709": {"numero": "DP-2026-0001", "date": "2026-12-04", "etat": "payée", "ligne": "Fiche DécoPatio — forfait Impact Accueil",
              "montant_ht": 1000.0, "paiement": {"mode": "carte", "date": "2026-12-05"}, "periode_fin": "2027-12-05",
              "client": {"nom": "Solarium Pro"}},
    "65814": {"numero": "DP-2026-0002", "date": "2026-12-05", "etat": "annulée", "ligne": "Fiche DécoPatio — Forfait Impact Accueil",
              "montant_ht": 1000.0, "client": {"nom": "ESSAI INTERNE"}},
    "NANO-X": {"numero": "DP-2026-0003", "date": "2026-12-11", "etat": "à payer", "activite": "nano", "type": "produit",
               "ligne": "Nano Protection", "montant_ht": 399.98, "client": {"nom": "Servix.ca"}}}})
os.environ["REVENUS_ECHEANCES"] = ecrire("ech.json", {"fiches": [{"id": i} for i in range(16)]})
os.environ["REVENUS_LOT"] = ecrire("lot.json", [
    {"no": 1, "quand": "2026-12-08T09:00", "plateformes": ["facebook", "instagram"], "approuve": "oui"},
    {"no": 2, "quand": "2026-12-20T09:00", "plateformes": ["facebook", "instagram"], "approuve": "oui"}])
os.environ["REVENUS_ETAT_PUB"] = ecrire("etat.json", {
    "1": {"fb_post": "x", "fb_programme_pour": "2026-12-08T09:00:00-05:00", "fb_annule": "ancienne",
          "ig_publie_le": "2026-12-08T09:03:00-05:00"},
    "2": {"fb_post": "y", "fb_programme_pour": "2026-12-20T09:00:00-05:00"}})
os.environ["REVENUS_ENVOIS"] = os.path.join(T, "envois")
os.makedirs(os.path.join(T, "envois", "essais"))
with open(os.path.join(T, "envois", "essais", "essais_benoit.log"), "w") as f:
    f.write("a\nb\nc\n")

sys.path.insert(0, ICI)
import revenus as R  # noqa: E402

ok = ko = 0


def verifier(desc, cond, detail=""):
    global ok, ko
    ok, ko = (ok + 1, ko) if cond else (ok, ko + 1)
    print("  %s %s%s" % ("✓" if cond else "✗", desc, ("   " + str(detail)) if detail else ""))


MTL = ZoneInfo("America/Toronto")
v = R.calculer(today=date(2026, 12, 13), maintenant=datetime(2026, 12, 13, 20, 30, tzinfo=MTL))
h = v["haut"]
print("1. Le haut de l'onglet")
verifier("encaissé 1 000 $, 1 paiement", h["encaisse"] == 1000 and h["nb_paiements"] == 1, h)
verifier("à payer 399,98 $ (Nano)", h["a_payer"] == 399.98)
verifier("total facturé 1 399,98 $ : la facture annulée n'entre pas", h["facture"] == 1399.98)
verifier("3 émises dont 1 annulée", h["nb_emises"] == 3 and h["nb_annulees"] == 1)
verifier("dépenses 109,29 $, frais Stripe compris", h["depenses"] == 109.29 and h["nb_depenses"] == 2)
print("2. Les sources et leurs parts")
s = {x["code"]: x for x in v["sources"]}
verifier("DécoPatio 71 % du facturé, 100 % de l'encaissé", s["decopatio"]["part_facture"] == 71 and s["decopatio"]["part_encaisse"] == 100)
verifier("Nano 29 % du facturé, 0 encaissé", s["nano"]["part_facture"] == 29 and s["nano"]["encaisse"] == 0)
verifier("total = somme des sources", s["total"]["facture"] == 1399.98 and s["total"]["par_mois"]["2026-12"] == 1399.98)
verifier("la facture adressée à Solarium Pro est nommée", v["factures_solarium_pro"] == ["DP-2026-0001"])
print("3. DécoPatio 2027")
dp = v["decopatio"]
verifier("1 abonné actif (l'essai annulé ne compte pas)", dp["abonnes_actifs"] == 1)
verifier("Impact Accueil : 1 abonné, 1 000 $", dp["par_forfait"][0] == {"forfait": "Impact Accueil", "prix": 1000, "abonnes": 1, "revenus": 1000.0})
verifier("revenus 2027 = 0, encaissé avant 2027 = 1 000 $", dp["revenus_2027"] == 0 and dp["encaisse_avant_2027"] == 1000)
verifier("il manque 24 abonnés d'ici le 31 mars", dp["prochaine_etape"]["manque"] == 24 and dp["prochaine_etape"]["date"] == "2027-03-31")
verifier("mois à venir : None, pas zéro", dp["par_mois"][1]["nouveaux"] is None and dp["par_mois"][1]["cible"] == 8)
verifier("16 fiches à échéance le 31 mars", dp["renouvellements"]["au_31_mars"] == 16)
print("4. Jamais d'estimé : ce qui ne se mesure pas rend None")
verifier("visites, clics, infolettre, réactions = None",
         dp["fiches"]["visites"] is None and dp["fiches"]["clics"] is None and dp["infolettre"]["abonnes"] is None
         and dp["reseaux"]["facebook"]["reactions"] is None)
verifier("marge Nano = None sans coût d'achat inscrit", v["nano"]["marge"] is None)
verifier("revenu moyen d'accompagnement = None sans client", v["accompagnement"]["revenu_moyen"] is None)
verifier("zéro envoi réel : les zéros sont des faits, les essais à part", dp["sollicitation"]["envoyes"] == 0
         and dp["sollicitation"]["ouverts"] == 0 and dp["sollicitation"]["essais_benoit"] == 3)
ecrire("envois/envois.json", {"a@b.ca": "2027-01-05"})
dp2 = R.calculer(today=date(2026, 12, 13))["decopatio"]
verifier("dès un envoi réel, les ouvertures deviennent « pas encore mesuré »",
         dp2["sollicitation"]["envoyes"] == 1 and dp2["sollicitation"]["ouverts"] is None)
print("5. Réseaux sociaux")
verifier("Facebook : 1 parue, 1 programmée (l'ancienne annulée ne compte pas)",
         dp["reseaux"]["facebook"]["parues"] == 1 and dp["reseaux"]["facebook"]["a_venir"] == 1)
verifier("Instagram : 1 parue, 1 à venir", dp["reseaux"]["instagram"]["parues"] == 1 and dp["reseaux"]["instagram"]["a_venir"] == 1)
print("6. Bons et moins bons coups, à partir des chiffres")
verifier("le nouvel abonné du mois est un bon coup", any("Solarium Pro" in b for b in dp["bons_coups"]), dp["bons_coups"])
verifier("aucune sollicitation partie = moins bon coup", any("sollicitation" in m for m in dp["moins_bons_coups"]))
print("7. La route et la page")
import prospect2_server as S  # noqa: E402
r = S.app.test_client().get("/api/revenus")
verifier("/api/revenus répond ok", r.status_code == 200 and r.get_json()["ok"], r.status_code)
page = open(os.path.join(ICI, "dashboard_prospect2.html"), encoding="utf-8").read()
i_rev, i_pip = page.find('data-onglet="revenus"'), page.find('data-onglet="pipeline"')
verifier("l'onglet Revenus existe et vient EN PREMIER", 0 < i_rev < i_pip)
verifier("il s'ouvre au chargement", 'ouvrirOnglet("revenus");' in page)
verifier("« pas encore mesuré » est écrit par la page", "pas encore mesuré" in page)

shutil.rmtree(T, ignore_errors=True)
print("\n%d réussi(s), %d échec(s)" % (ok, ko))
sys.exit(1 if ko else 0)
