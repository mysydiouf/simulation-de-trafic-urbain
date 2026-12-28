##
# @file simulation_trafic.py
# @brief Simulation de trafic routier dans une ville en relief, avec Pygame.
# @details Les rues sont courbes et à double sens. Les voitures trouvent leur chemin avec A*,
#          s'arrêtent aux feux, cèdent le passage au rond-point et laissent traverser les piétons.
#          Le décor et les voitures sont des images 3D calculées avant avec Godot.
#          La position des rues vient du fichier images/plan.json.
#          Les distances sont en mètres et les temps en secondes, sauf dans la partie dessin.
# @author Sokhna Oumou DIOUF
# @date Avril 2025

import bisect
import heapq
import json
import math
import os
import random

import pygame

# --- Fenêtre ---

## @brief Largeur de la fenêtre en pixels.
LARGEUR = 1280
## @brief Hauteur de la fenêtre en pixels.
HAUTEUR = 800
## @brief Nombre d'images par seconde.
FPS = 60
## @brief Dossier des images.
DOSSIER_IMAGES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "images")

# --- Rues ---

## @brief Limites de la ville : x minimum, y minimum, x maximum, y maximum. C'est plus grand que l'écran.
LIMITES = (-62, -64, 66, 66)
## @brief Distance entre le milieu de la rue et le milieu d'une voie.
DECALAGE_VOIE = 1.75
## @brief Distance entre le milieu de la rue et le chemin des piétons sur le trottoir.
DECALAGE_TROTTOIR = 5.0
## @brief Distance entre le centre d'un carrefour et la ligne d'arrêt.
LIGNE_CARREFOUR = 8.9
## @brief Distance entre le centre d'un carrefour et le début des voies qui en sortent.
SORTIE_CARREFOUR = 6.0
## @brief Distance entre le centre de la place et la ligne d'arrêt.
LIGNE_PLACE = 15.7
## @brief Distance entre le centre de la place et le début des voies qui en sortent.
SORTIE_PLACE = 11.5
## @brief Rayon du cercle suivi par les voitures dans le rond-point.
RAYON_PLACE = 8.5
## @brief Angle entre une rue et l'endroit où on entre dans le rond-point, en degrés.
ANGLE_PLACE = 28

# --- Voitures ---

## @brief Nombre de voitures dans la ville, écran et alentours compris.
NB_VOITURES = 40
## @brief Vitesse maximale en ligne droite.
VITESSE_MAX = 9.0
## @brief Vitesse maximale dans un virage.
VITESSE_VIRAGE = 4.8
## @brief Vitesse maximale dans le rond-point.
VITESSE_PLACE = 5.5
## @brief Accélération d'une voiture.
ACCELERATION = 4.0
## @brief Freinage d'une voiture.
FREINAGE = 6.5
## @brief Distance entre les centres de deux voitures arrêtées l'une derrière l'autre.
DISTANCE_SECURITE = 6.0
## @brief Distance entre le centre d'une voiture arrêtée et la ligne d'arrêt.
DISTANCE_ARRET = 2.7
## @brief Distance qu'une voiture regarde devant elle.
VUE = 40.0
## @brief Temps d'attente au bout duquel une voiture cherche un autre chemin.
SEUIL_BLOCAGE = 22.0
## @brief Distance ajoutée dans A* pour chaque voiture présente dans une rue.
COUT_VOITURE = 12.0
## @brief Distance à laquelle une voiture qui arrive dans l'anneau empêche d'entrer.
DISTANCE_PLACE = 18.0
## @brief Distance ajoutée dans A* pour chaque voiture qui attend devant le rond-point.
COUT_PLACE = 15.0
## @brief Nombre maximum de voitures en même temps dans le rond-point.
MAX_PLACE = 5

# --- Feux ---

## @brief Durée maximale du feu vert.
DUREE_VERT = 7.0
## @brief Durée minimale du feu vert, même s'il n'y a plus personne.
DUREE_VERT_MIN = 3.0
## @brief Distance avant la ligne d'arrêt à laquelle un feu voit une voiture.
DISTANCE_CAPTEUR = 14.0
## @brief Durée du feu orange.
DUREE_ORANGE = 1.8
## @brief Durée pendant laquelle tout le carrefour est au rouge, pour le vider.
DUREE_ROUGE_COMMUN = 1.4

# --- Piétons ---

## @brief Nombre de piétons.
NB_PIETONS = 46
## @brief Vitesse d'un piéton sur le trottoir.
VITESSE_PIETON = 1.7
## @brief Vitesse d'un piéton qui traverse.
VITESSE_TRAVERSEE = 2.6
## @brief Distance minimale entre un piéton qui attend et le milieu d'une autre rue.
MARGE_PIETON = 4.0

# --- Priorités ---

## @brief À cette distance du feu, une voiture est la première de sa file.
DISTANCE_PREMIERE = 4.0
## @brief Pour tourner à gauche, distance à laquelle on laisse passer la voiture d'en face.
DISTANCE_EN_FACE = 16.0
## @brief Une voiture qui attend depuis 5 secondes de plus que l'autre passe avant elle.
ATTENTE_CARREFOUR = 5.0
## @brief La même chose au rond-point.
ATTENTE_PLACE = 8.0
## @brief Distance entre le début d'une rue et l'endroit où on s'arrête pour un piéton.
RETRAIT_PASSAGE = 1.4
## @brief Distance entre le milieu d'une voiture et ses roues.
DEMI_ESSIEUX = 1.3

# --- Traversée des piétons ---

