##
# @file preparer_images.py
# @brief Prépare les images calculées par Godot pour la simulation Pygame.
# @details Godot écrit de grandes images dans le dossier brut. Ici on les réduit, on ajoute
#          les ombres aux voitures et on découpe les objets qui peuvent cacher une voiture.
#          Ce programme sert seulement si on change le décor. Il a besoin de numpy.
# @author Sokhna Oumou DIOUF
# @date Avril 2025

import json
import os

import numpy as np
import pygame

## @brief Dossier de ce fichier.
ICI = os.path.dirname(os.path.abspath(__file__))
## @brief Images calculées par Godot.
BRUT = os.path.join(ICI, "brut")
## @brief Images utilisées par la simulation.
SORTIE = os.path.join(ICI, "..", "images")
## @brief Taille de la fenêtre de la simulation.
TAILLE = (1280, 800)
## @brief Couleur des ombres sous les voitures et les piétons.
COULEUR_OMBRE = (26, 32, 58)


##
# @brief Charge une image du dossier brut.
# @param nom Nom du fichier sans l'extension.
# @return Un tableau numpy (hauteur, largeur, 4) avec des valeurs entre 0 et 1.
def lire(nom):
    """Lit une image en tableau numpy."""
    image = pygame.image.load(os.path.join(BRUT, nom + ".png"))
    octets = pygame.image.tobytes(image, "RGBA")
    return np.frombuffer(octets, np.uint8).reshape(image.get_height(), image.get_width(), 4) / 255.0


##
# @brief Enregistre un tableau numpy en image.
# @param tableau Valeurs entre 0 et 1.
# @param nom Nom du fichier sans l'extension.
# @param taille Taille finale (largeur, hauteur).
def ecrire(tableau, nom, taille):
    """Réduit et enregistre une image."""
    octets = (np.clip(tableau, 0, 1) * 255 + 0.5).astype(np.uint8)
    hauteur, largeur = octets.shape[:2]
    if octets.shape[2] == 3:
        image = pygame.image.frombuffer(octets.tobytes(), (largeur, hauteur), "RGB")
    else:
        image = pygame.image.frombuffer(octets.tobytes(), (largeur, hauteur), "RGBA")
    pygame.image.save(pygame.transform.smoothscale(image, taille), os.path.join(SORTIE, nom + ".png"))


##
# @brief Ajoute l'ombre sous un objet et enregistre la planche.
# @param nom Nom de la planche.
# @param ombre Opacité de l'ombre pour chaque pixel.
# @param taille Taille finale de la planche.
def preparer_planche(nom, ombre, taille):
    """Pose l'objet sur son ombre."""
    objet = lire(nom)
    alpha = objet[..., 3:]
    total = alpha + ombre * (1 - alpha)
    couleur = objet[..., :3] * alpha + np.array(COULEUR_OMBRE) / 255 * ombre * (1 - alpha)
    couleur = couleur / np.maximum(total, 0.001)
    ecrire(np.concatenate([couleur, total], axis=2), nom, taille)


##
# @brief Calcule l'opacité de l'ombre à partir de l'image du sol gris.
# @param nom Nom de la planche.
# @return Un tableau (hauteur, largeur, 1).
def lire_ombre(nom):
    """Compare le sol à l'ombre avec le sol au soleil."""
    sol = lire(nom + "_ombre")[..., :3].mean(axis=2, keepdims=True)
    return np.clip(1 - sol / np.median(sol), 0, 1) * 0.95


