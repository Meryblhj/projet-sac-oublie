import time

# Distance max entre un sac et une personne
# pour dire que le sac est encore surveille.
DISTANCE_SEUIL = 150

# Temps pendant lequel le sac reste seul
# avant de le considerer comme oublie.
TEMPS_SEUIL = 10

# Dictionnaire qui garde en memoire les sacs
# deja vus et depuis quand ils sont seuls.
sacs = {}


def calculer_distance(box1, box2):
    # On calcule d'abord le centre du premier rectangle.
    cx1 = (box1[0] + box1[2]) / 2
    cy1 = (box1[1] + box1[3]) / 2

    # Puis le centre du deuxieme rectangle.
    cx2 = (box2[0] + box2[2]) / 2
    cy2 = (box2[1] + box2[3]) / 2

    # On retourne la distance entre les deux centres.
    return ((cx2 - cx1) ** 2 + (cy2 - cy1) ** 2) ** 0.5


def verifier_sacs(sacs_detectes, personnes):
    # Cette liste va contenir les sacs consideres comme oublies.
    alertes = []

    # On parcourt tous les sacs detectes dans l'image.
    for i, sac in enumerate(sacs_detectes):
        # Au debut, on suppose que le sac est seul.
        sac_seul = True

        # On verifie si une personne est proche du sac.
        for personne in personnes:
            dist = calculer_distance(sac, personne)
            if dist < DISTANCE_SEUIL:
                # Si une personne est assez proche,
                # le sac n'est pas oublie.
                sac_seul = False
                break

        if sac_seul:
            # Si c'est la premiere fois qu'on voit ce sac seul,
            # on enregistre l'heure de debut.
            if i not in sacs:
                sacs[i] = time.time()
            else:
                # Sinon on calcule depuis combien de temps
                # il est seul.
                temps_seul = time.time() - sacs[i]
                print(f"Sac {i} seul depuis : {round(temps_seul)} sec")

                # Si le temps depasse le seuil,
                # on ajoute ce sac dans les alertes.
                if temps_seul > TEMPS_SEUIL:
                    alertes.append(sac)
        else:
            # Si le sac n'est plus seul, on le retire
            # de la memoire des sacs surveilles.
            if i in sacs:
                del sacs[i]

    # On retourne la liste des sacs oublies.
    return alertes
