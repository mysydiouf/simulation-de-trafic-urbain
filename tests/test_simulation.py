##
# @file test_simulation.py
# @brief Vérifie que la simulation respecte le code de la route.
# @details On fait tourner plusieurs villes sans ouvrir de fenêtre et on regarde ce qui se passe à chaque image.
#          Pour lancer : python -m unittest discover tests
# @author Sokhna Oumou DIOUF
# @date Avril 2025

import itertools
import math
import os
import random
import sys
import unittest

os.environ["SDL_VIDEODRIVER"] = "dummy"
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from trafic.chemin import trouver_chemin, ville_accessible  # noqa: E402
from trafic.feux import couleur_feu  # noqa: E402
from trafic.geometrie import position_ecran  # noqa: E402
from trafic.pietons import position_pieton  # noqa: E402
from trafic.souris import fermer_rue, gerer_clic  # noqa: E402
from trafic.ville import creer_ville, mettre_a_jour  # noqa: E402
from trafic.voitures import position_voiture  # noqa: E402

## @brief Temps entre deux images.
DT = 1 / 60
## @brief Durée d'un essai en secondes.
DUREE = 120
## @brief Villes essayées. Chaque nombre donne un tirage au hasard différent.
VILLES = (1, 2, 3)
## @brief Moitié de la longueur et de la largeur d'une voiture.
DEMI_VOITURE = (2.25, 0.95)


##
# @brief Vérifie si deux voitures se touchent.
# @param a Position et direction de la première voiture (x, y, dx, dy).
# @param b Position et direction de la deuxième voiture.
# @return True si les deux rectangles se croisent.
# @details S'il existe une droite qui sépare les deux rectangles, ils ne se touchent pas.
#          Il suffit d'essayer les directions de leurs côtés.
def se_touchent(a, b):
    """Compare les deux rectangles."""
    def coins(position):
        x, y, dx, dy = position
        demi_long, demi_large = DEMI_VOITURE
        return [(x + dx * i * demi_long - dy * j * demi_large, y + dy * i * demi_long + dx * j * demi_large)
                for i in (-1, 1) for j in (-1, 1)]

    if math.dist(a[:2], b[:2]) > 5:
        return False
    for _, _, dx, dy in (a, b):
        for ax, ay in ((dx, dy), (-dy, dx)):
            ombre_a = [x * ax + y * ay for x, y in coins(a)]
            ombre_b = [x * ax + y * ay for x, y in coins(b)]
            if max(ombre_a) < min(ombre_b) or max(ombre_b) < min(ombre_a):
                return False
    return True


##
# @brief Vérifie si un piéton est touché par une voiture.
# @param pieton Position du piéton (x, y).
# @param voiture Position et direction de la voiture.
# @return True si le piéton est dans le rectangle de la voiture.
def est_touche(pieton, voiture):
    """Regarde la place du piéton par rapport à la voiture."""
    x, y, dx, dy = voiture
    vx, vy = pieton[0] - x, pieton[1] - y
    return abs(vx * dx + vy * dy) < DEMI_VOITURE[0] and abs(vy * dx - vx * dy) < DEMI_VOITURE[1]


