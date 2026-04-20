#installé via pip install opencv-python(traite les images ouvre webcam dessine les rectanges et affiche du texte )
import cv2
#installé via pip install ultralytics (contient le modèle YOLOv8 et les fonctions de détection d'objets dans une image) 
from ultralytics import YOLO

# Charger le modèle pré-entrainé YOLOv8 (à faire UNE SEULE fois)
model = YOLO('yolov8n.pt')

def detecter_objets(frame): # frame est un tab de pixels , une image capturée par la webcam
    personnes = [] #liste pour stocker les coordonnées des personnes détectées
    sacs_detectes = [] #liste pour stocker les coordonnées des sacs détectés
    
    # Elle donne l'image frame au modèle YOLO pour qu'il détecte les objets
    results = model(frame)[0]
    
    # Il regarde l'image et trouve des objets. Pour chaque objet trouvé, il donne 3 informations :
    for box in results.boxes: #box est un objet qui représente un objet détecté (personne, sac, etc.)
        cls = int(box.cls[0])# récupère le numéro du type d'objet (0 pour personne, 24 pour sac),
        coords = box.xyxy[0].tolist()  #  récupère les coordonnées du rectangle autour de l'objet,(La position exacte de l'objet dans l'image)
        nom = model.names[cls] # convertit ce numéro(0,24) en nom lisible comme "person" ou "backpack"
        
        # Filtrer seulement ce qui nous intéresse
        if nom == 'person':
            personnes.append(coords) #Sauvegarder sa position
            x1, y1, x2, y2 = map(int, coords) #Préparer les coordonnées(cv2 a besoin de nombres entiers, pas de décimaux)
           #Dessiner un rectangle autour d'un objet détecté
            cv2.rectangle(frame, (x1, y1), (x2, y2), (255, 0, 0), 2)
           #Écrire du texte sur l'image
            cv2.putText(frame, "Personne", (x1, y1-10),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 0, 0), 2)
        #mm chose poour les sacs
        elif nom in ['backpack', 'handbag', 'suitcase']:
            sacs_detectes.append(coords)
            # Dessiner rectangle VERT pour sac
            x1, y1, x2, y2 = map(int, coords)
            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
            cv2.putText(frame, "Sac", (x1, y1-10),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
    
    return personnes, sacs_detectes, frame



# ============================================
# CODE DE TEST - Ajoute ceci à la fin du fichier
# ============================================
if __name__ == "__main__":
    print("Ouverture de la webcam...")
    cap = cv2.VideoCapture(0)
    
    if not cap.isOpened():
        print("ERREUR: Impossible d'ouvrir la webcam")
    else:
        print("Webcam OK - Appuyez sur 'q' pour quitter")
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            # Appeler TA fonction de détection
            personnes, sacs, frame = detecter_objets(frame)
            
            # Afficher le nombre d'objets
            cv2.putText(frame, f"Personnes: {len(personnes)} | Sacs: {len(sacs)}",
                        (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            
            cv2.imshow('Detection - Projet Sac Oublie', frame)
            
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break
        
        cap.release()
        cv2.destroyAllWindows()
        print("Programme terminé")