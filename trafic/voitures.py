##
# @file voitures.py
# @brief Fait rouler les voitures.
# @author Sokhna Oumou DIOUF

import math
import random

from trafic.chemin import trouver_chemin
from trafic.constantes import (
    ACCELERATION, ATTENTE_CARREFOUR, ATTENTE_PLACE, DEMI_ESSIEUX, DISTANCE_ARRET, DISTANCE_EN_FACE,
    DISTANCE_PLACE, DISTANCE_PREMIERE, DISTANCE_SECURITE, FREINAGE, MAX_PLACE, NB_COULEURS, NB_VOITURES,
    RETRAIT_PASSAGE, SEUIL_BLOCAGE, VUE
)
from trafic.feux import couleur_feu
from trafic.geometrie import point_sur_ligne


##
# @brief Choisit une rue qui sort de la ville comme destination.
# @param v La voiture.
# @param ville Dictionnaire de la simulation.
# @param depart Voie à partir de laquelle on cherche.
# @param a_eviter Numéro d'une voie à ne pas prendre, ou None.
# @return La liste des voies à suivre, ou None si on ne trouve rien.
def choisir_destination(v, ville, depart, a_eviter=None):
    """Donne une nouvelle destination à la voiture."""
    voies = ville["voies"]
    destinations = [n for n in ville["sorties"] if voies[n]["troncon"] != voies[depart]["troncon"]]
    random.shuffle(destinations)
    for destination in destinations:
        chemin = trouver_chemin(ville, depart, destination, a_eviter)
        if chemin:
            v["destination"] = destination
            return chemin
    return None


##
# @brief Recalcule le chemin d'une voiture.
# @param v La voiture.
# @param ville Dictionnaire de la simulation.
# @param a_eviter Numéro d'une voie à ne pas prendre, ou None.
# @details Si la voiture est déjà dans un carrefour, elle finit son virage et le nouveau chemin commence après.
#          Si la destination n'est plus accessible, elle en prend une autre.
def recalculer_chemin(v, ville, a_eviter=None):
    """Cherche un autre chemin."""
    garde = []
    depart = v["voie"]
    if v["engage"] and v["engage"]["sortie"] in v["chemin"]:
        garde = v["chemin"][:v["chemin"].index(v["engage"]["sortie"]) + 1]
        depart = garde[-1]
    if depart == v["destination"]:
        v["chemin"] = garde
        return
    chemin = trouver_chemin(ville, depart, v["destination"], a_eviter)
    if not chemin:
        chemin = choisir_destination(v, ville, depart, a_eviter)
    if chemin:
        v["chemin"] = garde + chemin


##
# @brief Ajoute une voiture à un endroit de la ville.
# @param ville Dictionnaire de la simulation.
# @param voie Numéro de la voie.
# @param s Distance depuis le début de la voie.
# @return True si la voiture a été ajoutée.
def ajouter_voiture(ville, voie, s):
    """Crée une voiture avec une destination."""
    if any(abs(autre["s"] - s) < DISTANCE_SECURITE + 1 for autre in ville["occupation"].get(voie, [])):
        return False
    v = {"voie": voie, "s": s, "vitesse": 0.0, "attente": 0.0, "prochain_calcul": SEUIL_BLOCAGE,
         "engage": None, "chemin": [], "precedente": None,
         "destination": voie, "couleur": random.randrange(NB_COULEURS), "clarte": 1.0}
    if voie not in ville["sorties"]:
        chemin = choisir_destination(v, ville, voie)
        if chemin is None:
            return False
        v["chemin"] = chemin
    ville["voitures"].append(v)
    ville["occupation"].setdefault(voie, []).append(v)
    return True


##
# @brief Place les voitures au début de la simulation.
# @param n_voitures Nombre de voitures.
# @param ville Dictionnaire de la simulation.
def generer_voitures(n_voitures, ville):
    """Place les voitures au hasard dans les rues."""
    rues = [n for n, voie in enumerate(ville["voies"]) if voie["genre"] == "rue"]
    for _ in range(n_voitures * 20):
        if len(ville["voitures"]) >= n_voitures:
            break
        voie = random.choice(rues)
        fin = ville["voies"][voie]["longueur"] - DISTANCE_ARRET - 0.5
        ajouter_voiture(ville, voie, random.uniform(2.5, max(2.6, fin)))


