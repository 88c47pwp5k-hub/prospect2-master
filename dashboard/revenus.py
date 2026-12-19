# -*- coding: utf-8 -*-
"""Onglet « Revenus » du dashboard de Prospect 2.0 — Revenus de Prospect 2.0, puis
DécoPatio 2027, Accompagnement et Nano Protection.

Maquette du 11 déc. 2026 (« Prospect 2.0 — tableau de bord Revenus et DécoPatio
2027, maquette (11 déc.).pdf ») APPROUVÉE par Benoit le 13 déc. 2026, décision 14 :
« Tableau de bord « Revenus de Prospect 2.0 et DécoPatio 2027 » : approuvé. »
Registre : demande-tableau-bord-decopatio-2027.

LA RÈGLE D'AFFICHAGE, et elle n'a pas d'exception : un chiffre RÉEL, lu dans une
source, ou None — que l'écran écrit « pas encore mesuré ». Jamais d'estimé.

LECTURE SEULE. Les sources, toutes sur le Mac :
  * le registre unique des factures (factures_decopatio_source/factures.json) ;
  * la comptabilité de Prospect 2.0 (data/comptabilite.json, via comptabilite.py) ;
  * les échéances DécoPatio 2027 (SolariumDecoPatio/echeances/fiches_echeance_2027.json) ;
  * le lot des publications et son état (SolariumDecoPatio/publications) ;
  * les registres d'envois des invitations (envoi_fiches_source/envois*.json).
Aucun chiffre de Solarium Pro n'entre ici, sauf les factures que Prospect 2.0 lui
adresse (elles sont dans le registre des factures, comme toutes les autres).
"""
import json
import os
from datetime import date, datetime
from zoneinfo import ZoneInfo

import comptabilite as C

FUSEAU = ZoneInfo("America/Toronto")
_LIB = os.path.expanduser("~/Library")
FACTURES = os.environ.get("REVENUS_FACTURES") or os.path.join(
    _LIB, "SolariumRapports/factures_decopatio_source/factures.json")
ECHEANCES = os.environ.get("REVENUS_ECHEANCES") or os.path.join(
    _LIB, "SolariumDecoPatio/echeances/fiches_echeance_2027.json")
LOT = os.environ.get("REVENUS_LOT") or os.path.join(_LIB, "SolariumDecoPatio/publications/lot.json")
ETAT_PUB = os.environ.get("REVENUS_ETAT_PUB") or os.path.join(_LIB, "SolariumDecoPatio/publications/etat.json")
ENVOIS_DIR = os.environ.get("REVENUS_ENVOIS") or os.path.join(_LIB, "SolariumRapports/envoi_fiches_source")

# Objectifs fixés par Benoit le 5 déc. 2026 (registre demande-tableau-bord-decopatio-2027).
OBJECTIF_REVENUS_2027 = 100000
ETAPES = [("2027-03-31", 25), ("2027-06-30", 80), ("2027-09-30", 115), ("2027-12-31", 135)]
# Janvier et février : simple répartition égale vers les 25 de mars (maquette, p. 2).
CIBLES_MENSUELLES = {"2027-01": 8, "2027-02": 17, "2027-03": 25}

# La grille EN VIGUEUR (guide du vendeur et site), dans l'ordre de la maquette.
FORFAITS = [("impact accueil", "Impact Accueil", 1000), ("section", "Section", 750),
            ("catégorie", "Catégorie", 600), ("premium", "Fiche Premium", 150)]

SOURCES = [("decopatio", "DécoPatio — abonnements"),
           ("accompagnement", "Service d'accompagnement Prospect 2.0"),
           ("nano", "Nano Protection")]
# Activité du registre des factures → source de revenus de l'onglet.
ACT_SOURCE = {"decopatio": "decopatio", "nano": "nano", "accompagnement": "accompagnement",
              "mise_en_place": "accompagnement", "configurateur": "accompagnement",
              "general": "accompagnement"}
# Activité de la comptabilité → source (la comptabilité range l'accompagnement en « général »).
COMPTA_SOURCE = {"decopatio": "decopatio", "nano": "nano", "general": "accompagnement"}

MOIS = ["", "janv.", "févr.", "mars", "avr.", "mai", "juin", "juill.", "août", "sept.",
        "oct.", "nov.", "déc."]


def aujourdhui():
    return datetime.now(FUSEAU).date()


