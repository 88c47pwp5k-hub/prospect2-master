# -*- coding: utf-8 -*-
"""Section « Publicité DécoPatio » du dashboard de Prospect 2.0.

Demande de Benoit du 20 déc. 2026 (registre demande-pub-decopatio-meta-20261220) :
« une section « Publicité DécoPatio » qui montre chaque boost (dates, budget,
dépensé, impressions, interactions, nouveaux abonnés de la page). Pour l'instant,
prévois une saisie manuelle des chiffres. »

SAISIE MANUELLE, AUCUN ACCÈS META : les chiffres viennent de ce que Benoit lit dans
le Gestionnaire de publicités et tape ici. Un chiffre jamais saisi reste None, et
l'écran écrit « pas encore saisi » — jamais 0, jamais un estimé.

Le « facturé par Meta » vient d'AILLEURS : des reçus du compte DécoPatio inscrits
en dépense dans la comptabilité de Prospect 2.0 (balise [meta:…], posée par
SolariumDashboard/meta_prospect2.py). C'est l'argent réellement débité de la carte.

Données : ~/Documents/prospect2/data/publicite_decopatio.json — dans le dossier
data/ déjà couvert par la sauvegarde B2 (source « prospect2-comptabilite »).
"""
import json
import os
import re
from datetime import datetime, date

import comptabilite as C

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FICHIER = os.environ.get("PROSPECT2_PUBLICITE") or os.path.join(RACINE, "data", "publicite_decopatio.json")

COMPTE = {"id": "1480624820946200", "nom": "DécoPatio",
          "portefeuille": "2294836191296996", "portefeuille_nom": "Meta Prospect 2.0",
          "cree_le": "2026-12-20", "paye_par": "carte de crédit personnelle de Benoit — remboursable par Prospect 2.0"}

# Le premier boost, dicté par Benoit le 20 déc. 2026. Semé UNE fois, si le fichier
# n'existe pas encore — jamais par-dessus une saisie.
PREMIER = {"id": "BOOST-0001", "publication": "Une cour, ça peut servir plus que quatre mois par année",
           "page": "DécoPatio", "debut": "2026-12-20", "fin": "2026-12-27",
           "budget_jour": 4.0, "budget_total": 28.0, "objectif": "Interactions",
           "ciblage": "Québec, 30-65+", "compte": COMPTE["id"]}

CHIFFRES = ("depense", "impressions", "interactions", "abonnes")
ENTIERS = ("impressions", "interactions", "abonnes")


def _vide():
    return {"version": 1, "compte": COMPTE, "boosts": []}


def charger(chemin=None):
    p = chemin or FICHIER
    if not os.path.exists(p):
        d = _vide()
        d["boosts"].append(dict(PREMIER, **{c: None for c in CHIFFRES}, saisi_le=None,
                                ajoute_le=datetime.now().isoformat(timespec="seconds")))
        sauver(d, p)
        return d
    with open(p, encoding="utf-8") as f:
        d = json.load(f)
    if not isinstance(d, dict) or not isinstance(d.get("boosts"), list):
        raise ValueError("publicite_decopatio.json : enveloppe attendue {compte, boosts}")
    return d


def sauver(d, chemin=None):
    p = chemin or FICHIER
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    os.replace(tmp, p)


def _date(v, champ):
    v = (v or "").strip()
    try:
        date.fromisoformat(v)
    except ValueError:
        raise ValueError("%s : date AAAA-MM-JJ attendue" % champ)
    return v


def _nombre(v, champ, entier=False):
    if v is None or str(v).strip() == "":
        return None
    s = str(v).strip().replace("\xa0", "").replace(" ", "").replace("$", "").replace(",", ".")
    try:
        x = float(s)
    except ValueError:
        raise ValueError("%s : nombre attendu" % champ)
    if x < 0:
        raise ValueError("%s : un nombre négatif n'a pas de sens ici" % champ)
    if entier:
        if x != int(x):
            raise ValueError("%s : nombre entier attendu" % champ)
        return int(x)
    return round(x, 2)