## @brief Distance entre un carrefour et ses passages piétons.
PASSAGE_CARREFOUR = 7.2
## @brief Distance entre le centre de la place et ses passages piétons.
PASSAGE_PLACE = 14.0
## @brief Une voiture sortie depuis moins de 7 mètres est encore trop près du passage.
MARGE_SORTIE = 7.0
## @brief La même chose pour une voiture qui commence à tourner.
MARGE_VIRAGE = 5.5
## @brief Au rond-point, distance à laquelle une voiture qui arrive empêche de traverser.
MARGE_ENTREE = 14.0
## @brief Au rond-point, on laisse passer une voiture qui attend depuis ce temps.
PATIENCE = 4.0

# --- Souris ---

## @brief Distance maximale en pixels entre le clic et le milieu d'une voiture.
RAYON_CLIC = 26

# --- Bateaux ---

## @brief Nombre de bateaux dans chaque sens.
NB_BATEAUX = 3
## @brief Vitesse des bateaux dans chaque sens.
VITESSES_BATEAUX = {1: 2.2, -1: 1.8}
## @brief Distance entre le milieu de la rivière et le trajet des bateaux.
DECALAGE_BATEAU = 3.5
## @brief Hauteur de l'eau par rapport au sol.
HAUTEUR_EAU = -1.35

# --- Jour et nuit ---

## @brief Durée d'une journée complète.
DUREE_JOURNEE = 160.0
## @brief Heure au lancement.
HEURE_DEPART = 10.0
## @brief Heures entre lesquelles le jour se lève.
HEURES_LEVER = (5.0, 7.5)
## @brief Heures entre lesquelles la nuit tombe.
HEURES_COUCHER = (18.5, 21.0)
## @brief Nombre d'étapes entre le jour et la nuit.
ETAPES_NUIT = 60
## @brief Couleur des phares.
COULEUR_PHARES = (150, 130, 88)

# --- Images ---

## @brief Nombre de planches de voitures, une par couleur.
NB_COULEURS = 8
## @brief Nombre de planches de piétons.
NB_TENUES = 6
## @brief Nombre de planches de bateaux.
NB_COQUES = 4
## @brief Couleur des vagues derrière les bateaux.
COULEUR_SILLAGE = (196, 232, 232)
## @brief Nombre d'angles dessinés pour une voiture ou un bateau.
NB_ANGLES = 72
## @brief Nombre de niveaux d'ombre pour les voitures.
NIVEAUX_OMBRE = 5
## @brief Part de lumière qui reste à l'ombre le jour, pour le rouge, le vert et le bleu.
COULEUR_OMBRE = (0.48, 0.54, 0.7)
## @brief Part de lumière qui reste la nuit loin des lampadaires.
COULEUR_NUIT = (0.24, 0.28, 0.46)
## @brief Part de lumière qui reste la nuit sous un lampadaire.
COULEUR_LAMPADAIRE = (0.92, 0.76, 0.62)
## @brief Couleur des aiguilles de l'horloge.
COULEUR_AIGUILLES = (38, 56, 58)
## @brief Couleur du feu selon son état.
COULEURS_FEU = {"vert": (84, 236, 132), "orange": (255, 184, 56), "rouge": (255, 78, 66)}
## @brief Couleur du chemin de chaque voiture, dans l'ordre des planches de voitures.
COULEURS_CHEMINS = [(240, 92, 70), (250, 200, 80), (70, 190, 200), (255, 255, 255),
                    (110, 150, 235), (250, 170, 140), (180, 225, 205), (60, 70, 90)]
## @brief Couleur du bord du chemin de la voiture choisie.
COULEUR_BORD_CHEMIN = (255, 250, 235)


# --- Géométrie ---

##
# @brief Calcule la distance parcourue à chaque point d'une ligne.
# @param points Liste de points (x, y).
# @return Une liste qui commence à 0 et finit à la longueur de la ligne.
def calculer_distances(points):
    """Additionne les longueurs des morceaux."""
    distances = [0.0]
    for a, b in zip(points, points[1:]):
        distances.append(distances[-1] + math.dist(a, b))
    return distances


##
# @brief Donne le point et la direction à une certaine distance du début d'une ligne.
# @param points Liste de points (x, y).
# @param distances Résultat de calculer_distances.
# @param s Distance depuis le début.
# @return x, y, et la direction (dx, dy) de longueur 1.
def point_sur_ligne(points, distances, s):
    """Trouve un point sur une ligne."""
    i = min(max(bisect.bisect_left(distances, s), 1), len(points) - 1)
    (x1, y1), (x2, y2) = points[i - 1], points[i]
    longueur = max(distances[i] - distances[i - 1], 0.0001)
    t = (s - distances[i - 1]) / longueur
    return x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, (x2 - x1) / longueur, (y2 - y1) / longueur


##
# @brief Prend un morceau de rue et le décale sur le côté.
# @param points Points du milieu de la rue.
# @param debut Distance du début du morceau.
# @param fin Distance de la fin du morceau.
# @param decalage Décalage vers la droite, négatif pour la gauche.
# @return La liste des points du morceau.
def decaler_ligne(points, debut, fin, decalage):
    """Donne une ligne parallèle à la rue."""
    distances = calculer_distances(points)
    n = max(2, int((fin - debut) / 0.8) + 1)
    ligne = []
    for k in range(n):
        x, y, dx, dy = point_sur_ligne(points, distances, debut + (fin - debut) * k / (n - 1))
        ligne.append((x - dy * decalage, y + dx * decalage))
    return ligne


