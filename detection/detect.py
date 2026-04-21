import cv2
from ultralytics import YOLO

# Modèle 1 : TON modèle pour les sacs
model_sac = YOLO('detection/best.pt')

# Modèle 2 : YOLO pré-entraîné pour les personnes
model_personne = YOLO('yolov8n.pt')

def detecter_objets(frame):
    """
    Détection combinée :
    - Sacs : modèle entraîné (best.pt)
    - Personnes : YOLO pré-entraîné (yolov8n.pt)
    """
    personnes = []
    sacs_detectes = []
    
    # ========== DÉTECTION DES SACS ==========
    results_sac = model_sac(frame, conf=0.25)[0]
    for box in results_sac.boxes:
        cls = int(box.cls[0])
        coords = box.xyxy[0].tolist()
        conf = float(box.conf[0])
        
        if cls == 0:  # Sac (backpack)
            sacs_detectes.append(coords)
            x1, y1, x2, y2 = map(int, coords)
            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
            cv2.putText(frame, f"Sac ({conf:.2f})", (x1, y1-10),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
    
    # ========== DÉTECTION DES PERSONNES ==========
    results_personne = model_personne(frame, conf=0.3)[0]
    for box in results_personne.boxes:
        cls = int(box.cls[0])
        coords = box.xyxy[0].tolist()
        conf = float(box.conf[0])
        nom = model_personne.names[cls]
        
        if nom == 'person':
            personnes.append(coords)
            x1, y1, x2, y2 = map(int, coords)
            cv2.rectangle(frame, (x1, y1), (x2, y2), (255, 0, 0), 2)
            cv2.putText(frame, f"Personne ({conf:.2f})", (x1, y1-10),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 0, 0), 2)
    
    return personnes, sacs_detectes, frame


# ========== CODE DE TEST ==========
if __name__ == "__main__":
    print("="*50)
    print("🔍 DETECTION AVEC 2 MODELES")
    print("="*50)
    print("📌 Sacs : modèle entraîné (best.pt) - 🟩 Vert")
    print("📌 Personnes : YOLO pré-entraîné - 🟦 Bleu")
    print("="*50)
    print("Ouverture de la webcam...")
    cap = cv2.VideoCapture(0)
    
    if not cap.isOpened():
        print("❌ ERREUR: Impossible d'ouvrir la webcam")
    else:
        print("✅ Webcam OK")
        print("📌 Appuyez sur 'q' pour quitter")
        print("="*50)
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            personnes, sacs, frame = detecter_objets(frame)
            
            # Afficher le nombre d'objets détectés
            cv2.putText(frame, f"Personnes: {len(personnes)} | Sacs: {len(sacs)}",
                        (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            
            cv2.imshow('Detection - Sacs (vert) + Personnes (bleu)', frame)
            
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break
        
        cap.release()
        cv2.destroyAllWindows()
        print("✅ Programme terminé")