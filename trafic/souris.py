##
# @file souris.py
# @brief Gère les clics : choisir une voiture, fermer ou rouvrir une rue.
# @author Sokhna Oumou DIOUF

import math

from trafic.chemin import ville_accessible
from trafic.constantes import DUREE_REFUS, RAYON_CLIC
from trafic.geometrie import decaler_ligne, position_ecran, position_ville
from trafic.voitures import position_voiture, recalculer_chemin


##
# @brief Cherche la voiture sous la souris.
# @param position Position de la souris en pixels.
# @param ville Dictionnaire de la simulation.
# @return La voiture la plus proche du clic, ou None s'il n'y en a pas.
def trouver_voiture(position, ville):
    """Trouve la voiture cliquée."""
    meilleure, plus_petite = None, RAYON_CLIC
    for v in ville["voitures"]:
        x, y = position_voiture(v, ville["voies"])[:2]
        distance = math.dist(position, position_ecran(x, y, 0.7, ville))
        if distance < plus_petite:
            meilleure, plus_petite = v, distance
    return meilleure


##
# @brief Gère un clic de souris.
# @param position Position de la souris en pixels.
# @param bouton 1 pour le clic gauche, 3 pour le clic droit.
# @param ville Dictionnaire de la simulation.
# @details Le clic gauche sur une voiture montre son chemin, et un deuxième clic le cache.
#          Le clic gauche sur une rue la ferme et le clic droit la rouvre.
def gerer_clic(position, bouton, ville):
    """Choisit une voiture, ferme ou rouvre une rue."""
    voiture = trouver_voiture(position, ville)
    troncon = trouver_troncon(position, ville)
    if bouton == 1 and voiture:
        ville["choisie"] = None if voiture is ville["choisie"] else voiture
    elif bouton == 1 and troncon:
        fermer_rue(troncon, ville)
    elif bouton == 3 and troncon:
        troncon["ferme"] = False


##
# @brief Cherche la rue sous la souris.
# @param position Position de la souris en pixels.
# @param ville Dictionnaire de la simulation.
# @return Le tronçon, ou None si on n'est pas sur une rue.
def trouver_troncon(position, ville):
    """Trouve la rue la plus proche du clic."""
    x, y = position_ville(position, ville)
    meilleur, plus_petite = None, 4.0
    for troncon in ville["troncons"]:
        points = ville["plan"]["rues"][troncon["rue"]]
        for px, py in decaler_ligne(points, troncon["debut"] + 5, troncon["fin"] - 5, 0):
            if math.dist((x, y), (px, py)) < plus_petite:
                meilleur, plus_petite = troncon, math.dist((x, y), (px, py))
    return meilleur


##
# @brief Ferme une rue dans les deux sens.
# @param troncon La rue à fermer.
# @param ville Dictionnaire de la simulation.
# @return True si la rue a été fermée.
# @details Les voitures déjà dedans peuvent sortir. Une voiture déjà engagée dans le carrefour
#          finit son virage, mais aucune autre n'entre. Celles qui voulaient passer par là recalculent leur
#          chemin. On refuse si une partie de la ville n'a plus de sortie ou s'il reste moins de trois
#          sorties, et la rue clignote en rouge.
def fermer_rue(troncon, ville):
    """Ferme une rue à la circulation."""
    if troncon["ferme"]:
        return False
    troncon["ferme"] = True
    if not ville_accessible(ville):
        troncon["ferme"] = False
        ville["refusee"], ville["temps_refus"] = troncon, DUREE_REFUS
        return False
    for v in ville["voitures"]:
        a_venir = [n for n in v["chemin"] if not v["engage"] or n != v["engage"]["sortie"]]
        if any(n in troncon["voies"] for n in a_venir):
            recalculer_chemin(v, ville)
    return True
