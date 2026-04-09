import cv2
from ultralytics import YOLO

# Charger le modèle YOLOv8 (à faire UNE SEULE fois)
model = YOLO('yolov8n.pt')

def detecter_objets(frame):
    """
    Fonction de détection - TA PARTIE (Personne 2)
    
    Entrée : une image (frame de la webcam)
    Sortie : 
        - personnes : liste de coordonnées [[x1,y1,x2,y2], ...]
        - sacs_detectes : liste de coordonnées [[x1,y1,x2,y2], ...]
        - frame_annotated : image avec rectangles et labels
    """
    
    personnes = []
    sacs_detectes = []
    
    # Faire la détection avec YOLO
    results = model(frame)[0]
    
    # Parcourir tous les objets détectés
    for box in results.boxes:
        cls = int(box.cls[0])
        coords = box.xyxy[0].tolist()  # [x1, y1, x2, y2]
        nom = model.names[cls]
        
        # Filtrer seulement ce qui nous intéresse
        if nom == 'person':
            personnes.append(coords)
            # Dessiner rectangle BLEU pour personne
            x1, y1, x2, y2 = map(int, coords)
            cv2.rectangle(frame, (x1, y1), (x2, y2), (255, 0, 0), 2)
            cv2.putText(frame, "Personne", (x1, y1-10),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 0, 0), 2)
        
        elif nom in ['backpack', 'handbag', 'suitcase']:
            sacs_detectes.append(coords)
            # Dessiner rectangle VERT pour sac
            x1, y1, x2, y2 = map(int, coords)
            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
            cv2.putText(frame, "Sac", (x1, y1-10),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
    
    return personnes, sacs_detectes, frame
