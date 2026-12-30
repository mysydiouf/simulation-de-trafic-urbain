##
# @file bateaux.py
# @brief Fait avancer les bateaux sur la rivière.
# @author Sokhna Oumou DIOUF

import random

from trafic.constantes import DECALAGE_BATEAU, LIMITES, NB_BATEAUX, NB_COQUES, VITESSES_BATEAUX
from trafic.geometrie import calculer_distances, decaler_ligne


##
# @brief Place les bateaux sur la rivière.
# @param plan Le plan de la ville.
# @return La liste des bateaux.
# @details Les bateaux d'un même sens ont la même vitesse et le même écart, donc ils ne se rattrapent pas.
#          Chaque sens a son côté de la rivière.
def generer_bateaux(plan):
    """Crée les bateaux."""
    distances = calculer_distances(plan["riviere"])
    dedans = [s for (x, _), s in zip(plan["riviere"], distances) if LIMITES[0] - 5 <= x <= LIMITES[2] + 5]
    bateaux = []
    for sens in (1, -1):
        points = decaler_ligne(plan["riviere"], dedans[0], dedans[-1], sens * DECALAGE_BATEAU)[::sens]
        trajet = calculer_distances(points)
        depart = random.uniform(0, trajet[-1])
        for i in range(NB_BATEAUX):
            bateaux.append({
                "points": points,
                "distances": trajet,
                "s": (depart + i * trajet[-1] / NB_BATEAUX) % trajet[-1],
                "vitesse": VITESSES_BATEAUX[sens],
                "couleur": (i * 2 + (sens < 0)) % NB_COQUES,
                "clarte": 1.0
            })
    return bateaux


##
# @brief Fait avancer les bateaux.
# @param ville Dictionnaire de la simulation.
# @param dt Temps écoulé depuis la dernière image.
# @details Un bateau arrivé au bout de la rivière repart du début. Les deux bouts sont en dehors de l'écran.
def mettre_a_jour_bateaux(ville, dt):
    """Déplace les bateaux."""
    for b in ville["bateaux"]:
        b["s"] = (b["s"] + b["vitesse"] * dt) % b["distances"][-1]
