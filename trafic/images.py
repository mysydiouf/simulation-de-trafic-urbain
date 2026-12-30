##
# @file images.py
# @brief Charge les images et change leur lumière.
# @author Sokhna Oumou DIOUF

import math
import os

import pygame

from trafic.constantes import (
    COULEURS_FEU, COULEUR_LAMPADAIRE, COULEUR_NUIT, COULEUR_OMBRE, COULEUR_PHARES, DOSSIER_IMAGES,
    ETAPES_NUIT, HAUTEUR, LARGEUR, NB_ANGLES, NB_COQUES, NB_COULEURS, NB_TENUES, NIVEAUX_OMBRE
)
from trafic.geometrie import position_ecran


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
