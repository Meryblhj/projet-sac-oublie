import cv2
from ultralytics import YOLO
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# MODEL_PATH = os.path.join(BASE_DIR, 'best_personne.pt')
model_personne = YOLO('yolov8n.pt') # Télécharge le modèle COCO par défaut de YOLO

def detecter_objets(frame):
    """
    Détection combinée avec le modèle YOLO pré-entraîné COCO :
    - Personnes : classe 0
    - Sacs (backpack, handbag, suitcase) : classes 24, 26, 28
    """
    personnes = []
    sacs_detectes = []
    
    # ========== DÉTECTION DES SACS ET PERSONNES ==========
    results = model_personne(frame, conf=0.3)[0] # On remet une confiance normale
    for box in results.boxes:
        cls = int(box.cls[0])
        coords = box.xyxy[0].tolist()
        conf = float(box.conf[0])
        
        # COCO : classe 0 = personne
        if cls == 0:
            personnes.append(coords)
            x1, y1, x2, y2 = map(int, coords)
            cv2.rectangle(frame, (x1, y1), (x2, y2), (255, 0, 0), 2)
            cv2.putText(frame, f"Personne ({int(conf * 100)}%)", (x1, y1-10),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 0, 0), 2)
                       
        # COCO : classe 24 = sackpack, 26 = handbag, 28 = suitcase
        elif cls in [24, 26, 28]:
            sacs_detectes.append(coords)
            x1, y1, x2, y2 = map(int, coords)
            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
            
            lbl = "Sac"
            if cls == 24: lbl = "Sac a dos"
            if cls == 26: lbl = "Sac a main"
            if cls == 28: lbl = "Valise"
            
            cv2.putText(frame, f"{lbl} ({int(conf * 100)}%)", (x1, y1-10),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
    
    return personnes, sacs_detectes, frame


# ========== CODE DE TEST ==========
if __name__ == "__main__":
    print("="*50)
    print("🔍 DETECTION AVEC MODÈLE UNIFIÉ")
    print("📌 Sacs : classe 0 - 🟩 Vert")
    print("📌 Personnes : classe 1 - 🟦 Bleu")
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
            
            cv2.imshow('Detection Unifiée (Sacs + Personnes)', frame)
            
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break
        
        cap.release()
        cv2.destroyAllWindows()
        print("✅ Programme terminé")