##
# @brief Découpe les objets du décor qui peuvent passer devant une voiture.
# @param ville Image de la ville le jour.
# @param nuit Image de la ville la nuit.
# @param plan Dictionnaire écrit par Godot.
# @return Le numéro de l'objet pour chaque pixel, 0 pour le sol.
# @details Dans l'image numeros, la couleur de chaque pixel donne le numéro de l'objet.
#          Tous les morceaux sont rangés dans une seule image, objets.png. Pour la nuit,
#          objets_nuit.png a les morceaux aux mêmes places.
def decouper_objets(ville, nuit, plan):
    """Range les objets dans une seule image."""
    couleurs = lire("numeros")[..., :3]
    lineaire = np.where(couleurs <= 0.04045, couleurs / 12.92, ((couleurs + 0.055) / 1.055) ** 2.4)
    chiffres = np.rint(lineaire * 15).astype(int)
    numeros = chiffres[..., 0] + 16 * chiffres[..., 1] + 256 * chiffres[..., 2]

    largeur, hauteur = TAILLE
    ville, nuit = [v[..., :3].reshape(hauteur, 2, largeur, 2, 3).mean(axis=(1, 3)) for v in (ville, nuit)]
    lignes, colonnes = np.nonzero(numeros)
    ordre = np.argsort(numeros[lignes, colonnes], kind="stable")
    lignes, colonnes = lignes[ordre], colonnes[ordre]
    debuts = np.searchsorted(numeros[lignes, colonnes], np.arange(1, len(plan["objets"]) + 2))
    morceaux = []
    for i, objet in enumerate(plan["objets"]):
        ys, xs = lignes[debuts[i]:debuts[i + 1]] // 2, colonnes[debuts[i]:debuts[i + 1]] // 2
        if len(xs) == 0:
            continue
        x, y, x2, y2 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
        zone = numeros[2 * y:2 * y2, 2 * x:2 * x2] == i + 1
        masque = zone.reshape(y2 - y, 2, x2 - x, 2).mean(axis=(1, 3))
        image = np.concatenate([ville[y:y2, x:x2], masque[..., None], nuit[y:y2, x:x2]], axis=2)
        morceaux.append((dict(objet, ecran=[int(x), int(y)]), image))

    # Du plus haut au plus bas, rangés en lignes
    morceaux.sort(key=lambda m: -m[1].shape[0])
    planche = np.zeros((4000, 1400, 7))
    x = y = ligne = 0
    for objet, image in morceaux:
        h, l = image.shape[:2]
        if x + l > planche.shape[1]:
            x, y, ligne = 0, y + ligne, 0
        planche[y:y + h, x:x + l] = image
        objet["zone"] = [x, y, l, h]
        x, ligne = x + l, max(ligne, h)
    plan["objets"] = [objet for objet, _ in morceaux]
    planche = planche[:y + ligne]
    taille = (planche.shape[1], planche.shape[0])
    ecrire(planche[..., :4], "objets", taille)
    ecrire(planche[..., [4, 5, 6, 3]], "objets_nuit", taille)
    return numeros


##
# @brief Prépare toutes les images.
def preparer():
    """Fonction principale."""
    with open(os.path.join(BRUT, "plan.json"), encoding="utf-8") as fichier:
        plan = json.load(fichier)
    ville = lire("ville")
    ecrire(ville[..., :3], "ville", TAILLE)
    nuit = lire("ville_nuit")
    ecrire(nuit[..., :3], "ville_nuit", TAILLE)
    numeros = decouper_objets(ville, nuit, plan)

    # Endroits à l'ombre des immeubles et des arbres
    clair = lire("ville_sans_ombre")[..., :3].mean(axis=2)
    rapport = np.where(numeros == 0, ville[..., :3].mean(axis=2) / np.maximum(clair, 0.05), 1.0)
    ecrire(np.repeat(rapport[..., None], 3, axis=2), "ombres", (320, 200))

    # Endroits éclairés par les lampadaires
    lumiere = np.where(numeros == 0, nuit[..., :3].mean(axis=2) / np.maximum(clair, 0.05), 0.0)
    lumiere = lumiere / np.percentile(lumiere[numeros == 0], 97)
    ecrire(np.repeat(lumiere[..., None], 3, axis=2), "lumieres", (320, 200))
    if os.path.exists(os.path.join(BRUT, "voiture0.png")):
        preparer_mobiles()
    with open(os.path.join(SORTIE, "plan.json"), "w", encoding="utf-8") as fichier:
        json.dump(plan, fichier)


##
# @brief Prépare les planches des voitures, des bateaux, des barrières et des piétons.
def preparer_mobiles():
    """Ajoute les ombres sous tout ce qui bouge."""
    ombre = lire_ombre("voiture0")
    for i in range(8):
        preparer_planche("voiture%d" % i, ombre, (12 * 88, 6 * 73))
    ombre = lire_ombre("bateau0")
    for i in range(4):
        preparer_planche("bateau%d" % i, ombre, (12 * 121, 6 * 97))
    preparer_planche("barriere", lire_ombre("barriere"), (12 * 110, 6 * 88))
    ombre = lire_ombre("pieton0")
    for i in range(6):
        preparer_planche("pieton%d" % i, ombre, (8 * 30, 4 * 36))


if __name__ == "__main__":
    preparer()
