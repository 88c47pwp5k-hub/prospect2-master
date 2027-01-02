# -*- coding: utf-8 -*-
"""Onglet « Factures » (demande de Benoit du 20 déc. 2026).

Registre et PDF ÉCRITS ICI dans un dossier temporaire ; puis une lecture SEULE du
vrai registre pour prouver que DP-2026-0001 à FAC-2026-0005 y sont, avec leur PDF.
    /usr/bin/python3 -B tests/test_factures_onglet.py
"""
import json
import os
import sys
import tempfile

T = tempfile.mkdtemp(prefix="essai-factures-")
ICI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VRAI = os.path.expanduser("~/Library/SolariumRapports/factures_decopatio_source/factures.json")

reg = {"serie": "FAC", "factures": {
    "65709": {"numero": "DP-2026-0001", "date": "2026-12-04", "etat": "payée", "ligne": "Fiche DécoPatio — Impact Accueil",
              "montant_ht": 1000.0, "tps": 50.0, "tvq": 99.75, "total": 1149.75,
              "paiement": {"mode": "carte (Stripe)", "date": "2026-12-05"}, "client": {"nom": "Solarium Pro"}},
    "65814": {"numero": "DP-2026-0002", "date": "2026-12-05", "etat": "annulée", "montant_ht": 1000.0, "tps": 50.0,
              "tvq": 99.75, "total": 1149.75, "client": {"nom": "ESSAI INTERNE"}},
    "NANO-X": {"numero": "DP-2026-0003", "date": "2026-12-11", "etat": "à payer", "activite": "nano",
               "montant_ht": 399.98, "tps": 20.0, "tvq": 39.9, "total": 459.88, "client": {"nom": "Servix.ca"}},
    "66200": {"numero": "FAC-2026-0010", "date": "2026-12-19", "etat": "à payer", "montant_ht": 150.0, "tps": 7.5,
              "tvq": 14.96, "total": 172.46, "client": {"nom": "Client sans PDF"}}}}
with open(os.path.join(T, "factures.json"), "w", encoding="utf-8") as f:
    json.dump(reg, f, ensure_ascii=False)
for n in ("DP-2026-0001", "DP-2026-0002", "DP-2026-0003"):
    with open(os.path.join(T, "Facture %s.pdf" % n), "wb") as f:
        f.write(b"%PDF-1.4 essai " + n.encode())
with open(os.path.join(os.path.dirname(T), "secret-essai.pdf"), "wb") as f:
    f.write(b"%PDF hors dossier")

os.environ["FACTURES_P2_REGISTRE"] = os.path.join(T, "factures.json")
sys.path.insert(0, ICI)
import factures_onglet as F  # noqa: E402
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


d = F.lister()
nums = [l["numero"] for l in d["factures"]]
verifier("les 4 factures sont listées, plus récente en haut", nums == ["FAC-2026-0010", "DP-2026-0003", "DP-2026-0002", "DP-2026-0001"], nums)
l1 = [l for l in d["factures"] if l["numero"] == "DP-2026-0001"][0]
verifier("DP-2026-0001 : client Solarium Pro, 1 149,75 $, payée le 2026-12-05",
         l1["client"] == "Solarium Pro" and l1["total"] == 1149.75 and l1["paye_le"] == "2026-12-05" and l1["pdf"])
verifier("activité déduite (clé numérique → DécoPatio)", l1["activite_libelle"] == "DécoPatio")
verifier("annulée marquée, hors totaux", [l["annulee"] for l in d["factures"] if l["numero"] == "DP-2026-0002"] == [True])
t = d["totaux"]
verifier("totaux : 3 émises, 1 annulée", t["emises"] == 3 and t["annulees"] == 1, t)
verifier("total facturé = 1149,75 + 459,88 + 172,46", t["facture_ttc"] == 1782.09, t["facture_ttc"])
verifier("payé = 1149,75 ; à recevoir = 632,34", t["paye_ttc"] == 1149.75 and t["a_payer_ttc"] == 632.34, t)
verifier("PDF absent signalé, pas inventé", t["sans_pdf"] == ["FAC-2026-0010"], t["sans_pdf"])

c = S.app.test_client()
r = c.get("/api/factures")
verifier("/api/factures répond 200 ok", r.status_code == 200 and r.get_json()["ok"])
r = c.get("/factures/DP-2026-0001.pdf")
verifier("PDF servi, type application/pdf, octets identiques",
         r.status_code == 200 and r.mimetype == "application/pdf" and r.data == b"%PDF-1.4 essai DP-2026-0001")
verifier("PDF servi EN LIGNE (pas en pièce jointe)", "attachment" not in r.headers.get("Content-Disposition", ""))
for mauvais in ("FAC-2026-0010", "..%2Fsecret-essai", "DP-2026-0001.pdf%00", "ETC-2026-0001", "dp-2026-0001"):
    r = c.get("/factures/%s.pdf" % mauvais)
    verifier("refusé (404/405), rien servi : %s" % mauvais, r.status_code in (404, 405) and b"hors dossier" not in r.data, r.status_code)
verifier("chemin_pdf refuse un chemin", F.chemin_pdf("../secret-essai") is None and F.chemin_pdf("/etc/passwd") is None)

html = open(os.path.join(ICI, "dashboard_prospect2.html"), encoding="utf-8").read()
verifier("bouton d'onglet « Factures » présent", 'id="onglet-factures"' in html and "> Factures\n" in html)
verifier("panneau caché par défaut et branché dans ouvrirOnglet",
         '<main id="panneau-factures" hidden>' in html and 'getElementById("panneau-factures").hidden' in html)

# Lecture SEULE du vrai registre : les factures que Benoit cherche y sont, avec leur PDF.
os.environ.pop("FACTURES_P2_REGISTRE")
F.FACTURES = VRAI
F.PDF_DIR = os.path.dirname(VRAI)
avant = os.stat(VRAI).st_mtime_ns
vrai = F.lister()
vn = {l["numero"]: l for l in vrai["factures"]}
for n in ("DP-2026-0001", "DP-2026-0002", "DP-2026-0003", "FAC-2026-0004", "FAC-2026-0005"):
    verifier("vrai registre : %s listée avec PDF" % n, n in vn and vn[n]["pdf"])
verifier("vrai registre : DP-2026-0001 adressée à Solarium Pro", vn.get("DP-2026-0001", {}).get("client") == "Solarium Pro")
verifier("vrai registre non modifié", os.stat(VRAI).st_mtime_ns == avant)

print("\n%d OK, %d échec(s)" % (ok, ko))
sys.exit(1 if ko else 0)