##
# @brief Range les voitures par voie.
# @param voitures Liste des voitures.
# @return Un dictionnaire {numéro de voie: liste des voitures}.
def calculer_occupation(voitures):
    """Indique quelles voitures sont sur chaque voie."""
    occupation = {}
    for v in voitures:
        occupation.setdefault(v["voie"], []).append(v)
    return occupation


##
# @brief Cherche la voiture la plus proche devant.
# @param v La voiture.
# @param voie Une voie du chemin de la voiture.
# @param debut Distance entre la voiture et le début de cette voie.
# @param ville Dictionnaire de la simulation.
# @return La distance et la voiture, ou (None, None).
# @details On regarde aussi les voies qui commencent au même endroit, parce que l'arrière d'une voiture
#          qui tourne gêne encore. Au rond-point, on regarde celles qui vont arriver au même point.
def voiture_devant(v, voie, debut, ville):
    """Trouve la voiture à suivre sur une voie."""
    occupation = ville["occupation"]
    trouvees = [(debut + a["s"], a) for a in occupation.get(voie, [])]
    donnees = ville["voies"][voie]
    for jumelle in donnees["jumelles"]:
        trouvees += [(debut + a["s"], a) for a in occupation.get(jumelle, []) if a["s"] < 8]
        if ville["voies"][jumelle]["genre"] == "sortie":
            longueur = ville["voies"][jumelle]["longueur"]
            rue = ville["voies"][jumelle]["suivantes"][0]
            trouvees += [(debut + longueur + a["s"], a) for a in occupation.get(rue, []) if a["s"] < 1.2]
    for autre in donnees["fusion"]:
        reste = ville["voies"][autre]["longueur"]
        trouvees += [(debut + donnees["longueur"] - reste + a["s"], a)
                     for a in occupation.get(autre, []) if reste - a["s"] < 12]
    trouvees = [(d, a) for d, a in trouvees if a is not v and d > 0]
    return min(trouvees, key=lambda t: t[0]) if trouvees else (None, None)


##
# @brief Vérifie s'il reste de la place dans la rue après le carrefour.
# @param sortie Numéro de la rue.
# @param ville Dictionnaire de la simulation.
# @return True si une voiture de plus peut s'y arrêter.
# @details On compte aussi les voitures qui sont dans le carrefour et qui vont vers cette rue.
#          On ne compte pas celles qui ont déjà réservé le carrefour suivant, parce qu'elles s'en vont.
def place_dans_rue(sortie, ville):
    """Compte les places libres dans une rue."""
    voie = ville["voies"][sortie]
    if voie["noeud"] == "bord":
        return True
    places = int((voie["longueur"] - DISTANCE_ARRET - 1.5) / DISTANCE_SECURITE) + 1
    prises = sum(1 for a in ville["occupation"].get(sortie, [])
                 if not a["engage"] or a["engage"]["voie"] not in voie["suivantes"])
    for a in ville["voitures"]:
        if a["engage"] and a["engage"]["sortie"] == sortie and a["voie"] != sortie:
            prises += 1
    return prises < places


##
# @brief Décide si une voiture doit attendre avant d'entrer dans un carrefour.
# @param v La voiture.
# @param virage Numéro du virage qu'elle veut prendre.
# @param ville Dictionnaire de la simulation.
# @return True si elle doit attendre.
# @details Elle attend si le feu n'est pas vert, si un piéton traverse, s'il n'y a pas de place après,
#          ou si une autre voiture passe déjà sur son trajet. Pour tourner à gauche, elle laisse passer
#          celles d'en face, sauf si elle attend depuis plus longtemps qu'elles.
def attendre_au_feu(v, virage, ville):
    """Vérifie le feu, les piétons et les autres voitures."""
    voies = ville["voies"]
    voie = voies[virage]
    entree, sortie = voies[v["voie"]], voie["suivantes"][0]
    rue = ville["troncons"][entree["troncon"]]["rue"]
    feu = ville["feux"][voie["noeud"]]
    if couleur_feu(feu, rue) != "vert":
        return True
    if entree["passage_fin"]["occupe"] or voies[sortie]["passage"]["occupe"] or not place_dans_rue(sortie, ville):
        return True
    for a in ville["voitures"]:
        if a["engage"]:
            if a["engage"]["voie"] in voie["conflits"]:
                return True
        elif a["chemin"] and a["chemin"][0] in voie["conflits"] and a is not v:
            rue_a = ville["troncons"][voies[a["voie"]]["troncon"]]["rue"]
            reste = voies[a["voie"]]["longueur"] - a["s"]
            if couleur_feu(feu, rue_a) != "vert" or not place_dans_rue(voies[a["chemin"][0]]["suivantes"][0], ville):
                continue
            if a["attente"] > v["attente"] + ATTENTE_CARREFOUR and reste < DISTANCE_PREMIERE:
                return True
            en_face = voie["a_gauche"] and not voies[a["chemin"][0]]["a_gauche"]
            if en_face and reste < DISTANCE_EN_FACE and v["attente"] < a["attente"] + ATTENTE_CARREFOUR:
                return True
    return False