##
# @brief Vérifie la circulation.
class TestCirculation(unittest.TestCase):
    """Regarde les voitures et les piétons pendant toute la simulation."""

    ##
    # @brief Fait tourner une ville et compte les problèmes.
    # @param graine Numéro du tirage au hasard.
    # @param fermer True pour fermer des rues pendant l'essai.
    # @return Un dictionnaire avec le nombre de problèmes et le nombre de voitures sorties de la ville.
    def observer(self, graine, fermer=False):
        """Compte les collisions, les feux grillés et les piétons touchés."""
        random.seed(graine)
        ville = creer_ville()
        voies = ville["voies"]
        bilan = {"collisions": 0, "feux grillés": 0, "piétons touchés": 0, "sorties": 0}
        for n in range(int(DUREE / DT)):
            if fermer and n % 1200 == 600:
                fermer_rue(random.choice(ville["troncons"]), ville)
            avant = [(v, v["voie"]) for v in ville["voitures"]]
            mettre_a_jour(ville, DT)

            restantes = {id(v) for v in ville["voitures"]}
            for v, voie in avant:
                bilan["sorties"] += id(v) not in restantes
                if v["voie"] != voie and voies[v["voie"]]["genre"] == "virage":
                    rue = ville["troncons"][voies[voie]["troncon"]]["rue"]
                    feu = ville["feux"][voies[v["voie"]]["noeud"]]
                    bilan["feux grillés"] += couleur_feu(feu, rue) == "rouge"

            if n % 6 == 0:
                positions = [position_voiture(v, voies) for v in ville["voitures"]]
                bilan["collisions"] += sum(se_touchent(a, b) for a, b in itertools.combinations(positions, 2))
                for p in ville["pietons"]:
                    pieton = position_pieton(p)
                    bilan["piétons touchés"] += any(est_touche(pieton, v) for v in positions)
        return bilan

    ##
    # @brief Vérifie qu'il n'y a aucun problème et que les voitures avancent.
    # @param bilan Résultat de observer.
    def verifier(self, bilan):
        """Compare le bilan avec ce qu'on attend."""
        self.assertEqual(bilan["collisions"], 0)
        self.assertEqual(bilan["feux grillés"], 0)
        self.assertEqual(bilan["piétons touchés"], 0)
        self.assertGreater(bilan["sorties"], 20)

    ##
    # @brief Essaie plusieurs villes avec toutes les rues ouvertes.
    def test_rues_ouvertes(self):
        """Circulation normale."""
        for graine in VILLES:
            with self.subTest(ville=graine):
                self.verifier(self.observer(graine))

    ##
    # @brief Essaie une ville où des rues ferment.
    def test_rues_fermees(self):
        """Circulation avec des rues fermées."""
        self.verifier(self.observer(4, fermer=True))


##
# @brief Vérifie la recherche de chemin et la fermeture des rues.
class TestChemins(unittest.TestCase):
    """Essaie A* sur une ville."""

    ##
    # @brief Prépare une ville avant chaque test.
    def setUp(self):
        """Crée la ville."""
        random.seed(1)
        self.ville = creer_ville()

    ##
    # @brief Vérifie que chaque chemin suit des voies qui se touchent, jusqu'à la bonne sortie.
    def test_chemin_continu(self):
        """Regarde tous les chemins entre les entrées et les sorties."""
        voies = self.ville["voies"]
        for entree, sortie in itertools.product(self.ville["entrees"], self.ville["sorties"]):
            if voies[entree]["troncon"] == voies[sortie]["troncon"]:
                continue
            chemin = trouver_chemin(self.ville, entree, sortie)
            self.assertEqual(chemin[-1], sortie)
            for a, b in zip([entree] + chemin, chemin):
                self.assertIn(b, voies[a]["suivantes"])

    ##
    # @brief Vérifie qu'aucune voiture n'a prévu de passer par une rue qu'on vient de fermer.
    def test_rue_fermee_evitee(self):
        """Ferme chaque rue l'une après l'autre."""
        for troncon in self.ville["troncons"]:
            if fermer_rue(troncon, self.ville):
                for v in self.ville["voitures"]:
                    reserve = v["engage"]["sortie"] if v["engage"] else None
                    self.assertFalse(any(n in troncon["voies"] and n != reserve for n in v["chemin"]))
                troncon["ferme"] = False

    ##
    # @brief Vérifie qu'un clic sur une voiture la choisit et qu'un deuxième clic l'enlève.
    def test_clic_voiture(self):
        """Clique sur chaque voiture."""
        for v in self.ville["voitures"]:
            x, y = position_voiture(v, self.ville["voies"])[:2]
            position = position_ecran(x, y, 0.7, self.ville)
            gerer_clic(position, 1, self.ville)
            self.assertIs(self.ville["choisie"], v)
            gerer_clic(position, 1, self.ville)
            self.assertIsNone(self.ville["choisie"])
        self.assertFalse(any(troncon["ferme"] for troncon in self.ville["troncons"]))

    ##
    # @brief Vérifie qu'on ne peut pas enfermer les voitures dans la ville.
    def test_fermeture_refusee(self):
        """Ferme toutes les rues possibles et cherche une sortie."""
        fermees = [fermer_rue(troncon, self.ville) for troncon in self.ville["troncons"]]
        self.assertIn(False, fermees)
        self.assertIs(self.ville["refusee"], self.ville["troncons"][len(fermees) - 1 - fermees[::-1].index(False)])
        self.assertGreater(self.ville["temps_refus"], 0)
        self.assertTrue(ville_accessible(self.ville))


if __name__ == "__main__":
    unittest.main()
