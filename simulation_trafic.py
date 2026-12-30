##
# @file simulation_trafic.py
# @brief Simulation de trafic routier dans une ville en relief, avec Pygame.
# @details Les rues sont courbes et à double sens. Les voitures trouvent leur chemin avec A*,
#          s'arrêtent aux feux, cèdent le passage au rond-point et laissent traverser les piétons.
#          Le décor et les voitures sont des images 3D calculées avant avec Godot.
#          La position des rues vient du fichier images/plan.json.
#          Les distances sont en mètres et les temps en secondes, sauf pour le dessin.
# @author Sokhna Oumou DIOUF
# @date Avril 2025

import pygame

from trafic.constantes import FPS, HAUTEUR, LARGEUR
from trafic.dessin import dessiner
from trafic.images import charger_images
from trafic.souris import gerer_clic
from trafic.ville import creer_ville, mettre_a_jour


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