##
# @brief Décide si une voiture doit attendre avant d'entrer dans le rond-point.
# @param v La voiture.
# @param entree Numéro de la voie d'entrée.
# @param sortie Numéro de la rue par où elle veut sortir.
# @param ville Dictionnaire de la simulation.
# @return True si elle doit attendre.
# @details Les voitures déjà dans l'anneau ont la priorité. On attend aussi s'il est trop plein,
#          s'il n'y a pas de place dans la rue de sortie ou si un piéton traverse.
#          Si une autre voiture attend depuis plus longtemps pour la même sortie, elle passe avant.
def attendre_a_la_place(v, entree, sortie, ville):
    """Vérifie si on peut entrer dans le rond-point."""
    voies, occupation = ville["voies"], ville["occupation"]
    if voies[v["voie"]]["passage_fin"]["occupe"] or not place_dans_rue(sortie, ville):
        return True
    dedans = [a for a in ville["voitures"] if a["engage"] and a["engage"]["noeud"] == "place"]
    if len(dedans) >= MAX_PLACE:
        return True
    for n in ville["arrivees"]["place"]:
        for a in occupation.get(n, []):
            premiere = voies[n]["longueur"] - a["s"] < DISTANCE_PREMIERE and not a["engage"]
            if premiere and sortie in a["chemin"][:12] and a["attente"] > v["attente"] + ATTENTE_PLACE:
                return True
    devant_rue = voies[entree]["fusion"][0]
    if occupation.get(devant_rue):
        return True
    trajet = voies[v["voie"]]["longueur"] - v["s"] + voies[entree]["longueur"]
    for a in dedans:
        if devant_rue in a["chemin"]:
            distance = voies[devant_rue]["longueur"] - a["s"] + voies[a["voie"]]["longueur"]
            distance += sum(voies[n]["longueur"] for n in a["chemin"][:a["chemin"].index(devant_rue)])
            if distance < DISTANCE_PLACE or distance < trajet + 9:
                return True
    return False


##
# @brief Calcule la vitesse à laquelle une voiture peut rouler.
# @param v La voiture.
# @param ville Dictionnaire de la simulation.
# @return La vitesse maximale possible.
# @details Pour chaque chose devant (voiture, virage, feu, piéton), on calcule la vitesse qui permet
#          de freiner à temps avec racine(vp * vp + 2 * freinage * distance), et on garde la plus petite.
#          Quand la voiture ne peut plus s'arrêter avant la ligne, elle réserve son passage dans le carrefour.
def vitesse_possible(v, ville):
    """Donne la vitesse maximale selon ce qu'il y a devant."""
    voies = ville["voies"]
    points = [(0.0, voies[v["voie"]]["vitesse"])]
    route = [v["voie"]] + v["chemin"]
    debut = -v["s"]
    for i, numero in enumerate(route):
        voie = voies[numero]
        if debut > VUE:
            break
        if i > 0:
            points.append((debut, voie["vitesse"]))
            # Piéton sur le passage à la sortie du rond-point
            passage = voie["passage"] if voie["genre"] == "rue" else None
            if passage and passage["occupe"] and debut - RETRAIT_PASSAGE > -0.3:
                points.append((debut - RETRAIT_PASSAGE, 0.0))
        distance, devant = voiture_devant(v, numero, debut, ville)
        if devant:
            points.append((distance - DISTANCE_SECURITE, devant["vitesse"]))

        if voie["genre"] == "rue" and i + 1 < len(route):
            suivante = route[i + 1]
            if not v["engage"] or v["engage"]["voie"] != suivante:
                distance = debut + voie["longueur"] - DISTANCE_ARRET
                if i > 0:
                    points.append((distance, 0.0))
                    break
                sortie = next(n for n in route[1:] if voies[n]["genre"] == "rue")
                if voie["noeud"] == "place":
                    attendre = attendre_a_la_place(v, suivante, sortie, ville)
                else:
                    attendre = attendre_au_feu(v, suivante, ville)
                if attendre or v["engage"]:
                    points.append((distance, 0.0))
                    break
                if distance > v["vitesse"] ** 2 / (2 * FREINAGE) + 0.6:
                    break
                v["engage"] = {"voie": suivante, "sortie": sortie, "noeud": voie["noeud"]}
        debut += voie["longueur"]
    return min(math.sqrt(vp ** 2 + 2 * FREINAGE * max(0.0, d)) for d, vp in points)


