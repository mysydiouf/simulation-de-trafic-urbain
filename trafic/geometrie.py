##
# @file geometrie.py
# @brief Calculs sur les lignes, et passage entre la ville et l'écran.
# @author Sokhna Oumou DIOUF

import bisect
import math

from trafic.constantes import HAUTEUR, LARGEUR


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