##
# @brief Relie deux voies avec une courbe de Bézier.
# @param depart Point et direction de départ (x, y, dx, dy).
# @param arrivee Point et direction d'arrivée (x, y, dx, dy).
# @return La liste des points de la courbe.
def courbe_bezier(depart, arrivee):
    """Fait un virage arrondi entre deux voies."""
    x1, y1, dx1, dy1 = depart
    x4, y4, dx4, dy4 = arrivee
    force = 0.42 * math.dist((x1, y1), (x4, y4))
    x2, y2 = x1 + dx1 * force, y1 + dy1 * force
    x3, y3 = x4 - dx4 * force, y4 - dy4 * force
    points = []
    for k in range(25):
        t = k / 24
        a, b, c, d = (1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t ** 2 * (1 - t), t ** 3
        points.append((a * x1 + b * x2 + c * x3 + d * x4, a * y1 + b * y2 + c * y3 + d * y4))
    return points


# --- Construction de la ville ---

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


# --- Feux ---

##
# @brief Crée un feu par carrefour.
# @param branches Dictionnaire des branches.
# @return Un dictionnaire {numéro du carrefour: feu}.
# @details La rue qui traverse le carrefour est l'axe principal. Les autres rues sont l'axe secondaire.
#          Les feux commencent avec un décalage pour ne pas changer tous en même temps.
def initialiser_feux(branches):
    """Crée les feux."""
    feux = {}
    for numero, liste in branches.items():
        if numero == "place":
            continue
        rues = [b["rue"] for b in liste]
        principale = next(r for r in (0, 2, 7, 8) if r in rues)
        feux[numero] = {
            "principale": principale,
            "axe": "principal" if numero % 2 == 0 else "secondaire",
            "etat": "vert",
            "temps": (numero * 1.7) % DUREE_VERT
        }
    return feux


##
# @brief Cherche les axes où des voitures arrivent à un carrefour.
# @param numero Numéro du carrefour.
# @param ville Dictionnaire de la simulation.
# @return Un ensemble qui contient "principal", "secondaire", les deux ou rien.
def axes_demandes(numero, ville):
    """Indique quels axes ont des voitures près du feu."""
    axes = set()
    for n in ville["arrivees"][numero]:
        voie = ville["voies"][n]
        if any(voie["longueur"] - a["s"] < DISTANCE_CAPTEUR for a in ville["occupation"].get(n, [])):
            rue = ville["troncons"][voie["troncon"]]["rue"]
            axes.add("principal" if rue == ville["feux"][numero]["principale"] else "secondaire")
    return axes


##
# @brief Vérifie si une voiture qui sort du rond-point attend à un feu rouge.
# @param numero Numéro du carrefour.
# @param ville Dictionnaire de la simulation.
# @return True s'il faut lui donner le vert plus tôt.
# @details Les rues autour de la place sont courtes. Si elles restent pleines,
#          plus personne ne peut entrer dans le rond-point.
def place_a_vider(numero, ville):
    """Repère les rues à vider autour de la place."""
    for n in ville["arrivees"][numero]:
        troncon = ville["troncons"][ville["voies"][n]["troncon"]]
        if "place" in troncon["noeuds"] and couleur_feu(ville["feux"][numero], troncon["rue"]) == "rouge" \
                and any(a["vitesse"] == 0 for a in ville["occupation"].get(n, [])):
            return True
    return False


##
# @brief Fait avancer le cycle de tous les feux.
# @param ville Dictionnaire de la simulation.
# @param dt Temps écoulé depuis la dernière image.
# @details Vert, puis orange, puis tout le monde au rouge, puis c'est au tour de l'autre axe.
#          Le vert s'arrête plus tôt si plus personne n'arrive sur cet axe et qu'on attend sur l'autre,
#          ou s'il faut vider une rue qui sort de la place.
def mettre_a_jour_feux(ville, dt):
    """Change l'état des feux avec le temps et les voitures."""
    durees = {"vert": DUREE_VERT, "orange": DUREE_ORANGE, "rouge": DUREE_ROUGE_COMMUN}
    for numero, feu in ville["feux"].items():
        feu["temps"] += dt
        if feu["temps"] < durees[feu["etat"]]:
            if feu["etat"] != "vert" or feu["temps"] < DUREE_VERT_MIN:
                continue
            axes = axes_demandes(numero, ville)
            if (not axes or feu["axe"] in axes) and not place_a_vider(numero, ville):
                continue
        feu["temps"] = 0.0
        if feu["etat"] == "vert":
            feu["etat"] = "orange"
        elif feu["etat"] == "orange":
            feu["etat"] = "rouge"
        else:
            feu["etat"] = "vert"
            feu["axe"] = "secondaire" if feu["axe"] == "principal" else "principal"


##
# @brief Donne la couleur du feu pour une rue.
# @param feu Le feu du carrefour.
# @param rue Numéro de la rue.
# @return "vert", "orange" ou "rouge".
def couleur_feu(feu, rue):
    """Retourne l'état du feu vu par les voitures de cette rue."""
    axe = "principal" if rue == feu["principale"] else "secondaire"
    return feu["etat"] if feu["axe"] == axe else "rouge"


# --- Recherche de chemin ---

##
# @brief Trouve le chemin le moins coûteux entre deux voies avec A*.
# @param ville Dictionnaire de la simulation.
# @param depart Numéro de la voie de départ.
# @param arrivee Numéro de la voie d'arrivée.
# @param a_eviter Numéro d'une rue à ne pas prendre, ou None.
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


# --- Voitures ---

##
# @brief Choisit une rue qui sort de la ville comme destination.
# @param v La voiture.
# @param ville Dictionnaire de la simulation.
# @param depart Voie à partir de laquelle on cherche.
# @param a_eviter Numéro d'une rue à ne pas prendre, ou None.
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
# @param a_eviter Numéro d'une rue à ne pas prendre, ou None.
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


# --- Rues fermées ---

##
# @brief Vérifie que toutes les voitures peuvent encore sortir de la ville.
# @param ville Dictionnaire de la simulation.
# @return True s'il y a un chemin vers une sortie depuis chaque rue.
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
# @details Les voitures déjà dedans peuvent sortir, mais aucune autre n'entre. Celles qui voulaient
#          passer par là recalculent leur chemin. On refuse si une partie de la ville n'a plus de sortie.
def fermer_rue(troncon, ville):
    """Ferme une rue à la circulation."""
    if troncon["ferme"]:
        return False
    troncon["ferme"] = True
    if not ville_accessible(ville):
        troncon["ferme"] = False
        print("Fermeture refusée : des voitures ne pourraient plus sortir.")
        return False
    for v in ville["voitures"]:
        a_venir = [n for n in v["chemin"] if not v["engage"] or n != v["engage"]["sortie"]]
        if any(n in troncon["voies"] for n in a_venir):
            recalculer_chemin(v, ville)
    return True


# --- Piétons ---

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


# --- Bateaux ---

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


# --- Jour et nuit ---

##
# @brief Calcule s'il fait jour ou nuit.
# @param heure Heure entre 0 et 24.
# @return 0 en plein jour, 1 en pleine nuit, entre les deux au lever et au coucher du soleil.
def niveau_nuit(heure):
    """Donne le niveau de nuit selon l'heure."""
    lever = (heure - HEURES_LEVER[0]) / (HEURES_LEVER[1] - HEURES_LEVER[0])
    coucher = (heure - HEURES_COUCHER[0]) / (HEURES_COUCHER[1] - HEURES_COUCHER[0])
    t = 1 - lever if heure < 12 else coucher
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


# --- Dessin ---

##
# @brief Convertit une position de la ville en pixels.
# @param x Position vers la droite.
# @param y Position vers le bas.
# @param hauteur Hauteur au-dessus du sol.
# @param ville Dictionnaire de la simulation.
# @return La position à l'écran.
# @details La ville est vue de biais, donc les distances vers le bas sont multipliées par sin(angle)
#          et les hauteurs par cos(angle).
def position_ecran(x, y, hauteur, ville):
    """Passe des mètres aux pixels."""
    camera = ville["plan"]["camera"]
    echelle, angle = HAUTEUR / camera["hauteur"], math.radians(camera["angle"])
    return (LARGEUR / 2 + (x - camera["x"]) * echelle,
            HAUTEUR / 2 + ((y - camera["z"]) * math.sin(angle) - hauteur * math.cos(angle)) * echelle)


##
# @brief Convertit une position à l'écran en position dans la ville, au niveau du sol.
# @param position Position en pixels.
# @param ville Dictionnaire de la simulation.
# @return x et y dans la ville.
def position_ville(position, ville):
    """Passe des pixels aux mètres."""
    camera = ville["plan"]["camera"]
    echelle, angle = HAUTEUR / camera["hauteur"], math.radians(camera["angle"])
    return (camera["x"] + (position[0] - LARGEUR / 2) / echelle,
            camera["z"] + (position[1] - HAUTEUR / 2) / echelle / math.sin(angle))


##
# @brief Découpe une planche en petites images.
# @param nom Nom du fichier sans l'extension.
# @param colonnes Nombre de colonnes.
# @param lignes Nombre de lignes.
# @return La liste des images.
def decouper_planche(nom, colonnes, lignes):
    """Charge une planche et la découpe."""
    planche = pygame.image.load(os.path.join(DOSSIER_IMAGES, nom + ".png")).convert_alpha()
    l, h = planche.get_width() // colonnes, planche.get_height() // lignes
    return [planche.subsurface((c * l, i * h, l, h)) for i in range(lignes) for c in range(colonnes)]


##
# @brief Crée la lumière des phares sur la route, une image par angle.
# @param ville Dictionnaire de la simulation.
# @return Une liste (image, décalage par rapport au centre de la voiture).
# @details La lumière est calculée point par point sur une petite image, puis agrandie pour être plus douce.
#          Elle s'élargit et s'affaiblit avec la distance. Les images sont faites pour être additionnées au décor.
def creer_phares(ville):
    """Prépare les phares."""
    camera = ville["plan"]["camera"]
    echelle, pente = HAUTEUR / camera["hauteur"], math.sin(math.radians(camera["angle"]))
    phares = []
    for n in range(NB_ANGLES):
        a = 2 * math.pi * n / NB_ANGLES
        dx, dy = math.cos(a), math.sin(a)
        petite = pygame.Surface((72, 60))
        for px in range(72):
            for py in range(60):
                x, y = (px - 35.5) * 4 / echelle, (py - 29.5) * 4 / echelle / pente
                avant, cote = x * dx + y * dy, y * dx - x * dy
                if 2.0 < avant < 11.0 and abs(cote) < 5:
                    force = min(1.0, (avant - 2.0) * 1.5) * (1 - (avant - 2.0) / 9) ** 1.4
                    force *= math.exp(-(cote / (0.9 + 0.2 * avant)) ** 2)
                    petite.set_at((px, py), [int(c * force) for c in COULEUR_PHARES])
        grande = pygame.transform.smoothscale(petite, (288, 240)).convert()
        grande.set_colorkey((0, 0, 0))
        zone = grande.get_bounding_rect()
        phares.append((grande.subsurface(zone), (zone.centerx - 144, zone.centery - 120)))
    return phares


##
# @brief Crée les lampes allumées des voitures, une image par angle.
# @param ville Dictionnaire de la simulation.
# @return La liste des images.
# @details Deux lampes blanches devant et deux lampes rouges derrière.
def creer_lampes(ville):
    """Prépare les lampes des voitures."""
    centre = position_ecran(0, 0, 0, ville)
    lampes = []
    for n in range(NB_ANGLES):
        a = 2 * math.pi * n / NB_ANGLES
        dx, dy = math.cos(a), math.sin(a)
        image = pygame.Surface((88, 73)).convert()
        for avant, couleur in ((2.25, (255, 236, 190)), (-2.3, (255, 40, 30))):
            for cote in (-0.68, 0.68):
                x, y = position_ecran(dx * avant - dy * cote, dy * avant + dx * cote, 0.75, ville)
                lampe = pygame.Surface((14, 14))
                for rayon in range(7, 0, -1):
                    force = (1 - (rayon - 1) / 7) ** 1.8
                    pygame.draw.circle(lampe, [int(c * force) for c in couleur], (7, 7), rayon)
                image.blit(lampe, (x - centre[0] + 37, y - centre[1] + 29.5), special_flags=pygame.BLEND_RGB_ADD)
        lampes.append(image)
    return lampes


##
# @brief Multiplie une image par une couleur.
# @param image L'image à changer.
# @param couleur La couleur, blanc ne change rien et noir rend tout noir.
# @param images Dictionnaire d'images.
# @details On passe par une image unie, car blit est beaucoup plus rapide que fill pour multiplier.
def teinter(image, couleur, images):
    """Change la couleur d'une image."""
    zone = image.get_rect()
    images["couleur_unie"].fill(couleur, zone)
    image.blit(images["couleur_unie"], (0, 0), zone, special_flags=pygame.BLEND_RGB_MULT)


##
# @brief Mélange le décor de jour et le décor de nuit.
# @param images Dictionnaire d'images.
# @param nuit Niveau de nuit entre 0 et 1.
# @details Le mélange est refait seulement quand on change d'étape, sinon ce serait trop lent.
#          Le travail est partagé sur trois images de suite pour ne pas ralentir : le fond, les objets,
#          puis ce qui bouge. On ajoute une teinte orange au lever et au coucher du soleil.
def mettre_a_jour_decor(images, nuit):
    """Prépare le décor pour l'heure actuelle."""
    if images["reste"] == 0:
        etape = round(nuit * ETAPES_NUIT)
        if etape == images["etape"]:
            return
        images["etape"], images["reste"] = etape, 3
    nuit = images["etape"] / ETAPES_NUIT
    couchant = 4 * nuit * (1 - nuit)
    teinte = (1.0, 1 - 0.14 * couchant, 1 - 0.3 * couchant)
    couleur, part = [int(255 * t) for t in teinte], int(255 * nuit)

    if images["reste"] == 3:
        images["fond"].blit(images["ville_jour"], (0, 0))
        images["ville_nuit"].set_alpha(part)
        images["fond"].blit(images["ville_nuit"], (0, 0))
        teinter(images["fond"], couleur, images)
    elif images["reste"] == 2:
        planche = images["planche_objets"]
        planche.fill((0, 0, 0, 0))
        planche.blit(images["objets_jour"], (0, 0), special_flags=pygame.BLEND_RGBA_ADD)
        teinter(planche, (255 - part, 255 - part, 255 - part), images)
        sombre = images["objets_nuit"].copy()
        teinter(sombre, (part, part, part), images)
        planche.blit(sombre, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
        teinter(planche, couleur, images)
    else:
        images["nuit"], images["teinte"] = nuit, teinte
        images["a_l_ombre"].clear()
    images["reste"] -= 1


##
# @brief Donne une lumière plus ou moins forte selon la nuit.
# @param images Dictionnaire d'images.
# @param nom "phares" ou "lampes".
# @param angle Numéro de l'angle.
# @param image L'image de la lumière en pleine nuit.
# @return L'image à additionner au décor.
def image_lumiere(images, nom, angle, image):
    """Règle la force d'une lumière."""
    cle = (nom, angle)
    if cle not in images["a_l_ombre"]:
        force = int(255 * min(1.0, max(0.0, (images["nuit"] - 0.3) / 0.5)))
        copie = image.copy()
        teinter(copie, (force, force, force), images)
        images["a_l_ombre"][cle] = copie
    return images["a_l_ombre"][cle]


##
# @brief Crée une lumière ronde qui s'efface vers le bord.
# @param rayon Rayon en pixels.
# @param couleur Couleur au centre.
# @return Une image à additionner au décor.
def creer_lueur(rayon, couleur):
    """Prépare une petite lumière."""
    image = pygame.Surface((2 * rayon, 2 * rayon)).convert()
    for k in range(rayon, 0, -1):
        force = (1 - k / (rayon + 1)) ** 1.6
        pygame.draw.circle(image, [int(c * force) for c in couleur], (rayon, rayon), k)
    return image


##
# @brief Charge toutes les images.
# @param ville Dictionnaire de la simulation.
# @return Un dictionnaire d'images.
# @details Les objets sont les arbres, les lampadaires et les immeubles. Ils sont déjà sur le décor,
#          mais on les redessine par-dessus les voitures qui passent derrière.
#          Leurs images sont des morceaux de planche_objets, donc quand la planche change, ils changent aussi.
def charger_images(ville):
    """Charge le décor, les voitures, les piétons et les objets."""
    def charger(nom):
        return pygame.image.load(os.path.join(DOSSIER_IMAGES, nom + ".png"))

    planche = charger("objets").convert_alpha()
    objets = []
    for objet in ville["plan"]["objets"]:
        image = planche.subsurface(objet["zone"])
        objets.append(dict(objet, image=image, rect=image.get_rect(topleft=objet["ecran"])))
    halos = {}
    for etat, couleur in COULEURS_FEU.items():
        halo = pygame.Surface((28, 28), pygame.SRCALPHA)
        for rayon in range(13, 4, -1):
            pygame.draw.circle(halo, couleur + (int(120 * (1 - rayon / 14) ** 2),), (14, 14), rayon)
        pygame.draw.circle(halo, couleur, (14, 14), 3)
        halos[etat] = halo
    taille = (max(LARGEUR, planche.get_width()), max(HAUTEUR, planche.get_height()))
    return {
        "fond": charger("ville").convert(),
        "ville_jour": charger("ville").convert(),
        "ville_nuit": charger("ville_nuit").convert(),
        "planche_objets": planche,
        "objets_jour": planche.copy(),
        "objets_nuit": charger("objets_nuit").convert_alpha(),
        "ombres": charger("ombres").convert(),
        "lumieres": charger("lumieres").convert(),
        "couleur_unie": pygame.Surface(taille).convert(),
        "etape": 0,
        "reste": 0,
        "nuit": 0.0,
        "teinte": (1.0, 1.0, 1.0),
        "phares": creer_phares(ville),
        "lampes": creer_lampes(ville),
        "voitures": [decouper_planche("voiture%d" % i, 12, 6) for i in range(NB_COULEURS)],
        "pietons": [decouper_planche("pieton%d" % i, 8, 4) for i in range(NB_TENUES)],
        "barrieres": [decouper_planche("barriere", 12, 6)],
        "bateaux": [decouper_planche("bateau%d" % i, 12, 6) for i in range(NB_COQUES)],
        "objets": [o for o in objets if not o.get("pont")],
        "ponts": [o for o in objets if o.get("pont")],
        "halos": halos,
        "lanterne": creer_lueur(22, (153, 120, 72)),
        "a_l_ombre": {}
    }


##
# @brief Donne le numéro de l'image qui correspond à une direction.
# @param dx Direction vers la droite.
# @param dy Direction vers le bas.
# @return Un numéro entre 0 et NB_ANGLES - 1.
def numero_angle(dx, dy):
    """Trouve l'angle dessiné le plus proche."""
    return round(math.degrees(math.atan2(dy, dx)) / 360 * NB_ANGLES) % NB_ANGLES


##
# @brief Donne l'image d'une voiture, d'un bateau ou d'un piéton selon la lumière où il se trouve.
# @param v Ce qu'on dessine.
# @param famille Nom de la liste d'images : "voitures", "bateaux", "pietons" ou "barrieres".
# @param images Dictionnaire d'images.
# @param numero Numéro de l'image dans la planche.
# @param pixel Position au sol en pixels.
# @return L'image à dessiner.
# @details Le jour, on regarde l'ombre des immeubles. La nuit, on regarde la lumière des lampadaires.
#          Le changement est progressif. Les images sont gardées pour ne pas les refaire à chaque fois.
def image_eclairee(v, famille, images, numero, pixel):
    """Choisit l'image plus ou moins sombre."""
    px, py = pixel
    nuit = images["nuit"]
    if 0 <= px < LARGEUR and 0 <= py < HAUTEUR:
        case = (int(px / 4), int(py / 4))
        jour = min(1.0, max(0.0, (images["ombres"].get_at(case)[0] / 255 - 0.45) / 0.45))
        clarte = jour * (1 - nuit) + images["lumieres"].get_at(case)[0] / 255 * nuit
        v["clarte"] += (clarte - v["clarte"]) * 0.2
    niveau = round((1 - v["clarte"]) * (NIVEAUX_OMBRE - 1))
    image = images[famille][v["couleur"]][numero]
    if niveau == 0 and nuit == 0:
        return image
    cle = (famille, v["couleur"], numero, niveau)
    if cle not in images["a_l_ombre"]:
        clarte = 1 - niveau / (NIVEAUX_OMBRE - 1)
        couleur = []
        for i in range(3):
            jour = COULEUR_OMBRE[i] + (1 - COULEUR_OMBRE[i]) * clarte
            noir = COULEUR_NUIT[i] + (COULEUR_LAMPADAIRE[i] - COULEUR_NUIT[i]) * clarte
            couleur.append(int(255 * (jour * (1 - nuit) + noir * nuit) * images["teinte"][i]))
        copie = image.copy()
        teinter(copie, couleur, images)
        images["a_l_ombre"][cle] = copie
    return images["a_l_ombre"][cle]


##
# @brief Dessine les bateaux et leur sillage, puis le pont par-dessus.
# @param fenetre Fenêtre de dessin.
# @param ville Dictionnaire de la simulation.
# @param images Dictionnaire d'images.
# @details Le sillage est fait de deux lignes de vagues qui s'écartent et s'effacent derrière le bateau.
def dessiner_bateaux(fenetre, ville, images):
    """Dessine tout ce qui passe sur l'eau."""
    ecran = fenetre.get_rect()
    force = 150 - 95 * images["nuit"]   # les vagues se voient moins la nuit
    zones = []
    for b in ville["bateaux"]:
        x, y, dx, dy = point_sur_ligne(b["points"], b["distances"], b["s"])
        centre = position_ecran(x, y, HAUTEUR_EAU, ville)
        if not ecran.inflate(400, 400).collidepoint(centre):
            continue
        for cote in (-1, 1):
            vagues = []
            for k in range(12):
                recul = b["s"] - 1.5 - k * 0.9
                if recul < 0:
                    break
                vx, vy, ux, uy = point_sur_ligne(b["points"], b["distances"], recul)
                ecart = cote * (1.15 + k * 0.13)
                vagues.append(position_ecran(vx - uy * ecart, vy + ux * ecart, HAUTEUR_EAU, ville))
            if len(vagues) < 2:
                continue
            xs, ys = [p[0] for p in vagues], [p[1] for p in vagues]
            zone = pygame.Rect(min(xs) - 2, min(ys) - 2, max(xs) - min(xs) + 5, max(ys) - min(ys) + 5)
            eau = pygame.Surface(zone.size, pygame.SRCALPHA)
            for k, (p, q) in enumerate(zip(vagues, vagues[1:])):
                pygame.draw.line(eau, COULEUR_SILLAGE + (int(force * (1 - k / 11)),),
                                 (p[0] - zone.x, p[1] - zone.y), (q[0] - zone.x, q[1] - zone.y), 2)
            fenetre.blit(eau, zone)
            zones.append(zone)
        image = image_eclairee(b, "bateaux", images, numero_angle(dx, dy), centre)
        zones.append(fenetre.blit(image, image.get_rect(center=centre)))
        if images["nuit"] > 0.3:
            cabine = position_ecran(x - dx * 1.2, y - dy * 1.2, HAUTEUR_EAU + 1.2, ville)
            lampe = image_lumiere(images, "lanterne", 0, images["lanterne"])
            zones.append(fenetre.blit(lampe, lampe.get_rect(center=cabine), special_flags=pygame.BLEND_RGB_ADD))

    # Le pont, puis les arbres et les lampadaires du bord
    for objet in images["ponts"] + images["objets"]:
        if objet["rect"].collidelist(zones) != -1:
            fenetre.blit(objet["image"], objet["rect"])


##
# @brief Prépare les voitures, les piétons et les barrières à dessiner.
# @param ville Dictionnaire de la simulation.
# @param images Dictionnaire d'images.
# @return Une liste de dictionnaires, du fond vers l'avant.
# @details La nuit, les phares sont dessinés juste avant leur voiture et les lampes juste après.
def preparer_dessin(ville, images):
    """Trouve l'image et la place de tout ce qui bouge."""
    ecran = pygame.Rect(0, 0, LARGEUR, HAUTEUR)
    liste = []

    def ajouter(x, y, image, ordre=None, decalage=(0, 0), lumiere=False):
        px, py = position_ecran(x, y, 0.2, ville)
        rect = image.get_rect(center=(px + decalage[0], py + decalage[1]))
        if rect.colliderect(ecran):
            liste.append({"x": x, "y": y, "ordre": y if ordre is None else ordre, "image": image, "rect": rect,
                          "mode": pygame.BLEND_RGB_ADD if lumiere else 0})

    for v in ville["voitures"]:
        x, y, dx, dy = position_voiture(v, ville["voies"])
        angle = numero_angle(dx, dy)
        if images["nuit"] > 0.3:
            phare, decalage = images["phares"][angle]
            devant = (x + dx * 5, y + dy * 5)
            ici, la = position_ecran(x, y, 0, ville), position_ecran(*devant, 0.2, ville)
            ajouter(*devant, image_lumiere(images, "phares", angle, phare), y - 0.01,
                    (ici[0] - la[0] + decalage[0], ici[1] - la[1] + decalage[1]), True)
            ajouter(x, y, image_lumiere(images, "lampes", angle, images["lampes"][angle]), y + 0.01, (0, 0), True)
        ajouter(x, y, image_eclairee(v, "voitures", images, angle, position_ecran(x, y, 0, ville)))
    for p in ville["pietons"]:
        x, y, dx, dy = position_pieton(p)
        angle = round(math.degrees(math.atan2(dy, dx)) / 45) % 8
        pose = int(p["pas"]) % 4 if p["etat"] != "attend" else 0
        ajouter(x, y, image_eclairee(p, "pietons", images, pose * 8 + angle, position_ecran(x, y, 0, ville)))
    for troncon in ville["troncons"]:
        if troncon["ferme"]:
            occupee = any(ville["occupation"].get(n) for n in troncon["voies"])
            rue = ville["plan"]["rues"][troncon["rue"]]
            debut, fin = limites_trottoir(troncon)
            for s in (debut + 3.2, fin - 3.2):
                x, y, dx, dy = point_sur_ligne(rue, ville["distances"][troncon["rue"]], s)
                barriere = {"couleur": 0, "clarte": 1.0}
                image = image_eclairee(barriere, "barrieres", images, numero_angle(dx, dy), (-1, -1))
                if occupee:
                    image = image.copy()
                    image.set_alpha(110)
                ajouter(x, y, image)
    liste.sort(key=lambda element: element["ordre"])
    return liste


##
# @brief Dessine ce qui bouge, avec les objets du décor qui passent devant.
# @param fenetre Fenêtre de dessin.
# @param ville Dictionnaire de la simulation.
# @param images Dictionnaire d'images.
# @details On dessine du fond vers l'avant. Un objet du décor est redessiné juste après la dernière
#          voiture ou le dernier piéton qui passe derrière lui.
def dessiner_mobiles(fenetre, ville, images):
    """Dessine les voitures, les piétons et les barrières."""
    liste = preparer_dessin(ville, images)
    rects = [element["rect"] for element in liste]
    apres = {}
    for objet in images["objets"]:
        derriere = []
        for i in objet["rect"].collidelistall(rects):
            ecart = min(max(liste[i]["x"] - objet["x"], -objet["demi"]), objet["demi"])
            if liste[i]["y"] < objet["z"] + ecart * objet["pente"]:
                derriere.append(i)
        if derriere:
            apres.setdefault(max(derriere), []).append(objet)
    for i, element in enumerate(liste):
        fenetre.blit(element["image"], element["rect"], special_flags=element["mode"])
        for objet in sorted(apres.get(i, []), key=lambda o: o["z"]):
            fenetre.blit(objet["image"], objet["rect"])


##
# @brief Allume les feux.
# @param fenetre Fenêtre de dessin.
# @param ville Dictionnaire de la simulation.
# @param images Dictionnaire d'images.
def dessiner_feux(fenetre, ville, images):
    """Dessine la lampe allumée de chaque feu."""
    hauteurs = {"rouge": 3.8, "orange": 3.3, "vert": 2.8}
    for f in ville["plan"]["feux"]:
        etat = couleur_feu(ville["feux"][f["carrefour"]], f["rue"])
        halo = images["halos"][etat]
        fenetre.blit(halo, halo.get_rect(center=position_ecran(f["x"], f["z"] + 0.3, hauteurs[etat], ville)))


##
# @brief Donne le reste du chemin d'une voiture à l'écran.
# @param v La voiture.
# @param ville Dictionnaire de la simulation.
# @return La liste des points en pixels, de la voiture jusqu'à sa sortie.
def points_chemin(v, ville):
    """Transforme le chemin en ligne à dessiner."""
    voie = ville["voies"][v["voie"]]
    points = [point_sur_ligne(voie["points"], voie["distances"], v["s"])[:2]]
    points += [p for p, d in zip(voie["points"], voie["distances"]) if d > v["s"]]
    for n in v["chemin"]:
        points += ville["voies"][n]["points"]
    return [position_ecran(x, y, 0, ville) for x, y in points]


##
# @brief Affiche le chemin de la voiture choisie.
# @param fenetre Fenêtre de dessin.
# @param ville Dictionnaire de la simulation.
# @details On dessine des ronds très proches au lieu d'une ligne, pour que les virages restent lisses.
#          Le bord clair permet de voir le chemin même quand la voiture est sombre.
def dessiner_chemin(fenetre, ville):
    """Dessine le chemin sur la route."""
    pixels = points_chemin(ville["choisie"], ville)
    distances = calculer_distances(pixels)
    ecran = fenetre.get_rect().inflate(20, 20)
    if len(pixels) < 2:
        return
    ronds = [point_sur_ligne(pixels, distances, s)[:2] for s in range(0, int(distances[-1]), 2)]
    ronds = [p for p in ronds if ecran.collidepoint(p)]
    for couleur, rayon in ((COULEUR_BORD_CHEMIN, 4), (COULEURS_CHEMINS[ville["choisie"]["couleur"]], 3)):
        for p in ronds:
            pygame.draw.circle(fenetre, couleur, p, rayon)


# --- Simulation ---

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
    ville["heure"] = (ville["heure"] + dt * 24 / DUREE_JOURNEE) % 24


##
# @brief Donne la place d'un point du cadran à l'écran.
# @param ville Dictionnaire de la simulation.
# @param tour Direction depuis le centre, entre 0 et 1. 0 est en haut et 0.25 à droite.
# @param longueur Distance au centre en mètres.
# @return La position en pixels.
# @details Le cadran est penché, donc un cercle devient un peu plat à l'écran.
def point_cadran(ville, tour, longueur):
    """Place un point sur le cadran."""
    horloge = ville["plan"]["horloge"]
    droite = math.sin(2 * math.pi * tour) * longueur
    haut = math.cos(2 * math.pi * tour) * longueur
    return position_ecran(horloge["x"] + droite, horloge["z"] - haut * math.sin(horloge["pente"]),
                          horloge["hauteur"] + haut * math.cos(horloge["pente"]), ville)


##
# @brief Dessine les aiguilles de l'horloge de la place.
# @param fenetre Fenêtre de dessin.
# @param ville Dictionnaire de la simulation.
# @details Elles montrent l'heure de la ville. On les dessine quatre fois plus grandes puis on les réduit.
def dessiner_horloge(fenetre, ville):
    """Dessine les aiguilles."""
    cx, cy = point_cadran(ville, 0, 0)
    zone = pygame.Rect(0, 0, 40, 40)
    zone.center = (cx, cy)
    grande = pygame.Surface((160, 160), pygame.SRCALPHA)
    grande.fill(COULEUR_AIGUILLES + (0,))
    heure = ville["heure"]
    for tour, longueur, epaisseur in ((heure / 12, 0.72, 0.13), (heure, 1.1, 0.08)):
        coins = []
        for depart, cote in ((-0.2, -1), (longueur, -0.5), (longueur, 0.5), (-0.2, 1)):
            x, y = point_cadran(ville, tour, depart)
            x2, y2 = point_cadran(ville, tour + 0.25, epaisseur * cote)
            coins.append(((x + x2 - cx - zone.x) * 4, (y + y2 - cy - zone.y) * 4))
        pygame.draw.polygon(grande, COULEUR_AIGUILLES + (255,), coins)
    pygame.draw.circle(grande, COULEUR_AIGUILLES + (255,), ((cx - zone.x) * 4, (cy - zone.y) * 4), 8)
    fenetre.blit(pygame.transform.smoothscale(grande, zone.size), zone)


##
# @brief Dessine une image complète.
# @param fenetre Fenêtre de dessin.
# @param ville Dictionnaire de la simulation.
# @param images Dictionnaire d'images.
def dessiner(fenetre, ville, images):
    """Dessine le décor, puis ce qui bouge, les feux et l'horloge."""
    mettre_a_jour_decor(images, niveau_nuit(ville["heure"]))
    fenetre.blit(images["fond"], (0, 0))
    dessiner_bateaux(fenetre, ville, images)
    if ville["choisie"]:
        dessiner_chemin(fenetre, ville)
    dessiner_mobiles(fenetre, ville, images)
    dessiner_feux(fenetre, ville, images)
    dessiner_horloge(fenetre, ville)


##
# @brief Fonction principale.
# @details Clic gauche sur une voiture pour voir son chemin, clic gauche sur une rue pour la fermer,
#          clic droit pour la rouvrir, Échap pour quitter.
def lancer_simulation():
    """Boucle principale."""
    pygame.init()
    fenetre = pygame.display.set_mode((LARGEUR, HAUTEUR), pygame.SCALED)
    pygame.display.set_caption("Simulation de Trafic Urbain")
    clock = pygame.time.Clock()
    ville = creer_ville()
    images = charger_images(ville)

    running = True
    while running:
        dt = min(clock.tick(FPS) / 1000.0, 0.05)  # limité pour éviter un grand saut si la fenêtre se bloque
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                running = False
            elif event.type == pygame.MOUSEBUTTONDOWN:
                gerer_clic(event.pos, event.button, ville)

        mettre_a_jour(ville, dt)
        dessiner(fenetre, ville, images)
        pygame.display.flip()
    pygame.quit()


if __name__ == "__main__":
    lancer_simulation()
