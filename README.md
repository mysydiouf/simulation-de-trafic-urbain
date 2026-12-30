# Simulation de Trafic Urbain

![Un clic sur une voiture montre son chemin, puis elle contourne une rue fermée](captures/animation.webp)

## Description

Ce projet est une simulation de trafic routier en milieu urbain, développée en Python avec la bibliothèque Pygame. Elle met en scène le centre d'une ville où circulent des voitures, des piétons et des bateaux, avec des feux de signalisation et un rond-point.

Le but est de voir comment les voitures et les piétons se partagent la route, et ce qui se passe quand une rue est fermée.

| Le jour | La nuit |
| --- | --- |
| ![La ville le jour](captures/jour.png) | ![La ville la nuit](captures/nuit.png) |

## Fonctionnalités

- 40 voitures circulent dans la ville. Chacune va vers une sortie et calcule son chemin avec l'algorithme A*, en évitant les rues où il y a déjà du monde.
- Les voitures gardent leurs distances, freinent avant les virages et respectent les feux.
- Un feu vert dure moins longtemps quand personne n'arrive et que d'autres voitures attendent.
- Au rond-point, une voiture cède le passage et entre seulement s'il y a de la place dans la rue où elle va.
- Avant de traverser, les piétons regardent si une voiture arrive.
- On peut fermer et rouvrir une rue avec la souris, ce qui force les voitures à prendre un autre chemin. Si des voitures ne peuvent plus sortir, ou s'il reste moins de trois sorties, la fermeture est refusée et la rue clignote en rouge.
- Le soir, la nuit tombe et les lumières s'allument.

Ici, on ferme la rue à gauche du rond-point et la voiture change de chemin :

| Avant | Après |
| --- | --- |
| ![Le chemin de la voiture quand la rue est ouverte](captures/avant.png) | ![Le chemin de la voiture quand la rue est fermée](captures/apres.png) |

## Installation

Il faut avoir installé Python, entre la version 3.9 et la version 3.13. Pygame ne s'installe pas facilement avec les versions plus récentes. On peut télécharger Python sur [python.org](https://www.python.org/downloads/). Le projet a été testé avec Python 3.12 et 3.13.

Ouvrir un terminal, télécharger le projet et aller dans son dossier :

```bash
git clone https://github.com/mysydiouf/simulation-de-trafic-urbain.git
cd simulation-de-trafic-urbain
```

Sans Git, on peut cliquer sur le bouton vert « Code » en haut de la page, puis sur « Download ZIP ». Il faut ensuite extraire le dossier et ouvrir un terminal dedans, là où se trouve le fichier `simulation_trafic.py`.

Il reste à installer Pygame :

```bash
pip install -r requirements.txt
```

## Lancement

Dans le dossier du projet :

```bash
python simulation_trafic.py
```

## Contrôles

| Commande | Effet |
| --- | --- |
| Clic gauche sur une voiture | voir son chemin, un deuxième clic l'enlève |
| Clic gauche sur une rue | fermer la rue |
| Clic droit sur une rue | rouvrir la rue |
| Échap ou la croix de la fenêtre | quitter la simulation |

## Résultats

Ici, on compare les feux qui s'adaptent aux voitures avec des feux fixes, où le vert dure toujours 5 secondes. Le tableau donne le nombre de voitures qui sortent de la ville en une minute :

| Voitures dans la ville | Feux adaptés | Feux fixes | Temps à l'arrêt avec les feux adaptés |
| --- | --- | --- | --- |
| 10 | 16,5 | 14,8 | 35 % |
| 20 | 24,5 | 23,7 | 47 % |
| 30 | 29,8 | 29,0 | 56 % |
| 40 | 28,3 | 30,1 | 65 % |

Avec 10 voitures, les feux adaptés font gagner du temps. Avec 20 ou 30 voitures, l'écart est trop petit pour conclure. Avec 40 voitures, les feux fixes ont l'air un peu meilleurs, mais ce n'est pas sûr non plus. À partir de 30 voitures, la ville est presque saturée : en ajouter n'en fait pas sortir beaucoup plus.

Chaque nombre est une moyenne sur 12 villes de 4 minutes, avec une erreur de moins de 1 voiture par minute. Pour refaire les mesures, ce qui prend quelques minutes :

```bash
python mesures.py
```

## Structure du code

On lance `simulation_trafic.py`, et le reste du code est dans le dossier `trafic` :

| Fichier | Rôle |
| --- | --- |
| `constantes.py` | les réglages, comme le nombre de voitures ou la durée des feux |
| `geometrie.py` | les calculs sur les lignes |
| `routes.py` | les rues, les virages et le rond-point |
| `feux.py` | les feux |
| `chemin.py` | la recherche de chemin avec A* |
| `voitures.py` | la conduite des voitures |
| `pietons.py` | les piétons |
| `bateaux.py` | les bateaux |
| `ville.py` | rassemble tout et fait avancer la ville |
| `souris.py` | les clics |
| `images.py` | les images et la lumière |
| `dessin.py` | l'affichage |

Le dossier `images` contient les images de la ville, des voitures, des piétons et des bateaux. Le décor a été fait en 3D avec Godot, dans le dossier `decor_godot`.

## Documentation

Le code est commenté avec Doxygen. Par exemple, pour la fonction qui trouve le chemin :

![La documentation de la fonction trouver_chemin](captures/doxygen.png)

Pour générer la documentation, il faut installer Doxygen et Graphviz, puis ouvrir un terminal dans le dossier du projet, là où se trouve le `Doxyfile`, et lancer :

```bash
doxygen Doxyfile
```

Ensuite, ouvrir `Documentation/html/index.html` dans un navigateur.

## Tests

```bash
python -m unittest discover tests
```

Les tests font rouler quatre villes au hasard pendant deux minutes et vérifient qu'il n'y a pas de collision, de feu grillé ou de piéton touché. Il y a aussi des tests sur les chemins et les rues fermées.

## In English

This project is a simulation of road traffic in a city, made in Python with Pygame. Cars find their way with the A* algorithm, and you can close a street to see them take another route.

## Auteur

Sokhna Oumou DIOUF

Tous droits réservés.
