##
# @file pietons.py
# @brief Fait marcher et traverser les piétons.
# @author Sokhna Oumou DIOUF

import math
import random

from trafic.constantes import (
    DECALAGE_TROTTOIR, DUREE_VERT, MARGE_ENTREE, MARGE_PIETON, MARGE_SORTIE, MARGE_VIRAGE, NB_PIETONS,
    NB_TENUES, PASSAGE_CARREFOUR, PASSAGE_PLACE, PATIENCE, VITESSE_PIETON, VITESSE_TRAVERSEE
)
from trafic.feux import couleur_feu
from trafic.geometrie import calculer_distances, decaler_ligne, point_sur_ligne


##
# @brief Place les piétons sur les trottoirs.
# @param ville Dictionnaire de la simulation.
# @return La liste des piétons.
# @details Un piéton longe une rue, traverse au bout, puis revient de l'autre côté.
def generer_pietons(ville):
    """Crée les piétons."""
    pietons = []
    for _ in range(NB_PIETONS):
        troncon = random.choice(ville["troncons"])
        cote = random.choice([-1, 1])
        debut, fin = troncon["trottoirs"][cote]
        pietons.append({
            "troncon": troncon,
            "cote": cote,
            "sens": random.choice([-1, 1]),
            "s": random.uniform(debut, fin),
            "etat": "marche",
            "progres": 0.0,
            "vitesse": VITESSE_PIETON * random.uniform(0.8, 1.2),
            "ecart": random.uniform(-0.45, 0.45),   # pour ne pas marcher tous sur la même ligne
            "couleur": random.randrange(NB_TENUES),
            "clarte": 1.0,
            "pas": random.uniform(0, 4)
        })
    return pietons


##
# @brief Donne les deux bouts du trottoir d'une rue.
# @param troncon La rue.
# @return Distance du début et de la fin, au niveau des passages piétons.
def limites_trottoir(troncon):
    """Calcule où commence et où finit le trottoir."""
    marges = [{"bord": 0.0, "place": PASSAGE_PLACE}.get(n, PASSAGE_CARREFOUR) for n in troncon["noeuds"]]
    return troncon["debut"] + marges[0], troncon["fin"] - marges[1]


##
# @brief Donne la distance entre un point et la rue la plus proche, sans compter celle du piéton.
# @param x Position x du point.
# @param y Position y du point.
# @param rue Numéro de la rue du piéton.
# @param milieux Liste des points du milieu de chaque rue.
# @return La distance au milieu de l'autre rue.
def distance_autres_rues(x, y, rue, milieux):
    """Mesure si un point est trop près d'une autre rue."""
    return min(math.dist((x, y), p) for n, points in enumerate(milieux) if n != rue for p in points)


##
# @brief Calcule où les piétons marchent, attendent et traversent.
# @param ville Dictionnaire de la simulation.
# @details Quand deux rues se rejoignent en pointe, le bout du trottoir est trop près de l'autre rue.
#          Le piéton attend alors plus loin en arrière. Pour traverser, il passe par le point du passage
#          qui est le plus loin possible des deux rues.
def creer_trottoirs(ville):
    """Prépare les trottoirs et les traversées."""
    rues = ville["plan"]["rues"]
    milieux = [decaler_ligne(points, 0, d[-1], 0) for points, d in zip(rues, ville["distances"])]
    for troncon in ville["troncons"]:
        rue = troncon["rue"]
        troncon["trottoirs"] = {}
        troncon["lignes"] = {}

        def point(s, decalage):
            x, y, dx, dy = point_sur_ligne(rues[rue], ville["distances"][rue], s)
            return x - dy * decalage, y + dx * decalage

        def marge(s, decalage):
            return distance_autres_rues(*point(s, decalage), rue, milieux)

        debut, fin = limites_trottoir(troncon)
        bouts = ((debut, 1, troncon["noeuds"][0]), (fin, -1, troncon["noeuds"][1]))
        trajets = {}
        for cote in (-1, 1):
            limites = []
            for bout, sens, noeud in bouts:
                s = bout
                while marge(s, cote * DECALAGE_TROTTOIR) < MARGE_PIETON and abs(s - bout) < 4:
                    s += sens * 0.2
                limites.append(s)
                trajet = [point(s, cote * DECALAGE_TROTTOIR)]
                if s != bout:
                    essais = [(bout + sens * a / 5, cote * b / 5) for a in range(6) for b in range(17, 26)]
                    trajet.append(point(*max(essais, key=lambda e: min(abs(e[1]), marge(*e)))))
                trajets[(noeud, sens, cote)] = trajet
            troncon["trottoirs"][cote] = tuple(limites)
            ligne = decaler_ligne(rues[rue], limites[0], limites[1], cote * DECALAGE_TROTTOIR)
            troncon["lignes"][cote] = (ligne, calculer_distances(ligne))

        for _, sens, noeud in bouts:
            passage = ville["passages"].get((noeud, rue, sens))
            if passage:
                aller = trajets[(noeud, sens, -1)] + trajets[(noeud, sens, 1)][::-1]
                passage["trajets"] = {-1: aller, 1: aller[::-1]}
                passage["distances"] = {k: calculer_distances(t) for k, t in passage["trajets"].items()}
                passage["duree"] = passage["distances"][1][-1] / VITESSE_TRAVERSEE


