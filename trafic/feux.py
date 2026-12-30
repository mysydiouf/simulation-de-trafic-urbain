##
# @file feux.py
# @brief Fait changer les feux selon les voitures qui arrivent.
# @author Sokhna Oumou DIOUF

from trafic.constantes import DISTANCE_CAPTEUR, DUREE_ORANGE, DUREE_ROUGE_COMMUN, DUREE_VERT, DUREE_VERT_MIN


##
# @brief Crée un feu par carrefour.
# @param branches Dictionnaire des branches.
# @return Un dictionnaire {numéro du carrefour: feu}.
# @details La rue qui traverse le carrefour est l'axe principal. Les autres rues sont l'axe secondaire.
#          Les feux commencent avec un décalage pour ne pas changer tous en même temps.
def initialiser_feux(branches):
    """Crée les feux."""
    feux = {}
    for numero, liste in branches.items():
        if numero == "place":
            continue
        rues = [b["rue"] for b in liste]
        principale = next(r for r in (0, 2, 7, 8) if r in rues)
        feux[numero] = {
            "principale": principale,
            "axe": "principal" if numero % 2 == 0 else "secondaire",
            "etat": "vert",
            "temps": (numero * 1.7) % DUREE_VERT
        }
    return feux


##
# @brief Cherche les axes où des voitures arrivent à un carrefour.
# @param numero Numéro du carrefour.
# @param ville Dictionnaire de la simulation.
# @return Un ensemble qui contient "principal", "secondaire", les deux ou rien.
def axes_demandes(numero, ville):
    """Indique quels axes ont des voitures près du feu."""
    axes = set()
    for n in ville["arrivees"][numero]:
        voie = ville["voies"][n]
        if any(voie["longueur"] - a["s"] < DISTANCE_CAPTEUR for a in ville["occupation"].get(n, [])):
            rue = ville["troncons"][voie["troncon"]]["rue"]
            axes.add("principal" if rue == ville["feux"][numero]["principale"] else "secondaire")
    return axes


##
# @brief Vérifie si une voiture qui sort du rond-point attend à un feu rouge.
# @param numero Numéro du carrefour.
# @param ville Dictionnaire de la simulation.
# @return True s'il faut lui donner le vert plus tôt.
# @details Les rues autour de la place sont courtes. Si elles restent pleines,
#          plus personne ne peut entrer dans le rond-point.
def place_a_vider(numero, ville):
    """Repère les rues à vider autour de la place."""
    for n in ville["arrivees"][numero]:
        troncon = ville["troncons"][ville["voies"][n]["troncon"]]
        if "place" in troncon["noeuds"] and couleur_feu(ville["feux"][numero], troncon["rue"]) == "rouge" \
                and any(a["vitesse"] == 0 for a in ville["occupation"].get(n, [])):
            return True
    return False


##
# @brief Fait avancer le cycle de tous les feux.
# @param ville Dictionnaire de la simulation.
# @param dt Temps écoulé depuis la dernière image.
# @details Vert, puis orange, puis tout le monde au rouge, puis c'est au tour de l'autre axe.
#          Le vert s'arrête plus tôt si plus personne n'arrive sur cet axe et qu'on attend sur l'autre,
#          ou s'il faut vider une rue qui sort de la place.
def mettre_a_jour_feux(ville, dt):
    """Change l'état des feux avec le temps et les voitures."""
    durees = {"vert": DUREE_VERT, "orange": DUREE_ORANGE, "rouge": DUREE_ROUGE_COMMUN}
    for numero, feu in ville["feux"].items():
        feu["temps"] += dt
        if feu["temps"] < durees[feu["etat"]]:
            if feu["etat"] != "vert" or feu["temps"] < DUREE_VERT_MIN:
                continue
            axes = axes_demandes(numero, ville)
            if (not axes or feu["axe"] in axes) and not place_a_vider(numero, ville):
                continue
        feu["temps"] = 0.0
        if feu["etat"] == "vert":
            feu["etat"] = "orange"
        elif feu["etat"] == "orange":
            feu["etat"] = "rouge"
        else:
            feu["etat"] = "vert"
            feu["axe"] = "secondaire" if feu["axe"] == "principal" else "principal"


##
# @brief Donne la couleur du feu pour une rue.
# @param feu Le feu du carrefour.
# @param rue Numéro de la rue.
# @return "vert", "orange" ou "rouge".
def couleur_feu(feu, rue):
    """Retourne l'état du feu vu par les voitures de cette rue."""
    axe = "principal" if rue == feu["principale"] else "secondaire"
    return feu["etat"] if feu["axe"] == axe else "rouge"
