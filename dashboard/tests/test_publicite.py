# -*- coding: utf-8 -*-
"""Section « Publicité DécoPatio » (demande de Benoit du 20 déc. 2026).
Fichiers d'essai dans un dossier temporaire ; aucun vrai fichier lu ni écrit.
    /usr/bin/python3 -B tests/test_publicite.py
"""
import json
import os
import sys
import tempfile
from datetime import date

T = tempfile.mkdtemp(prefix="essai-pub-")
ICI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ["PROSPECT2_PUBLICITE"] = os.path.join(T, "publicite.json")
os.environ["PROSPECT2_COMPTA"] = os.path.join(T, "compta.json")
VRAI = os.path.join(os.path.dirname(ICI), "data", "comptabilite.json")
avant = os.stat(VRAI).st_mtime_ns
sys.path.insert(0, ICI)
import publicite as P  # noqa: E402
import comptabilite as C  # noqa: E402
import prospect2_server as S  # noqa: E402

ok = ko = 0


def verifier(desc, cond, detail=""):
    global ok, ko
    if cond:
        ok += 1
        print("  OK  ", desc)
    else:
        ko += 1
        print("  ÉCHEC", desc, detail)


d = P.resume(today=date(2026, 12, 21))
b = d["boosts"][0]
verifier("premier boost semé tel que dicté", len(d["boosts"]) == 1 and b["id"] == "BOOST-0001"
         and b["publication"] == "Une cour, ça peut servir plus que quatre mois par année"
         and (b["debut"], b["fin"], b["budget_jour"], b["budget_total"]) == ("2026-12-20", "2026-12-27", 4.0, 28.0)
         and b["objectif"] == "Interactions" and b["ciblage"] == "Québec, 30-65+", b)
verifier("compte et portefeuille", d["compte"]["id"] == "1480624820946200" and d["compte"]["portefeuille"] == "2294836191296996")
verifier("chiffres jamais saisis = None, pas 0", all(b[c] is None for c in P.CHIFFRES) and d["totaux"]["depense"] is None)
verifier("état « en cours » le 21 déc.", b["etat"] == "en cours")
verifier("état « terminé » le 28 déc.", P.resume(today=date(2026, 12, 28))["boosts"][0]["etat"] == "terminé")

P.saisir_resultats("BOOST-0001", {"depense": "12,40", "impressions": "1 850", "interactions": "62", "abonnes": ""})
b = P.resume()["boosts"][0]
verifier("saisie : virgule et espace acceptées", b["depense"] == 12.4 and b["impressions"] == 1850 and b["interactions"] == 62, b)
verifier("champ vide ne change rien (abonnés toujours None)", b["abonnes"] is None)
verifier("coût par interaction calculé", b["cout_interaction"] == 0.2)
verifier("historique gardé", len(b["historique"]) == 1)
for mauvais, champ in (({"impressions": "12.5"}, "entier"), ({"depense": "-3"}, "négatif"), ({"interactions": "abc"}, "texte")):
    try:
        P.saisir_resultats("BOOST-0001", mauvais)
        verifier("refus : %s" % champ, False)
    except ValueError:
        verifier("refus : %s" % champ, True)
nb = P.ajouter_boost({"publication": "Deuxième", "debut": "2027-01-05", "fin": "2027-01-12", "budget_total": "35"})
verifier("ajout : BOOST-0002, chiffres vides", nb["id"] == "BOOST-0002" and nb["depense"] is None)
try:
    P.ajouter_boost({"publication": "x", "debut": "2027-01-12", "fin": "2027-01-05"})
    verifier("refus : fin avant début", False)
except ValueError:
    verifier("refus : fin avant début", True)

C.sauver(json.loads(json.dumps(C.VIDE)))
C.ajouter_depense({"date": "2026-12-24", "activite": "decopatio", "avant_taxes": "28.00", "fournisseur": "Meta Platforms",
                   "description": "Publicité Meta, compte DécoPatio 1480624820946200 — x [meta:R1]"})
C.ajouter_depense({"date": "2026-12-24", "activite": "decopatio", "avant_taxes": "10.00", "fournisseur": "Autre",
                   "description": "sans rapport"})
fm = P.resume()["factures_meta"]
verifier("facturé par Meta : seuls les reçus du compte DécoPatio", fm["nb"] == 1 and fm["total"] == 32.19, fm)

c = S.app.test_client()
r = c.get("/api/publicite")
verifier("GET /api/publicite 200", r.status_code == 200 and r.get_json()["ok"] and len(r.get_json()["data"]["boosts"]) == 2)
r = c.post("/api/publicite/boost/BOOST-0001", json={"abonnes": "7"})
verifier("POST saisie 200", r.status_code == 200 and r.get_json()["data"]["abonnes"] == 7)
r = c.post("/api/publicite/boost/BOOST-9999", json={"abonnes": "7"})
verifier("POST boost inconnu 404", r.status_code == 404)
r = c.post("/api/publicite/boost", json={"publication": "", "debut": "2027-01-01", "fin": "2027-01-02"})
verifier("POST ajout invalide 400", r.status_code == 400)

html = open(os.path.join(ICI, "dashboard_prospect2.html"), encoding="utf-8").read()
verifier("onglet et panneau présents, branchés", 'id="onglet-publicite"' in html and '<main id="panneau-publicite" hidden>' in html
         and 'getElementById("panneau-publicite").hidden' in html)
verifier("vrai comptabilite.json intact", os.stat(VRAI).st_mtime_ns == avant)
print("\n%d OK, %d échec(s)" % (ok, ko))
sys.exit(1 if ko else 0)
