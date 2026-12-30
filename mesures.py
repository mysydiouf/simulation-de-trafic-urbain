##
# @file mesures.py
# @brief Compare les feux adaptés au trafic avec des feux fixes.
# @details On fait rouler les mêmes villes avec chaque réglage, sans ouvrir de fenêtre.
#          Pour lancer : python mesures.py
# @author Sokhna Oumou DIOUF

import math
import multiprocessing
import random
import statistics

from trafic import feux, pietons, ville, voitures

## @brief Temps entre deux images.
DT = 1 / 60
## @brief Temps laissé au trafic pour s'installer avant de mesurer, en secondes.
DEBUT = 60
## @brief Durée d'une mesure en secondes.
DUREE = 240
## @brief Villes essayées. Chaque nombre donne un tirage au hasard différent.
VILLES = range(1, 13)
## @brief Nombres de voitures essayés.
NOMBRES = (10, 20, 30, 40)
## @brief Durée minimale et maximale du vert pour chaque réglage. Si elles sont égales, le feu est fixe.
REGLAGES = {
    "feux adaptés": (feux.DUREE_VERT_MIN, feux.DUREE_VERT),
    "feux fixes de 5 s": (5.0, 5.0),
    "feux fixes de 7 s": (7.0, 7.0)
}


##
# @brief Fait rouler une ville avec un réglage.
# @param essai Nombre de voitures, nom du réglage et numéro de la ville.
# @return Les voitures sorties par minute et la part du temps passée à l'arrêt, en pourcentage.
def mesurer(essai):
    """Compte les voitures sorties et le temps perdu à l'arrêt."""
    nombre, nom, graine = essai
    feux.DUREE_VERT_MIN, feux.DUREE_VERT = REGLAGES[nom]
    pietons.DUREE_VERT = feux.DUREE_VERT   # les piétons regardent aussi s'il reste assez de temps
    ville.NB_VOITURES = voitures.NB_VOITURES = nombre

    random.seed(graine)
    v = ville.creer_ville()
    for _ in range(int(DEBUT / DT)):
        ville.mettre_a_jour(v, DT)
    sorties = arrets = total = 0
    for _ in range(int(DUREE / DT)):
        avant = v["voitures"]
        ville.mettre_a_jour(v, DT)
        restantes = {id(a) for a in v["voitures"]}
        sorties += sum(id(a) not in restantes for a in avant)
        arrets += sum(a["vitesse"] == 0 for a in v["voitures"])
        total += len(v["voitures"])
    return sorties * 60 / DUREE, 100 * arrets / total


##
# @brief Calcule la moyenne et l'erreur type.
# @param valeurs Une valeur par ville.
# @return La moyenne et son erreur. Plus l'erreur est petite, plus la moyenne est sûre.
def moyenne(valeurs):
    """Résume les valeurs de toutes les villes."""
    return statistics.mean(valeurs), statistics.stdev(valeurs) / math.sqrt(len(valeurs))


##
# @brief Mesure tous les réglages et affiche les résultats.
def comparer():
    """Lance les mesures sur plusieurs processeurs."""
    essais = [(nombre, nom, graine) for nombre in NOMBRES for nom in REGLAGES for graine in VILLES]
    with multiprocessing.Pool(max(1, multiprocessing.cpu_count() - 4)) as groupe:
        resultats = dict(zip(essais, groupe.map(mesurer, essais, chunksize=1)))
    for nombre in NOMBRES:
        for nom in REGLAGES:
            sorties, arrets = zip(*(resultats[nombre, nom, graine] for graine in VILLES))
            print("{} voitures, {} : {:.1f} (+/- {:.1f}) sorties par minute, {:.0f} % (+/- {:.1f}) du temps à l'arrêt"
                  .format(nombre, nom, *moyenne(sorties), *moyenne(arrets)))


if __name__ == "__main__":
    comparer()
