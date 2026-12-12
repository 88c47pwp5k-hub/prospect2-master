#!/usr/bin/env python3
"""Compteur des mises en vedette dues et alerte de capacité (demande du 5 déc. 2026).

Chaque test pose ses propres fichiers jetables (factures, lot, état, registre) :
rien n'est lu ni écrit dans les vrais fichiers du Mac.
"""
import json
import os
import sys
import tempfile
import unittest
from datetime import datetime

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(ICI))

import vedettes_dues as V                                       # noqa: E402

MAINTENANT = datetime(2027, 3, 1, 12, 0, tzinfo=V.FUSEAU)


def facture(num, client, forfait, etat="payée", annulation=None, debut="2026-12-15", fin="2027-12-15"):
    return {"numero": num, "client": {"nom": client}, "etat": etat, "annulation": annulation,
            "ligne": "Fiche DécoPatio — forfait %s" % forfait, "periode_debut": debut, "periode_fin": fin}


class Base(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(prefix="vedettes-essai-")
        self.fichiers = {k: os.path.join(self.d, k + ".json") for k in ("factures", "lot", "etat", "registre")}
        self.ecrire(factures=[], lot=[], etat={}, registre=[])

    def ecrire(self, factures=None, lot=None, etat=None, registre=None):
        for k, v in (("factures", factures), ("lot", lot), ("etat", etat), ("registre", registre)):
            if v is not None:
                if k == "factures":
                    v = {"factures": {str(i): f for i, f in enumerate(v)}}
                with open(self.fichiers[k], "w", encoding="utf-8") as fh:
                    json.dump(v, fh, ensure_ascii=False)
        V.FACTURES, V.LOT, V.ETAT, V.REGISTRE = (self.fichiers[k] for k in ("factures", "lot", "etat", "registre"))

    def calc(self):
        return V.calculer(MAINTENANT)


class Garanties(Base):
    def test_garanties_du_texte_approuve(self):
        self.assertEqual(V.forfait_de("Fiche DécoPatio — forfait Impact Accueil"), ("Forfait Impact Accueil", 4))
        self.assertEqual(V.forfait_de("Fiche DécoPatio — Forfait de Section"), ("Forfait de Section", 2))
        self.assertEqual(V.forfait_de("Fiche DécoPatio — Forfait de Catégorie"), ("Forfait de Catégorie", 1))
        self.assertEqual(V.forfait_de("Fiche DécoPatio — Fiche Premium"), ("Fiche Premium", 0))
        self.assertIsNone(V.forfait_de("Nano Protection — Enduit autonettoyant"))

    def test_aucun_client_payant(self):
        r = self.calc()
        self.assertTrue(r["ok"])
        self.assertEqual((r["nb_clients"], r["engagees"], r["niveau"]), (0, 0, "vert"))
        self.assertIsNone(r["alerte"])

    def test_annulee_essai_et_nano_ne_comptent_pas(self):
        self.ecrire(factures=[
            facture("DP-1", "Solarium Pro", "Impact Accueil", annulation={"raison": "commande annulée"}),
            facture("DP-2", "ESSAI", "Impact Accueil", etat="annulée"),
            facture("DP-3", "Échue", "Impact Accueil", debut="2025-01-01", fin="2026-01-01"),
            {"numero": "DP-4", "client": "Servix", "etat": "payée", "ligne": "Nano Protection — Enduit",
             "periode_debut": "2027-01-01", "periode_fin": "2027-01-01"}])
        self.assertEqual(self.calc()["nb_clients"], 0)


class AnnuleePuisPayee(Base):
    def test_dp_2026_0001_annulee_puis_payee_compte(self):
        # Cas réel du 5 déc. 2026 : paiement Stripe échoué puis réussi le même jour.
        f = facture("DP-2026-0001", "Solarium Pro", "Impact Accueil", debut="2026-12-05", fin="2027-12-05",
                    annulation={"date": "2026-12-05", "raison": "commande annulée dans la boutique"})
        f["paiement"] = {"mode": "carte (Stripe)", "date": "2026-12-05"}
        self.ecrire(factures=[f])
        r = self.calc()
        self.assertEqual(r["nb_clients"], 1)
        c = r["clients"][0]
        self.assertEqual((c["client"], c["garantie"]), ("Solarium Pro", 4))
        self.assertIn("exception", c["accord"])

    def test_annulee_apres_le_paiement_ne_compte_pas(self):
        f = facture("DP-9", "X", "Impact Accueil", annulation={"date": "2027-01-10"})
        f["paiement"] = {"date": "2026-12-20"}
        self.ecrire(factures=[f])
        self.assertEqual(self.calc()["nb_clients"], 0)


class Compteur(Base):
    def test_sans_accord_ecrit_la_vedette_est_bloquee(self):
        self.ecrire(factures=[facture("DP-1", "ARB Teak", "Impact Accueil")])
        c = self.calc()["clients"][0]
        self.assertEqual((c["garantie"], c["faites"], c["restantes"]), (4, 0, 4))
        self.assertTrue(c["bloquee"])
        self.assertEqual(c["etat"], "bloquée : accord écrit absent du registre")

    def test_accord_ecrit_au_registre_debloque(self):
        self.ecrire(factures=[facture("DP-1", "ARB Teak", "Section")],
                    registre=[{"id": "accord-arb", "chantier": "DécoPatio : accord écrit de ARB Teak (vedette et photos)"}])
        c = self.calc()["clients"][0]
        self.assertEqual(c["accord"], "accord-arb")
        self.assertFalse(c["bloquee"])
        self.assertEqual(c["etat"], "à jour")   # 2 par an, 2,5 mois écoulés : 0 attendue à date

    def test_en_retard_quand_le_rythme_nest_pas_tenu(self):
        self.ecrire(factures=[facture("DP-1", "Solarium Pro", "Impact Accueil")])
        c = V.calculer(datetime(2027, 9, 1, 12, 0, tzinfo=V.FUSEAU))["clients"][0]
        self.assertEqual((c["attendues_a_date"], c["faites"], c["etat"]), (2, 0, "en retard"))

    def test_solarium_pro_exception_et_vedette_publiee_comptee(self):
        self.ecrire(factures=[facture("DP-1", "Solarium Pro", "Impact Accueil")],
                    lot=[{"no": 4, "quand": "2027-01-10T17:00", "sujet": "Entreprise en vedette",
                          "texte": "… https://decopatio.ca/places/solarium-pro …"},
                         {"no": 5, "quand": "2027-06-10T17:00", "sujet": "Entreprise en vedette",
                          "texte": "… https://decopatio.ca/places/solarium-pro …"}],
                    etat={"4": {"fb_post": "x"}, "5": {"fb_programme_pour": "2027-06-10"}})
        c = self.calc()["clients"][0]
        self.assertIn("exception", c["accord"])
        self.assertFalse(c["bloquee"])
        self.assertEqual((c["faites"], c["restantes"]), (1, 3))   # la programmée (future) ne compte pas

    def test_vedette_non_publiee_ne_compte_pas(self):
        self.ecrire(factures=[facture("DP-1", "Solarium Pro", "Catégorie")],
                    lot=[{"no": 1, "quand": "2027-01-10T17:00", "sujet": "Entreprise en vedette",
                          "entreprise": "Solarium Pro"}], etat={"1": {}})
        self.assertEqual(self.calc()["clients"][0]["faites"], 0)


class Capacite(Base):
    def _clients(self, n, forfait="Impact Accueil"):
        return [facture("DP-%d" % i, "Client %d" % i, forfait) for i in range(n)]

    def test_alerte_rouge_au_dela_de_75(self):
        self.ecrire(factures=self._clients(19))        # 19 × 4 = 76
        r = self.calc()
        self.assertEqual((r["engagees"], r["niveau"]), (76, "rouge"))
        self.assertIn("ne peut plus tenir la garantie", r["alerte"])

    def test_exactement_75_tient_encore(self):
        self.ecrire(factures=self._clients(18) + [facture("DP-X", "Autre", "Section"),
                                                  facture("DP-Y", "Autre 2", "Catégorie")])  # 72+2+1
        r = self.calc()
        self.assertEqual((r["engagees"], r["niveau"], r["places_restantes"]), (75, "jaune", 0))

    def test_registre_factures_illisible_dit_pas_encore_mesure(self):
        os.remove(self.fichiers["factures"])
        r = self.calc()
        self.assertFalse(r["ok"])
        self.assertIn("pas encore mesuré", r["erreur"])

    def test_lot_illisible_dit_pas_encore_mesure(self):
        self.ecrire(factures=[facture("DP-1", "Solarium Pro", "Impact Accueil")])
        os.remove(self.fichiers["lot"])
        r = self.calc()
        self.assertEqual(r["clients"][0]["faites"], None)
        self.assertEqual(r["clients"][0]["etat"], "pas encore mesuré")


class Route(Base):
    def test_route_rend_le_compteur(self):
        import prospect2_server as S
        self.ecrire(factures=[facture("DP-1", "ARB Teak", "Impact Accueil", debut="2026-01-01", fin="2099-01-01")])
        j = S.app.test_client().get("/api/vedettes-dues").get_json()
        self.assertTrue(j["ok"])
        self.assertEqual(j["engagees"], 4)


if __name__ == "__main__":
    unittest.main()
