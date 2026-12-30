##
# @file routes.py
# @brief Construit les rues, les virages, le rond-point et les passages piétons.
# @author Sokhna Oumou DIOUF

import json
import math
import os

from trafic.constantes import (
    ANGLE_PLACE, DECALAGE_VOIE, DOSSIER_IMAGES, LIGNE_CARREFOUR, LIGNE_PLACE, LIMITES, RAYON_PLACE,
    SORTIE_CARREFOUR, SORTIE_PLACE, VITESSE_MAX, VITESSE_PLACE, VITESSE_VIRAGE
)
from trafic.geometrie import calculer_distances, courbe_bezier, decaler_ligne, point_sur_ligne


##
# @brief Lit le plan de la ville.
# @return Le dictionnaire écrit par le programme qui dessine le décor.
def charger_plan():
    """Charge les rues, les carrefours et les passages piétons."""
    with open(os.path.join(DOSSIER_IMAGES, "plan.json"), encoding="utf-8") as fichier:
        return json.load(fichier)


##
# @brief Ajoute une voie à la ville.
# @param voies Liste des voies.
# @param points Points du milieu de la voie, dans le sens de la circulation.
# @param genre "rue", "virage", "entree", "anneau" ou "sortie".
# @param vitesse Vitesse maximale sur cette voie.
# @param noeud Numéro du carrefour au bout de la voie, "place", "bord" ou None.
# @return Le numéro de la voie.
# @details Une voie "rue" va d'un carrefour à un autre. Les virages relient les rues dans un carrefour.
#          L'entrée, l'anneau et la sortie sont les morceaux du rond-point.
def creer_voie(voies, points, genre, vitesse, noeud=None):
    """Crée une voie à sens unique."""
    distances = calculer_distances(points)
    voies.append({
        "points": points,
        "distances": distances,
        "longueur": distances[-1],
        "genre": genre,
        "vitesse": vitesse,
        "noeud": noeud,
        "suivantes": [],      # voies où on peut aller ensuite
        "jumelles": [],       # voies qui commencent au même endroit
        "fusion": [],         # voies du rond-point qui finissent au même endroit
        "conflits": set(),    # virages qui coupent celui-ci
        "a_gauche": False,
        "passage": None,      # passage piéton au début de la voie
        "passage_fin": None,  # passage piéton au bout de la voie
        "troncon": None
    })
    return len(voies) - 1


##
# @brief Découpe les rues en tronçons entre deux carrefours, avec une voie dans chaque sens.
# @param plan Le plan de la ville.
# @param voies Liste des voies, remplie par la fonction.
# @return La liste des tronçons et un dictionnaire {noeud: branches}.
# @details Une branche est une rue qui arrive à un carrefour ou à la place.
def creer_troncons(plan, voies):
    """Crée les rues à double sens."""
    troncons = []
    branches = {i: [] for i in range(len(plan["carrefours"]))}
    branches["place"] = []
    centres = list(enumerate(plan["carrefours"])) + [("place", plan["place"])]
    x_min, y_min, x_max, y_max = LIMITES

    for numero, points in enumerate(plan["rues"]):
        distances = calculer_distances(points)
        pas = [k * 0.25 for k in range(int(distances[-1] / 0.25) + 1)]
        positions = [point_sur_ligne(points, distances, s)[:2] for s in pas]

        # Carrefours traversés par la rue, dans l'ordre
        noeuds = []
        for nom, centre in centres:
            k = min(range(len(pas)), key=lambda k: math.dist(positions[k], centre))
            if math.dist(positions[k], centre) < 2.5:
                noeuds.append((pas[k], nom))
        noeuds.sort()
        dedans = [s for s, (x, y) in zip(pas, positions) if x_min <= x <= x_max and y_min <= y <= y_max]
        if dedans[0] < noeuds[0][0] - 12:
            noeuds.insert(0, (dedans[0], "bord"))
        if dedans[-1] > noeuds[-1][0] + 12:
            noeuds.append((dedans[-1], "bord"))

        for (s1, nom1), (s2, nom2) in zip(noeuds, noeuds[1:]):
            depart, arret = {}, {}
            for nom in (nom1, nom2):
                depart[nom] = {"bord": 0, "place": SORTIE_PLACE}.get(nom, SORTIE_CARREFOUR)
                arret[nom] = {"bord": 0, "place": LIGNE_PLACE}.get(nom, LIGNE_CARREFOUR)
            aller = creer_voie(voies, decaler_ligne(points, s1 + depart[nom1], s2 - arret[nom2], DECALAGE_VOIE),
                               "rue", VITESSE_MAX, nom2)
            retour = creer_voie(voies, decaler_ligne(points, s1 + arret[nom1], s2 - depart[nom2], -DECALAGE_VOIE)[::-1],
                                "rue", VITESSE_MAX, nom1)
            for v in (aller, retour):
                voies[v]["troncon"] = len(troncons)
            if nom1 != "bord":
                branches[nom1].append({"rue": numero, "sens": 1, "entree": retour, "sortie": aller})
            if nom2 != "bord":
                branches[nom2].append({"rue": numero, "sens": -1, "entree": aller, "sortie": retour})
            troncons.append({"rue": numero, "debut": s1, "fin": s2, "noeuds": (nom1, nom2),
                             "voies": (aller, retour), "ferme": False})
    return troncons, branches


