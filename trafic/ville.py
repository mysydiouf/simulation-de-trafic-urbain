##
# @file ville.py
# @brief Rassemble tout ce qui compose la ville et la fait avancer.
# @author Sokhna Oumou DIOUF

from trafic.bateaux import generer_bateaux, mettre_a_jour_bateaux
from trafic.constantes import DUREE_JOURNEE, HEURE_DEPART, NB_VOITURES
from trafic.feux import initialiser_feux, mettre_a_jour_feux
from trafic.geometrie import calculer_distances
from trafic.pietons import creer_trottoirs, generer_pietons, mettre_a_jour_pietons
from trafic.routes import charger_plan, creer_passages, creer_rond_point, creer_troncons, creer_virages
from trafic.voitures import generer_voitures, mettre_a_jour_voitures


##
# @brief Crée la ville avec ses rues, ses feux, ses voitures et ses piétons.
# @return Le dictionnaire de la simulation.
def creer_ville():
    """Prépare toute la simulation."""
    plan = charger_plan()
    voies = []
    troncons, branches = creer_troncons(plan, voies)
    passages = creer_passages(plan, voies, branches)
    for noeud, liste in branches.items():
        if noeud != "place":
            creer_virages(voies, liste, noeud)
    creer_rond_point(voies, branches["place"], plan["place"])

    sorties = [n for n, voie in enumerate(voies) if voie["noeud"] == "bord"]
    entrees = [autre for n in sorties for autre in troncons[voies[n]["troncon"]]["voies"] if autre != n]
    ville = {
        "plan": plan,
        "distances": [calculer_distances(rue) for rue in plan["rues"]],
        "voies": voies,
        "troncons": troncons,
        "passages": passages,
        "feux": initialiser_feux(branches),
        "arrivees": {n: [b["entree"] for b in liste] for n, liste in branches.items()},
        "entrees": entrees,
        "sorties": sorties,
        "voitures": [],
        "choisie": None,
        "occupation": {},
        "refusee": None,
        "temps_refus": 0.0,
        "heure": HEURE_DEPART
    }
    creer_trottoirs(ville)
    generer_voitures(NB_VOITURES, ville)
    ville["pietons"] = generer_pietons(ville)
    ville["bateaux"] = generer_bateaux(plan)
    return ville


##
# @brief Fait avancer toute la simulation.
# @param ville Dictionnaire de la simulation.
# @param dt Temps écoulé depuis la dernière image.
def mettre_a_jour(ville, dt):
    """Met à jour les feux, les piétons, les voitures, les bateaux et l'heure."""
    mettre_a_jour_feux(ville, dt)
    mettre_a_jour_pietons(ville, dt)
    mettre_a_jour_voitures(ville, dt)
    mettre_a_jour_bateaux(ville, dt)
    ville["temps_refus"] = max(0.0, ville["temps_refus"] - dt)
    ville["heure"] = (ville["heure"] + dt * 24 / DUREE_JOURNEE) % 24