##
# @brief Vérifie si un piéton peut commencer à traverser.
# @param passage Le passage piéton.
# @param ville Dictionnaire de la simulation.
# @return True si la voie est libre.
# @details À un feu, il faut que la rue soit au rouge assez longtemps. Dans tous les cas, aucune voiture
#          ne doit être sur le passage ou en train d'y arriver.
def peut_traverser(passage, ville):
    """Vérifie le feu et les voitures avant de traverser."""
    voies, occupation = ville["voies"], ville["occupation"]
    entree, sortie = passage["entree"], passage["sortie"]
    fin = voies[entree]["longueur"]
    if any(a["engage"] and (a["engage"]["sortie"] == sortie or a["voie"] == entree) for a in ville["voitures"]):
        return False
    if any(a["s"] < MARGE_SORTIE for a in occupation.get(sortie, [])):
        return False
    if any(a["s"] < MARGE_VIRAGE for n in voies[entree]["suivantes"] for a in occupation.get(n, [])):
        return False
    if passage["noeud"] == "place":
        # On laisse passer les voitures qui attendent déjà depuis un moment
        for a in occupation.get(entree, []):
            if fin - a["s"] < MARGE_ENTREE and (a["vitesse"] > 0 or a["attente"] > PATIENCE):
                return False
        return True
    feu = ville["feux"][passage["noeud"]]
    return couleur_feu(feu, passage["rue"]) == "rouge" and feu["etat"] == "vert" \
        and DUREE_VERT - feu["temps"] > passage["duree"]


##
# @brief Fait marcher et traverser les piétons.
# @param ville Dictionnaire de la simulation.
# @param dt Temps écoulé depuis la dernière image.
def mettre_a_jour_pietons(ville, dt):
    """Gère la marche, l'attente et la traversée des piétons."""
    for p in ville["pietons"]:
        debut, fin = p["troncon"]["trottoirs"][p["cote"]]
        if p["etat"] == "marche":
            p["s"] += p["sens"] * p["vitesse"] * dt
            p["pas"] += dt * 5
            if debut < p["s"] < fin:
                continue
            p["s"] = min(max(p["s"], debut), fin)
            noeud = p["troncon"]["noeuds"][1 if p["sens"] > 0 else 0]
            p["passage"] = ville["passages"].get((noeud, p["troncon"]["rue"], -p["sens"]))
            if p["passage"] is None:
                p["sens"] = -p["sens"]   # bord de la ville, demi-tour
            else:
                p["etat"] = "attend"
        elif p["etat"] == "attend":
            if peut_traverser(p["passage"], ville):
                p["etat"] = "traverse"
                p["progres"] = 0.0
                p["passage"]["occupe"] += 1
        else:
            p["progres"] += dt / p["passage"]["duree"]
            p["pas"] += dt * 7
            if p["progres"] >= 1.0:
                p["passage"]["occupe"] -= 1
                bout = 1 if p["sens"] > 0 else 0
                p["cote"], p["sens"], p["etat"] = -p["cote"], -p["sens"], "marche"
                p["s"] = p["troncon"]["trottoirs"][p["cote"]][bout]


##
# @brief Donne la position et la direction d'un piéton.
# @param p Le piéton.
# @return x, y, dx, dy.
def position_pieton(p):
    """Calcule où est le piéton."""
    debut, fin = p["troncon"]["trottoirs"][p["cote"]]
    ligne, longueurs = p["troncon"]["lignes"][p["cote"]]
    x, y, dx, dy = point_sur_ligne(ligne, longueurs, (p["s"] - debut) / (fin - debut) * longueurs[-1])

    # Près d'un passage, on se décale en arrière pour ne pas attendre tous au même endroit
    pres = 1 - min(1.0, min(p["s"] - debut, fin - p["s"]) / 2)
    recul = abs(p["ecart"]) * pres * (1 if p["s"] - debut < fin - p["s"] else -1)
    if p["etat"] == "traverse":
        trajet, distances = p["passage"]["trajets"][p["cote"]], p["passage"]["distances"][p["cote"]]
        px, py, vx, vy = point_sur_ligne(trajet, distances, p["progres"] * distances[-1])
        return px + dx * recul, py + dy * recul, vx, vy

    decalage = p["ecart"] * (1 - pres)
    vers = (dx * p["sens"], dy * p["sens"]) if p["etat"] == "marche" else (dy * p["cote"], -dx * p["cote"])
    return x - dy * decalage + dx * recul, y + dx * decalage + dy * recul, vers[0], vers[1]