##
# @brief Donne le point et la direction à une extrémité d'une voie.
# @param voie La voie.
# @param fin True pour la fin, False pour le début.
# @return x, y, dx, dy.
def bout_de_voie(voie, fin):
    """Donne le début ou la fin d'une voie."""
    return point_sur_ligne(voie["points"], voie["distances"], voie["longueur"] if fin else 0.0)


##
# @brief Crée les virages d'un carrefour et cherche ceux qui se coupent.
# @param voies Liste des voies.
# @param branches Branches du carrefour.
# @param numero Numéro du carrefour.
# @details Deux virages sont en conflit s'ils viennent de deux rues différentes
#          et passent à moins de 3,3 mètres l'un de l'autre.
def creer_virages(voies, branches, numero):
    """Relie toutes les rues d'un carrefour."""
    virages = []
    for a in branches:
        groupe = []
        for b in branches:
            if a is b:
                continue
            depart, arrivee = bout_de_voie(voies[a["entree"]], True), bout_de_voie(voies[b["sortie"]], False)
            cote = depart[2] * arrivee[3] - depart[3] * arrivee[2]
            tout_droit = depart[2] * arrivee[2] + depart[3] * arrivee[3] > 0.8
            v = creer_voie(voies, courbe_bezier(depart, arrivee), "virage",
                           VITESSE_MAX if tout_droit else VITESSE_VIRAGE, numero)
            voies[v]["a_gauche"] = not tout_droit and cote < 0
            voies[v]["suivantes"] = [b["sortie"]]
            voies[a["entree"]]["suivantes"].append(v)
            groupe.append(v)
        for v in groupe:
            voies[v]["jumelles"] = [w for w in groupe if w != v]
        virages.append(groupe)

    for i, groupe in enumerate(virages):
        for autre in virages[i + 1:]:
            for v in groupe:
                for w in autre:
                    if min(math.dist(p, q) for p in voies[v]["points"] for q in voies[w]["points"]) < 3.3:
                        voies[v]["conflits"].add(w)
                        voies[w]["conflits"].add(v)


