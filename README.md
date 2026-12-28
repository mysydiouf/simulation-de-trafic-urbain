# Simulation de Trafic Urbain

Ce projet est une simulation de trafic routier en milieu urbain, faite en Python avec Pygame.

![Un clic sur une voiture montre son chemin, puis elle contourne une rue fermée](captures/animation.webp)

## Description

La simulation montre le centre d'une ville, avec un rond-point, des carrefours, un pont et une rivière. 40 voitures y roulent en même temps. Chacune a une destination et cherche son chemin pour y aller, en évitant les rues trop chargées.

Les voitures respectent le code de la route. Elles s'arrêtent au feu rouge, gardent leurs distances, ralentissent dans les virages et cèdent le passage au rond-point. Un feu vert dure moins longtemps quand personne n'arrive et que d'autres voitures attendent.

Il y a aussi des piétons qui marchent sur les trottoirs et traversent aux passages, et des bateaux sur la rivière. La ville passe toute seule du jour à la nuit. Le soir, les lampadaires, les fenêtres et les phares s'allument.

On peut cliquer sur une voiture pour voir son chemin, ou fermer une rue pour voir comment les voitures font pour la contourner.

| Le jour | La nuit |
| --- | --- |
| ![La ville le jour](captures/jour.png) | ![La ville la nuit](captures/nuit.png) |

## Lancer

Il faut Python 3.9 ou plus récent.

```bash
pip install -r requirements.txt
python simulation_trafic.py
```

| Commande | Effet |
| --- | --- |
| Clic gauche sur une voiture | voir son chemin |
| Clic gauche sur une rue | fermer la rue |
| Clic droit sur une rue | rouvrir la rue |
| Échap | quitter |

## Comment ça marche

Les voitures trouvent leur chemin avec l'algorithme A*. Plus il y a de voitures dans une rue, plus elle coûte cher, donc elles passent ailleurs si elles peuvent. Si je ferme une rue, celles qui devaient y passer recalculent leur chemin. Ici j'ai fermé la rue à gauche du rond-point :

![Le détour d'une voiture autour d'une rue fermée](captures/chemin.png)

On ne peut pas fermer une rue si des voitures ne peuvent plus sortir.

Pour la vitesse, chaque voiture regarde ce qu'il y a devant elle et calcule à quelle vitesse rouler pour pouvoir freiner à temps.

Une voiture entre dans le rond-point seulement s'il y a de la place dans la rue où elle va, sinon il se bloque.

Avant de traverser, les piétons regardent si une voiture arrive et s'ils ont le temps.

Le décor est fait en 3D avec Godot.

Le code est commenté avec Doxygen. Par exemple, pour la fonction qui trouve le chemin :

![La documentation de la fonction trouver_chemin](captures/doxygen.png)

Pour générer la documentation, il faut installer Doxygen et Graphviz, puis lancer :

```bash
doxygen Doxyfile
```

Ensuite, on ouvre `Documentation/html/index.html` dans un navigateur.

## Tests

```bash
python -m unittest discover tests
```

Je fais rouler quatre villes au hasard pendant deux minutes et je regarde s'il y a des collisions, des feux grillés ou des piétons touchés. Il y a aussi des tests sur les chemins et les rues fermées.

## In English

This project is a simulation of road traffic in a city, made in Python with Pygame. Cars find their way with the A* algorithm, and you can close a street to see them take another route.

Tous droits réservés à Sokhna Oumou DIOUF.
