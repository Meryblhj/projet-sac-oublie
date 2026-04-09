import time

DISTANCE_SEUIL = 150
TEMPS_SEUIL = 10
DISTANCE_ASSOCIATION = 80
TEMPS_PERTE_MAX = 2

sacs = {}
prochain_id_sac = 0

def calculer_distance(box1, box2):
    cx1 = (box1[0] + box1[2]) / 2
    cy1 = (box1[1] + box1[3]) / 2
    cx2 = (box2[0] + box2[2]) / 2
    cy2 = (box2[1] + box2[3]) / 2
    return ((cx2 - cx1)**2 + (cy2 - cy1)**2) ** 0.5

def _trouver_sac_associe(sac_detecte, ids_disponibles):
    meilleur_id = None
    meilleure_distance = DISTANCE_ASSOCIATION

    for sac_id in ids_disponibles:
        distance = calculer_distance(sac_detecte, sacs[sac_id]["box"])
        if distance < meilleure_distance:
            meilleur_id = sac_id
            meilleure_distance = distance

    return meilleur_id


def _mettre_a_jour_suivi(sacs_detectes, maintenant):
    global prochain_id_sac

    sacs_suivis = {}
    ids_disponibles = set(sacs.keys())

    for sac_detecte in sacs_detectes:
        sac_id = _trouver_sac_associe(sac_detecte, ids_disponibles)

        if sac_id is None:
            sac_id = prochain_id_sac
            prochain_id_sac += 1
            sacs[sac_id] = {
                "box": sac_detecte,
                "dernier_vu": maintenant,
                "seul_depuis": None,
            }
        else:
            ids_disponibles.remove(sac_id)
            sacs[sac_id]["box"] = sac_detecte
            sacs[sac_id]["dernier_vu"] = maintenant

        sacs_suivis[sac_id] = sac_detecte

    # Evite de garder en mémoire des sacs qui ont quitté la scène.
    for sac_id in list(sacs.keys()):
        if maintenant - sacs[sac_id]["dernier_vu"] > TEMPS_PERTE_MAX:
            del sacs[sac_id]

    return sacs_suivis


def verifier_sacs(sacs_detectes, personnes):
    alertes = []
    maintenant = time.time()
    sacs_suivis = _mettre_a_jour_suivi(sacs_detectes, maintenant)

    for sac_id, sac in sacs_suivis.items():
        sac_seul = True

        for personne in personnes:
            if calculer_distance(sac, personne) < DISTANCE_SEUIL:
                sac_seul = False
                break

        suivi = sacs[sac_id]
        if sac_seul:
            if suivi["seul_depuis"] is None:
                suivi["seul_depuis"] = maintenant

            temps_seul = maintenant - suivi["seul_depuis"]
            print(f"Sac {sac_id} seul depuis : {round(temps_seul)} sec")
            if temps_seul >= TEMPS_SEUIL:
                alertes.append(sac)
        else:
            suivi["seul_depuis"] = None

    return alertes
