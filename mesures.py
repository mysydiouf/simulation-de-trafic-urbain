##
# @file mesures.py
# @brief Compare les feux de la simulation avec des feux normaux.
# @details On fait rouler les mêmes villes avec les deux sortes de feux, sans ouvrir de fenêtre,
#          et on regarde combien de temps les voitures mettent pour traverser la ville.
#          Pour lancer : python mesures.py
# @author Sokhna Oumou DIOUF

import multiprocessing
import random
import statistics

from trafic import feux, pietons, ville, voitures

## @brief Temps entre deux images.
DT = 1 / 60
## @brief Durée d'un essai en secondes.
DUREE = 300
## @brief On mesure les voitures qui entrent dans la ville entre ces deux moments.
#         Avant, le trafic s'installe. Après, beaucoup n'auraient pas le temps de sortir.
ENTREES = (40, 160)
## @brief Villes essayées. Chaque nombre donne un tirage au hasard différent.
VILLES = range(1, 37)
## @brief Nombres de voitures essayés.
NOMBRES = (10, 40)
## @brief Durée minimale et maximale du vert. Pour les feux normaux, c'est toujours la même.
REGLAGES = {
    "feux de la simulation": (feux.DUREE_VERT_MIN, feux.DUREE_VERT),
    "feux normaux": (5.0, 5.0)
}


##
# @brief Fait rouler une ville et chronomètre les voitures.
# @param essai Nombre de voitures, nom du réglage et numéro de la ville.
# @return Le temps moyen pour traverser la ville, en secondes.
def mesurer(essai):
    """Mesure le temps de trajet dans une ville."""
    nombre, nom, graine = essai
    feux.DUREE_VERT_MIN, feux.DUREE_VERT = REGLAGES[nom]
    pietons.DUREE_VERT = feux.DUREE_VERT   # les piétons regardent aussi s'il reste assez de temps
    ville.NB_VOITURES = voitures.NB_VOITURES = nombre

    random.seed(graine)
    v = ville.creer_ville()
    for a in v["voitures"]:
        a["entree"] = 0.0   # déjà dans la ville au départ, on ne les compte pas
    trajets = []
    for n in range(int(DUREE / DT)):
        avant = v["voitures"]
        ville.mettre_a_jour(v, DT)
        for a in v["voitures"]:
            a.setdefault("entree", n * DT)
        restantes = {id(a) for a in v["voitures"]}
        trajets += [n * DT - a["entree"] for a in avant
                    if id(a) not in restantes and ENTREES[0] <= a["entree"] < ENTREES[1]]
    return statistics.mean(trajets)


##
# @brief Mesure toutes les villes et affiche les résultats.
def comparer():
    """Lance les mesures sur plusieurs processeurs."""
    essais = [(nombre, nom, graine) for nombre in NOMBRES for nom in REGLAGES for graine in VILLES]
    with multiprocessing.Pool(max(1, multiprocessing.cpu_count() - 4)) as groupe:
        resultats = dict(zip(essais, groupe.map(mesurer, essais, chunksize=1)))
    for nombre in NOMBRES:
        for nom in REGLAGES:
            temps = statistics.mean(resultats[nombre, nom, graine] for graine in VILLES)
            print(f"{nombre} voitures, {nom} : {temps:.0f} secondes pour traverser la ville")


if __name__ == "__main__":
    comparer()