##
# @brief Fait avancer toutes les voitures.
# @param ville Dictionnaire de la simulation.
# @param dt Temps écoulé depuis la dernière image.
# @details Une voiture arrivée au bord de la ville disparaît, et une autre entre par une rue au hasard.
#          Tout ça se passe en dehors de l'écran.
def mettre_a_jour_voitures(ville, dt):
    """Met à jour la vitesse, la position et le chemin des voitures."""
    voies = ville["voies"]
    vitesses = [vitesse_possible(v, ville) for v in ville["voitures"]]
    for v, possible in zip(ville["voitures"], vitesses):
        v["vitesse"] = min(possible, v["vitesse"] + ACCELERATION * dt)
        if v["vitesse"] < 0.05:
            v["vitesse"] = 0.0
        v["attente"] = v["attente"] + dt if v["vitesse"] == 0 else 0.0
        if v["attente"] == 0:
            v["prochain_calcul"] = SEUIL_BLOCAGE
        if v["attente"] > v["prochain_calcul"] and not v["engage"] and v["chemin"]:
            v["prochain_calcul"] += SEUIL_BLOCAGE
            bloquee = next(n for n in v["chemin"] if voies[n]["genre"] == "rue")
            recalculer_chemin(v, ville, bloquee)

        v["s"] += v["vitesse"] * dt
        while v["s"] >= voies[v["voie"]]["longueur"] and v["chemin"]:
            v["s"] -= voies[v["voie"]]["longueur"]
            v["precedente"] = v["voie"]
            v["voie"] = v["chemin"].pop(0)
        if v["engage"] and v["voie"] == v["engage"]["sortie"] and v["s"] > RETRAIT_PASSAGE:
            v["engage"] = None

    ville["voitures"] = [v for v in ville["voitures"] if v["chemin"] or v["s"] < voies[v["voie"]]["longueur"] - 0.2]
    ville["occupation"] = calculer_occupation(ville["voitures"])
    if not any(v is ville["choisie"] for v in ville["voitures"]):
        ville["choisie"] = None
    if len(ville["voitures"]) < NB_VOITURES:
        entree = random.choice(ville["entrees"])
        libre = not any(a["s"] < 10 for a in ville["occupation"].get(entree, []))
        if libre and not ville["troncons"][voies[entree]["troncon"]]["ferme"]:
            ajouter_voiture(ville, entree, 0.0)


##
# @brief Calcule la position et la direction d'une voiture.
# @param v La voiture.
# @param voies Liste des voies.
# @return x, y, dx, dy.
# @details La direction va d'un point près des roues arrière à un point près des roues avant.
#          La voiture tourne donc petit à petit au lieu de suivre chaque morceau de la courbe.
def position_voiture(v, voies):
    """Donne la position et l'angle de la voiture."""
    def point(s):
        numero = v["voie"]
        if s < 0 and v["precedente"] is not None:
            numero = v["precedente"]
            s += voies[numero]["longueur"]
        elif s > voies[numero]["longueur"] and v["chemin"]:
            s -= voies[numero]["longueur"]
            numero = v["chemin"][0]
        return point_sur_ligne(voies[numero]["points"], voies[numero]["distances"], s)[:2]

    x, y = point(v["s"])
    x1, y1 = point(v["s"] - DEMI_ESSIEUX)
    x2, y2 = point(v["s"] + DEMI_ESSIEUX)
    longueur = max(math.dist((x1, y1), (x2, y2)), 0.001)
    return x, y, (x2 - x1) / longueur, (y2 - y1) / longueur