def _lire(chemin, defaut=None):
    try:
        with open(chemin, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return defaut


def _jour(txt):
    try:
        return date.fromisoformat(str(txt)[:10])
    except (TypeError, ValueError):
        return None


def _mois(d):
    return "%04d-%02d" % (d.year, d.month)


def libelle_mois(cle):
    a, m = cle.split("-")
    return "%s %s" % (MOIS[int(m)].capitalize(), a)


def activite_facture(cle, f):
    """Même règle que synchro_factures_p2.activite_de, sans l'importer (lecture seule)."""
    if f.get("activite"):
        return f["activite"]
    c = str(cle)
    if c.isdigit():
        return "decopatio"
    if c.upper().startswith("SM-") or "NANO" in c.upper():
        return "nano"
    if "CFG" in c.upper() or "CONFIG" in c.upper() or "MODULE" in c.upper():
        return "configurateur"
    return "general"


def forfait_de(ligne):
    l = (ligne or "").lower()
    for cle, nom, prix in FORFAITS:
        if cle in l or (cle == "catégorie" and "categorie" in l):
            return nom
    return None


def _factures():
    r = _lire(FACTURES, {}) or {}
    out = []
    for cle, f in (r.get("factures") or {}).items():
        x = dict(f)
        x["_cle"] = cle
        x["_activite"] = activite_facture(cle, f)
        x["_source"] = ACT_SOURCE.get(x["_activite"], "accompagnement")
        x["_date"] = _jour(f.get("date"))
        x["_paye_le"] = _jour((f.get("paiement") or {}).get("date"))
        out.append(x)
    return out


def _mois_exercice(debut, today):
    cles, a, m = [], debut.year, debut.month
    while (a, m) <= (today.year, today.month):
        cles.append("%04d-%02d" % (a, m))
        a, m = (a + 1, 1) if m == 12 else (a, m + 1)
    return cles


def _part(x, total):
    return round(100 * x / total) if total else None


# ── Les publications ────────────────────────────────────────────────────────
def reseaux(maintenant, lot=None, etat=None):
    """Parues et à venir, par réseau, pour le mois de `maintenant`. None si illisible."""
    lot = _lire(LOT) if lot is None else lot
    etat = _lire(ETAT_PUB) if etat is None else etat
    if not isinstance(lot, list) or not isinstance(etat, dict):
        return None
    mois = _mois(maintenant.date())
    fb_p = fb_a = ig_p = ig_a = 0
    for p in lot:
        e = etat.get(str(p.get("no"))) or {}
        plats = p.get("plateformes") or []
        # Facebook : la publication programmée chez Facebook (fb_post) paraît à son heure.
        # Un « fb_annule » vise une ANCIENNE publication remplacée : seul fb_post compte.
        if "facebook" in plats and e.get("fb_post") and e.get("fb_programme_pour"):
            q = datetime.fromisoformat(e["fb_programme_pour"])
            if q <= maintenant:
                fb_p += _mois(q.date()) == mois
            else:
                fb_a += 1
        # Instagram : publié par le programmateur du Mac à l'heure prévue (ig_publie_le).
        if "instagram" in plats:
            if e.get("ig_publie_le"):
                fb_q = datetime.fromisoformat(e["ig_publie_le"])
                ig_p += _mois(fb_q.date()) == mois
            elif p.get("approuve"):
                try:
                    q = datetime.fromisoformat(p["quand"]).replace(tzinfo=FUSEAU)
                except (KeyError, ValueError):
                    continue
                if q > maintenant:
                    ig_a += 1
    return {"mois": libelle_mois(mois),
            "facebook": {"parues": fb_p, "a_venir": fb_a, "reactions": None},
            "instagram": {"parues": ig_p, "a_venir": ig_a, "reactions": None}}


# ── La sollicitation ────────────────────────────────────────────────────────
def sollicitation():
    """Envois RÉELS des invitations (les essais à l'adresse de Benoit ne comptent pas)."""
    envoyes = 0
    for nom in ("envois.json", "envois_neuves.json"):
        d = _lire(os.path.join(ENVOIS_DIR, nom))
        if isinstance(d, (dict, list)):
            envoyes += len(d)
    essais = 0
    try:
        with open(os.path.join(ENVOIS_DIR, "essais", "essais_benoit.log"), encoding="utf-8") as f:
            essais = sum(1 for l in f if l.strip())
    except OSError:
        pass
    # Rien d'envoyé : les zéros sont des faits. Dès qu'un envoi existe, les ouvertures,
    # réponses et « oui » restent « pas encore mesuré » tant que Resend n'est pas relu.
    zero_ou_rien = 0 if envoyes == 0 else None
    return {"listes": "Listes 1 à 6 (préparées le 5 déc.)", "envoyes": envoyes,
            "ouverts": zero_ou_rien, "reponses": zero_ou_rien, "oui": zero_ou_rien,
            "desabonnes": zero_ou_rien, "abonnes_obtenus": zero_ou_rien,
            "conversion": None, "essais_benoit": essais}


# ── Le calcul complet ───────────────────────────────────────────────────────
def calculer(today=None, maintenant=None, chemin_compta=None):
    maintenant = maintenant or datetime.now(FUSEAU)
    today = today or maintenant.date()
    exercice = C.exercice_de(today)
    debut, fin = C.bornes_exercice(exercice)
    debut = max(debut, C.DEBUT_COMPTABILITE)
    mois_ex = _mois_exercice(debut, today)
    mois_courant = _mois(today)

    factures = _factures()
    vivantes = [f for f in factures if f.get("etat") != "annulée" and f["_date"] and debut <= f["_date"] <= fin]
    annulees = [f for f in factures if f.get("etat") == "annulée" and f["_date"] and debut <= f["_date"] <= fin]
    a_payer = [f for f in vivantes if f.get("etat") == "à payer"]

    compta = C.charger(chemin_compta)
    revenus = [l for l in compta["revenus"] if debut <= date.fromisoformat(l["date"]) <= fin]
    depenses = [l for l in compta["depenses"] if debut <= date.fromisoformat(l["date"]) <= fin]

    tot_enc = round(sum(l["avant_taxes"] for l in revenus), 2)
    tot_fac = round(sum(f.get("montant_ht") or 0 for f in vivantes), 2)
    tot_dep = round(sum(l["avant_taxes"] for l in depenses), 2)
    act_dep = sorted({l.get("activite") for l in depenses})

    # Tableau des sources : facturé par mois (date de facture), cumuls, parts.
    lignes = []
    for code, nom in SOURCES:
        fs = [f for f in vivantes if f["_source"] == code]
        par_mois = {m: round(sum(f.get("montant_ht") or 0 for f in fs if _mois(f["_date"]) == m), 2) for m in mois_ex}
        enc = round(sum(l["avant_taxes"] for l in revenus if COMPTA_SOURCE.get(l.get("activite")) == code), 2)
        fac = round(sum(f.get("montant_ht") or 0 for f in fs), 2)
        lignes.append({"code": code, "nom": nom, "par_mois": par_mois, "facture": fac, "encaisse": enc})
    for l in lignes:
        l["part_facture"] = _part(l["facture"], tot_fac)
        l["part_encaisse"] = _part(l["encaisse"], tot_enc)
    total = {"code": "total", "nom": "Prospect 2.0",
             "par_mois": {m: round(sum(l["par_mois"][m] for l in lignes), 2) for m in mois_ex},
             "facture": tot_fac, "encaisse": round(sum(l["encaisse"] for l in lignes), 2),
             "part_facture": 100 if tot_fac else None, "part_encaisse": 100 if tot_enc else None}

    factures_sp = [f["numero"] for f in vivantes if "solarium pro" in ((f.get("client") or {}).get("nom", "").lower())]

    vue = {
        "aujourdhui": today.isoformat(),
        "produit_le": maintenant.strftime("%Y-%m-%d %H:%M"),
        "exercice": exercice, "debut": debut.isoformat(),
        "mois": [{"cle": m, "libelle": libelle_mois(m)} for m in mois_ex],
        "haut": {
            "encaisse": tot_enc, "nb_paiements": len(revenus),
            "a_payer": round(sum(f.get("montant_ht") or 0 for f in a_payer), 2),
            "a_payer_detail": ["%s (%s)" % (f["numero"], (f.get("client") or {}).get("nom", "")) for f in a_payer],
            "facture": tot_fac, "nb_emises": len(vivantes) + len(annulees), "nb_annulees": len(annulees),
            "depenses": tot_dep, "nb_depenses": len(depenses),
            "depenses_activites": [C.libelle_activite(a) for a in act_dep],
        },
        "sources": lignes + [total],
        "factures_solarium_pro": factures_sp,
    }
    vue["decopatio"] = _decopatio(factures, revenus, compta["revenus"], today, maintenant)
    vue["accompagnement"] = _accompagnement(vivantes, revenus, today)
    vue["nano"] = _nano(vivantes, revenus, depenses)
    return vue


def _decopatio(factures, revenus_ex, tous_revenus, today, maintenant):
    abos = [f for f in factures if f["_activite"] == "decopatio" and f.get("type") not in ("produit", "service")
            and f.get("etat") == "payée" and f["_paye_le"]]
    actifs = [f for f in abos if (_jour(f.get("periode_fin")) or today) >= today]

    # Par forfait (grille en vigueur)
    par_forfait = []
    for cle, nom, prix in FORFAITS:
        fs = [f for f in actifs if forfait_de(f.get("ligne")) == nom]
        par_forfait.append({"forfait": nom, "prix": prix, "abonnes": len(fs),
                            "revenus": round(sum(f.get("montant_ht") or 0 for f in fs), 2)})

    # Revenus 2027 (année civile) et encaissé avant 2027, lus dans la comptabilité.
    rev_dp = [l for l in tous_revenus if l.get("activite") == "decopatio"]
    rev_2027 = round(sum(l["avant_taxes"] for l in rev_dp if l["date"][:4] == "2027"), 2)
    avant_2027 = round(sum(l["avant_taxes"] for l in rev_dp if l["date"] < "2027-01-01"), 2)

    # Prochaine étape et rythme nécessaire.
    prochaine = next(((d, n) for d, n in ETAPES if date.fromisoformat(d) >= today), ETAPES[-1])
    jours = (date.fromisoformat(prochaine[0]) - today).days
    manque = max(prochaine[1] - len(actifs), 0)
    par_semaine = round(manque / (jours / 7.0), 1) if jours > 0 and manque else 0

    # Par mois, de décembre 2026 à mars 2027 : nouveaux abonnés et revenus (par date de paiement).
    par_mois = []
    cumul = 0
    for cle in ["2026-12", "2027-01", "2027-02", "2027-03"]:
        fs = [f for f in abos if _mois(f["_paye_le"]) == cle]
        cumul += len(fs)
        passe = cle <= _mois(today)
        par_mois.append({"mois": libelle_mois(cle), "nouveaux": len(fs) if passe else None,
                         "revenus": round(sum(f.get("montant_ht") or 0 for f in fs), 2) if passe else None,
                         "cumul": cumul if passe else None, "cible": CIBLES_MENSUELLES.get(cle)})

    # Courbe : réel cumulé par fin de mois écoulé, et les quatre étapes.
    reel = []
    a, m = 2026, 12
    while (a, m) <= (today.year, today.month):
        cle = "%04d-%02d" % (a, m)
        reel.append({"mois": cle, "abonnes": len([f for f in abos if _mois(f["_paye_le"]) <= cle])})
        a, m = (a + 1, 1) if m == 12 else (a, m + 1)

    # Renouvellements
    ech = _lire(ECHEANCES, {}) or {}
    fiches_31mars = len(ech.get("fiches") or []) if isinstance(ech, dict) else None
    autres = [{"client": (f.get("client") or {}).get("nom", ""), "echeance": f.get("periode_fin")}
              for f in actifs if f.get("periode_fin")]
    renouveles = len([f for f in abos if f.get("renouvellement_commande")
                      and any(str(g["_cle"]) == str(f.get("renouvellement_commande")) and g.get("etat") == "payée"
                              for g in factures)])
    perdus = len([f for f in abos if (_jour(f.get("periode_fin")) or today) < today
                  and not f.get("renouvellement_commande")])

    sol = sollicitation()
    soc = reseaux(maintenant)
    nouveaux_mois = len([f for f in abos if _mois(f["_paye_le"]) == _mois(today)])

    # Bons coups / moins bons coups : écrits à partir des SEULS chiffres ci-dessus.
    bons, moins = [], []
    if nouveaux_mois:
        bons.append("%d nouvel%s abonné%s payé%s ce mois-ci (%s)." % (
            nouveaux_mois, "s" if nouveaux_mois > 1 else "", "s" if nouveaux_mois > 1 else "",
            "s" if nouveaux_mois > 1 else "",
            ", ".join("%s, %s le %s" % ((f.get("client") or {}).get("nom", ""), forfait_de(f.get("ligne")) or "forfait",
                                         f["_paye_le"].isoformat())
                      for f in abos if _mois(f["_paye_le"]) == _mois(today))))
    else:
        moins.append("Aucun nouvel abonné ce mois-ci.")
    if soc:
        n = soc["facebook"]["parues"] + soc["instagram"]["parues"]
        if n:
            bons.append("%d parution%s ce mois-ci (Facebook %d, Instagram %d)." % (
                n, "s" if n > 1 else "", soc["facebook"]["parues"], soc["instagram"]["parues"]))
    if sol["envoyes"] == 0:
        moins.append("Aucune sollicitation n'est encore partie (aucune invitation sans le go de Benoit, règle du 6 déc.).")
    if manque:
        moins.append("Il faut %d abonné%s d'ici le %s, environ %s par semaine." % (
            manque, "s" if manque > 1 else "", _date_fr(prochaine[0]), str(par_semaine).replace(".", ",")))

    return {
        "objectif_revenus": OBJECTIF_REVENUS_2027, "etapes": [{"date": d, "abonnes": n} for d, n in ETAPES],
        "abonnes_actifs": len(actifs), "revenus_2027": rev_2027, "annee_commencee": today.year >= 2027,
        "encaisse_avant_2027": avant_2027,
        "prochaine_etape": {"date": prochaine[0], "cible": prochaine[1], "manque": manque,
                            "par_semaine": par_semaine},
        "par_forfait": par_forfait, "par_mois": par_mois, "courbe_reel": reel,
        "sollicitation": sol,
        "fiches": {"visites": None, "clics": None},
        "renouvellements": {"au_31_mars": fiches_31mars, "autres": autres,
                            "renouveles": renouveles, "perdus": perdus},
        "reseaux": soc,
        "infolettre": {"abonnes": None, "ouvertures": None},
        "bons_coups": bons, "moins_bons_coups": moins,
    }


def _date_fr(iso):
    d = date.fromisoformat(iso)
    return "%d %s %d" % (d.day, MOIS[d.month], d.year)


def _accompagnement(vivantes, revenus, today):
    fs = [f for f in vivantes if f["_source"] == "accompagnement"]
    payees = [f for f in fs if f.get("etat") == "payée"]
    clients = {(f.get("client") or {}).get("nom", "") for f in payees
               if (_jour(f.get("periode_fin")) or today) >= today}
    fac = round(sum(f.get("montant_ht") or 0 for f in fs), 2)
    enc = round(sum(l["avant_taxes"] for l in revenus if l.get("activite") == "general"), 2)
    nouveaux = {(f.get("client") or {}).get("nom", "") for f in fs if _mois(f["_date"]) == _mois(today)}
    tous_clients = {(f.get("client") or {}).get("nom", "") for f in fs}
    a_venir = [{"client": (f.get("client") or {}).get("nom", ""), "echeance": f.get("periode_fin")}
               for f in payees if f["_activite"] == "accompagnement"
               and (_jour(f.get("periode_fin")) or today) >= today]
    if fs:
        analyse = "%d facture%s d'accompagnement ou de mise en place depuis le 1er nov. 2026." % (
            len(fs), "s" if len(fs) > 1 else "")
    else:
        analyse = ("Aucune facture d'accompagnement n'a encore été émise. Les périodes du module "
                   "« configurateur » apparaîtront ici dès qu'elles seront facturées.")
    return {"clients_actifs": len(clients), "facture": fac, "encaisse": enc,
            "nouveaux_mois": len(nouveaux),
            "revenu_moyen": round(fac / len(tous_clients), 2) if tous_clients else None,
            "renouvellements": a_venir, "analyse": analyse}


def _nano(vivantes, revenus, depenses):
    fs = [f for f in vivantes if f["_source"] == "nano"]
    fac = round(sum(f.get("montant_ht") or 0 for f in fs), 2)
    enc = round(sum(l["avant_taxes"] for l in revenus if l.get("activite") == "nano"), 2)
    sp = [f for f in fs if "solarium pro" in ((f.get("client") or {}).get("nom", "").lower())]
    cout = round(sum(l["avant_taxes"] for l in depenses if l.get("activite") == "nano"), 2)
    a_payer = [f for f in fs if f.get("etat") == "à payer"]
    detail = "; ".join("%s · %s" % ((f.get("client") or {}).get("nom", ""), f.get("ligne", "")) for f in fs)
    return {"facture": fac, "detail": detail, "encaisse": enc,
            "a_payer": ["%s du %s" % (f["numero"], f.get("date")) for f in a_payer],
            "ventes_sp": round(sum(f.get("montant_ht") or 0 for f in sp), 2), "nb_ventes_sp": len(sp),
            # La marge n'existe qu'avec un VRAI coût d'achat inscrit en dépense « nano ».
            "marge": round(fac - cout, 2) if cout else None, "cout_inscrit": cout,
            "analyse": ("Première vente Nano hors Solarium Pro." if fs and not sp else "")
                       + (" La marge ne s'affichera qu'à partir d'un vrai coût d'achat inscrit en dépense "
                          "« Nano » dans la comptabilité : le tableau n'affiche pas d'estimé." if not cout else "")}
