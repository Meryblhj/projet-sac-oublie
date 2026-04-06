#import cv2
import time
#from ultralytics import YOLO

# Charger le modèle
#model = YOLO('yolov8n.pt')

# Seuils
DISTANCE_SEUIL = 150
TEMPS_SEUIL = 10

# Liste des sacs suivis
sacs = {}

def calculer_distance(box1, box2):
    cx1 = (box1[0] + box1[2]) / 2
    cy1 = (box1[1] + box1[3]) / 2
    cx2 = (box2[0] + box2[2]) / 2
    cy2 = (box2[1] + box2[3]) / 2
    return ((cx2 - cx1)**2 + (cy2 - cy1)**2) ** 0.5

#def analyser_frame(frame):
#    results = model(frame)[0]
#    personnes = []
#    sacs_detectes = []
#
#    for box in results.boxes:
#        cls = int(box.cls[0])
#        coords = box.xyxy[0].tolist()
#        nom = model.names[cls]
#        
#        print(f"Détecté : {nom}")
#
#        if nom == 'person':
#            personnes.append(coords)
#            x1, y1, x2, y2 = map(int, coords)
#            cv2.rectangle(frame, (x1, y1), (x2, y2), (255, 0, 0), 2)
#            cv2.putText(frame, "Personne", (x1, y1-10),
#                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 0, 0), 2)
#
#        elif nom in ['backpack', 'handbag', 'suitcase']:
#            sacs_detectes.append(coords)
#            x1, y1, x2, y2 = map(int, coords)
#            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
#            cv2.putText(frame, "Sac", (x1, y1-10),
#                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
#
#    for i, sac in enumerate(sacs_detectes):
#        sac_seul = True
#
#        for personne in personnes:
#            dist = calculer_distance(sac, personne)
#            if dist < DISTANCE_SEUIL:
#                sac_seul = False
#                break
#
#        if sac_seul:
#            if i not in sacs:
#                sacs[i] = time.time()
#            else:
#                temps_seul = time.time() - sacs[i]
#                print(f"Sac seul depuis : {round(temps_seul)} sec")
#                if temps_seul > TEMPS_SEUIL:
#                    x1, y1, x2, y2 = map(int, sac)
#                    cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 0, 255), 3)
#                    cv2.putText(frame, "SAC OUBLIE!", (x1, y1-10),
#                               cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 255), 2)
#        else:
#            if i in sacs:
#                del sacs[i]
#
#    return frame

#cap = cv2.VideoCapture(0)
#
#while True:
#    ret, frame = cap.read()
#    if not ret:
#        break
#        
#    frame = analyser_frame(frame)
#    cv2.imshow('Detection Sac Oublie', frame)
#
#    if cv2.waitKey(1) == ord('q'):
#        break
#
#cap.release()
#cv2.destroyAllWindows()

def verifier_sacs(sacs_detectes, personnes):
    alertes = []
    
    for i, sac in enumerate(sacs_detectes):
        sac_seul = True

        for personne in personnes:
            dist = calculer_distance(sac, personne)
            if dist < DISTANCE_SEUIL:
                sac_seul = False
                break

        if sac_seul:
            if i not in sacs:
                sacs[i] = time.time()
            else:
                temps_seul = time.time() - sacs[i]
                print(f"Sac {i} seul depuis : {round(temps_seul)} sec")
                if temps_seul > TEMPS_SEUIL:
                    alertes.append(sac)
        else:
            if i in sacs:
                del sacs[i]
    
    return alertes