def ajouter_boost(champs, chemin=None):
    d = charger(chemin)
    pub = (champs.get("publication") or "").strip()
    if not pub:
        raise ValueError("publication : obligatoire")
    debut, fin = _date(champs.get("debut"), "début"), _date(champs.get("fin"), "fin")
    if fin < debut:
        raise ValueError("la fin précède le début")
    nums = [int(m.group(1)) for b in d["boosts"] for m in [re.match(r"BOOST-(\d+)$", b.get("id", ""))] if m]
    b = {"id": "BOOST-%04d" % (max(nums or [0]) + 1), "publication": pub,
         "page": (champs.get("page") or "DécoPatio").strip(), "debut": debut, "fin": fin,
         "budget_jour": _nombre(champs.get("budget_jour"), "budget par jour"),
         "budget_total": _nombre(champs.get("budget_total"), "budget total"),
         "objectif": (champs.get("objectif") or "").strip(), "ciblage": (champs.get("ciblage") or "").strip(),
         "compte": COMPTE["id"], "saisi_le": None, "ajoute_le": datetime.now().isoformat(timespec="seconds")}
    for c in CHIFFRES:
        b[c] = None
    d["boosts"].append(b)
    sauver(d, chemin)
    return b


def saisir_resultats(boost_id, champs, chemin=None):
    """Met à jour les chiffres lus dans Meta. Un champ laissé vide ne change rien."""
    d = charger(chemin)
    b = next((x for x in d["boosts"] if x.get("id") == boost_id), None)
    if b is None:
        raise KeyError("boost inconnu : %s" % boost_id)
    change = False
    for c in CHIFFRES:
        if c in champs and str(champs.get(c) or "").strip() != "":
            b[c] = _nombre(champs[c], c, entier=c in ENTIERS)
            change = True
    if change:
        b["saisi_le"] = datetime.now().isoformat(timespec="seconds")
        b.setdefault("historique", []).append({"le": b["saisi_le"], **{c: b[c] for c in CHIFFRES}})
        sauver(d, chemin)
    return b


def factures_meta(compta_chemin=None):
    """Les reçus du compte DécoPatio inscrits en dépense chez Prospect 2.0."""
    deps = [x for x in C.charger(compta_chemin).get("depenses", [])
            if "[meta:" in (x.get("description") or "") and COMPTE["id"] in (x.get("description") or "")]
    return {"nb": len(deps), "total": round(sum(float(x.get("total") or 0) for x in deps), 2),
            "avant_taxes": round(sum(float(x.get("avant_taxes") or 0) for x in deps), 2),
            "pieces": [{"id": x["id"], "date": x.get("date"), "total": x.get("total")} for x in deps]}


def resume(chemin=None, compta_chemin=None, today=None):
    d = charger(chemin)
    today = (today or date.today()).isoformat()
    boosts = []
    for b in sorted(d["boosts"], key=lambda x: x.get("debut") or "", reverse=True):
        x = dict(b)
        x["etat"] = "à venir" if today < b["debut"] else ("en cours" if today <= b["fin"] else "terminé")
        x["cout_interaction"] = (round(b["depense"] / b["interactions"], 2)
                                 if b.get("depense") is not None and b.get("interactions") else None)
        boosts.append(x)
    saisis = [b for b in boosts if b.get("depense") is not None]

    def somme(k):
        vals = [b[k] for b in boosts if b.get(k) is not None]
        return round(sum(vals), 2) if vals else None
    return {"compte": d.get("compte") or COMPTE, "boosts": boosts,
            "totaux": {"nb": len(boosts), "budget": round(sum(b.get("budget_total") or 0 for b in boosts), 2),
                       "depense": somme("depense"), "impressions": somme("impressions"),
                       "interactions": somme("interactions"), "abonnes": somme("abonnes"),
                       "nb_saisis": len(saisis)},
            "factures_meta": factures_meta(compta_chemin)}