##
# @brief Crée les voies du rond-point.
# @param voies Liste des voies.
# @param branches Rues qui arrivent sur la place.
# @param centre Centre de la place.
# @details On tourne dans le sens inverse des aiguilles d'une montre, comme en France.
#          Pour chaque rue, il y a un point où on sort de l'anneau, puis un point où on y entre.
def creer_rond_point(voies, branches, centre):
    """Crée l'anneau, les entrées et les sorties."""
    def sur_anneau(angle):
        a = math.radians(angle)
        return (centre[0] + RAYON_PLACE * math.cos(a), centre[1] + RAYON_PLACE * math.sin(a),
                math.sin(a), -math.cos(a))

    bords = []
    for b in branches:
        x1, y1 = bout_de_voie(voies[b["entree"]], True)[:2]
        x2, y2 = bout_de_voie(voies[b["sortie"]], False)[:2]
        angle1 = math.atan2(y1 - centre[1], x1 - centre[0])
        angle2 = math.atan2(y2 - centre[1], x2 - centre[0])
        milieu = math.degrees(math.atan2(math.sin(angle1) + math.sin(angle2), math.cos(angle1) + math.cos(angle2)))
        bords.append((milieu % 360, b))
    bords.sort(key=lambda bord: -bord[0])

    anneaux = []
    for i, (angle, b) in enumerate(bords):
        suivant = bords[(i + 1) % len(bords)][0]
        if suivant >= angle:
            suivant -= 360
        for a1, a2 in ((angle + ANGLE_PLACE, angle - ANGLE_PLACE), (angle - ANGLE_PLACE, suivant + ANGLE_PLACE)):
            n = max(3, int(abs(a1 - a2) / 5))
            points = [sur_anneau(a1 + (a2 - a1) * k / n)[:2] for k in range(n + 1)]
            anneaux.append(creer_voie(voies, points, "anneau", VITESSE_PLACE, "place"))
        courbe = courbe_bezier(bout_de_voie(voies[b["entree"]], True), sur_anneau(angle - ANGLE_PLACE))
        entree = creer_voie(voies, courbe, "entree", VITESSE_PLACE, "place")
        courbe = courbe_bezier(sur_anneau(angle + ANGLE_PLACE), bout_de_voie(voies[b["sortie"]], False))
        sortie = creer_voie(voies, courbe, "sortie", VITESSE_PLACE, "place")
        voies[b["entree"]]["suivantes"] = [entree]
        voies[sortie]["suivantes"] = [b["sortie"]]
        b["anneau_entree"], b["anneau_sortie"] = entree, sortie

    for i, (_, b) in enumerate(bords):
        devant_rue, apres_rue, avant_rue = anneaux[2 * i], anneaux[2 * i + 1], anneaux[2 * i - 1]
        voies[avant_rue]["suivantes"] = [devant_rue, b["anneau_sortie"]]
        voies[devant_rue]["suivantes"] = [apres_rue]
        voies[b["anneau_entree"]]["suivantes"] = [apres_rue]
        voies[devant_rue]["jumelles"] = [b["anneau_sortie"]]
        voies[b["anneau_sortie"]]["jumelles"] = [devant_rue]
        voies[devant_rue]["fusion"] = [b["anneau_entree"]]
        voies[b["anneau_entree"]]["fusion"] = [devant_rue]


##
# @brief Associe chaque passage piéton aux voies qu'il coupe.
# @param plan Le plan de la ville.
# @param voies Liste des voies.
# @param branches Dictionnaire des branches.
# @return Un dictionnaire {(noeud, rue, sens): passage}.
def creer_passages(plan, voies, branches):
    """Crée les passages piétons."""
    passages = {}
    for p in plan["passages"]:
        noeud = p["carrefour"] if p["carrefour"] >= 0 else "place"
        for b in branches[noeud]:
            if b["rue"] == p["rue"] and b["sens"] == p["sens"]:
                passage = {"x": p["x"], "y": p["z"], "dx": p["dx"], "dy": p["dz"], "noeud": noeud,
                           "entree": b["entree"], "sortie": b["sortie"], "rue": b["rue"], "occupe": 0}
                voies[b["entree"]]["passage_fin"] = passage
                voies[b["sortie"]]["passage"] = passage
                passages[(noeud, b["rue"], b["sens"])] = passage
    return passages
