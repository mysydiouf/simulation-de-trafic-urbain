##
# @file chemin.py
# @brief Cherche les chemins dans la ville.
# @author Sokhna Oumou DIOUF

import heapq
import math

from trafic.constantes import COUT_PLACE, COUT_VOITURE


##
# @brief Trouve le chemin le moins coûteux entre deux voies avec A*.
# @param ville Dictionnaire de la simulation.
# @param depart Numéro de la voie de départ.
# @param arrivee Numéro de la voie d'arrivée.
# @param a_eviter Numéro d'une voie à ne pas prendre, ou None.
# @return La liste des voies après le départ, jusqu'à l'arrivée, ou None s'il n'y a pas de chemin.
# @details Une voie coûte sa longueur, plus COUT_VOITURE par voiture dessus. Entrer dans le rond-point
#          coûte plus cher quand des voitures attendent devant.
#          L'heuristique est la distance à vol d'oiseau. Elle n'est jamais plus grande que le vrai trajet.
def trouver_chemin(ville, depart, arrivee, a_eviter=None):
    """Recherche A* sur les voies."""
    voies = ville["voies"]
    but = voies[arrivee]["points"][0]
    # Voitures qui attendent pour entrer sur la place
    cout_place = COUT_PLACE * sum(1 for n in ville["arrivees"]["place"] for a in ville["occupation"].get(n, [])
                                  if a["vitesse"] == 0)
    file = [(0.0, 0.0, depart)]
    couts = {depart: 0.0}
    precedentes = {}
    while file:
        _, cout, actuelle = heapq.heappop(file)
        if actuelle == arrivee and actuelle != depart:
            chemin = []
            while actuelle != depart:
                chemin.append(actuelle)
                actuelle = precedentes[actuelle]
            return chemin[::-1]
        if cout > couts[actuelle]:
            continue
        for suivante in voies[actuelle]["suivantes"]:
            voie = voies[suivante]
            if suivante == a_eviter or (voie["troncon"] is not None and ville["troncons"][voie["troncon"]]["ferme"]):
                continue
            nouveau = cout + voie["longueur"] + COUT_VOITURE * len(ville["occupation"].get(suivante, []))
            if voie["genre"] == "entree":
                nouveau += cout_place
            if nouveau < couts.get(suivante, math.inf):
                couts[suivante] = nouveau
                precedentes[suivante] = actuelle
                reste = 0.0 if suivante == arrivee else math.dist(voie["points"][-1], but)
                heapq.heappush(file, (nouveau + reste, nouveau, suivante))
    return None


##
# @brief Vérifie que toutes les voitures peuvent encore sortir de la ville.
# @param ville Dictionnaire de la simulation.
# @return True s'il y a un chemin vers une sortie depuis chaque rue.
# @details Il faut aussi garder au moins trois sorties ouvertes dans la ville.
def ville_accessible(ville):
    """Vérifie que les rues fermées ne bloquent personne."""
    voies, troncons = ville["voies"], ville["troncons"]
    ouvertes = {n for n in ville["sorties"] if not troncons[voies[n]["troncon"]]["ferme"]}
    if len(ouvertes) < 3:
        return False
    # On part des sorties et on remonte les voies
    bonnes = set(ouvertes)
    change = True
    while change:
        change = False
        for n, voie in enumerate(voies):
            if n in bonnes:
                continue
            for s in voie["suivantes"]:
                troncon = voies[s]["troncon"]
                if s in bonnes and (troncon is None or not troncons[troncon]["ferme"]):
                    bonnes.add(n)
                    change = True
                    break
    return all(n in bonnes for n, voie in enumerate(voies) if voie["genre"] == "rue" and n not in ville["sorties"])
