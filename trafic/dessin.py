##
# @file dessin.py
# @brief Dessine la ville et tout ce qui bouge.
# @author Sokhna Oumou DIOUF

import math

import pygame

from trafic.constantes import (
    COULEURS_CHEMINS, COULEUR_AIGUILLES, COULEUR_BORD_CHEMIN, COULEUR_REFUS, COULEUR_SILLAGE, DECALAGE_VOIE,
    DUREE_REFUS, HAUTEUR, HAUTEUR_EAU, HEURES_COUCHER, HEURES_LEVER, LARGEUR
)
from trafic.feux import couleur_feu
from trafic.geometrie import calculer_distances, decaler_ligne, point_sur_ligne, position_ecran
from trafic.images import image_eclairee, image_lumiere, mettre_a_jour_decor, numero_angle
from trafic.pietons import limites_trottoir, position_pieton
from trafic.voitures import position_voiture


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


##
# @brief Fait clignoter en rouge une rue qu'on ne peut pas fermer.
# @param fenetre La fenêtre.
# @param ville Dictionnaire de la simulation.
# @param images Dictionnaire d'images.
# @details La rue clignote deux fois. Les arbres et les immeubles qui passent devant sont redessinés.
def dessiner_refus(fenetre, ville, images):
    """Colorie la rue refusée."""
    troncon = ville["refusee"]
    points = ville["plan"]["rues"][troncon["rue"]]
    debut, fin = limites_trottoir(troncon)
    bords = [decaler_ligne(points, debut + 2, fin - 2, cote * 2 * DECALAGE_VOIE) for cote in (-1, 1)]
    contour = [position_ecran(x, y, 0, ville) for x, y in bords[0] + bords[1][::-1]]
    force = math.sin(2 * math.pi * ville["temps_refus"] / DUREE_REFUS) ** 2
    calque = pygame.Surface((LARGEUR, HAUTEUR), pygame.SRCALPHA)
    zone = pygame.draw.polygon(calque, COULEUR_REFUS + (int(150 * force),), contour)
    fenetre.blit(calque, zone, zone)
    for objet in images["objets"]:
        if objet["rect"].colliderect(zone):
            fenetre.blit(objet["image"], objet["rect"])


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
    if ville["temps_refus"] > 0:
        dessiner_refus(fenetre, ville, images)
    if ville["choisie"]:
        dessiner_chemin(fenetre, ville)
    dessiner_mobiles(fenetre, ville, images)
    dessiner_feux(fenetre, ville, images)
    dessiner_horloge(fenetre, ville)
