##
# @file constantes.py
# @brief Tous les réglages de la simulation.
# @author Sokhna Oumou DIOUF
# @details Les distances sont en mètres et les temps en secondes, sauf dans la partie images.

import os

# --- Fenêtre ---

## @brief Largeur de la fenêtre en pixels.
LARGEUR = 1280
## @brief Hauteur de la fenêtre en pixels.
HAUTEUR = 800
## @brief Nombre d'images par seconde.
FPS = 60
## @brief Dossier des images.
DOSSIER_IMAGES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "images")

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
## @brief Durée pendant laquelle une rue qu'on ne peut pas fermer clignote en rouge.
DUREE_REFUS = 1.2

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
## @brief Couleur d'une rue qu'on ne peut pas fermer.
COULEUR_REFUS = (225, 50, 40)
