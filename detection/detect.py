import cv2
from ultralytics import YOLO

# Charger TON modèle entraîné (celui de Kaggle)
model = YOLO('detection/best.pt')

def detecter_objets(frame):
    """
    Fonction de détection - Personne 2
    Entrée : une image (frame de la webcam)
    Sortie : 
        - personnes : liste de coordonnées [[x1,y1,x2,y2], ...]
        - sacs_detectes : liste de coordonnées [[x1,y1,x2,y2], ...]
        - frame : image avec rectangles et labels
    """
    personnes = []
    sacs_detectes = []
    
    # Faire la détection avec TON modèle
    results = model(frame)[0]
    
    # Affichage debug (optionnel)
    print(f"Objets détectés : {len(results.boxes)}")
    
    for box in results.boxes:
        cls = int(box.cls[0])
        coords = box.xyxy[0].tolist()
        conf = float(box.conf[0])
        
        # Avec TON modèle : 0 = backpack (sac), 1 = person (personne)
        if cls == 1:  # Personne
            personnes.append(coords)
            x1, y1, x2, y2 = map(int, coords)
            cv2.rectangle(frame, (x1, y1), (x2, y2), (255, 0, 0), 2)
            cv2.putText(frame, f"Personne ({conf:.2f})", (x1, y1-10),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 0, 0), 2)
            print(f"  - Personne (confiance: {conf:.2f})")
        
        elif cls == 0:  # Sac (backpack)
            sacs_detectes.append(coords)
            x1, y1, x2, y2 = map(int, coords)
            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
            cv2.putText(frame, f"Sac ({conf:.2f})", (x1, y1-10),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            print(f"  - Sac (confiance: {conf:.2f})")
    
    return personnes, sacs_detectes, frame


# ========== CODE DE TEST ==========
if __name__ == "__main__":
    print("="*50)
    print("🔍 DETECTION AVEC MODELE ENTRAINE SUR KAGGLE")
    print("="*50)
    print("Ouverture de la webcam...")
    cap = cv2.VideoCapture(0)
    
    if not cap.isOpened():
        print("❌ ERREUR: Impossible d'ouvrir la webcam")
    else:
        print("✅ Webcam OK")
        print("📌 Classes: 0 = Sac (backpack), 1 = Personne")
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
            
            cv2.imshow('Detection - Modele Entraine sur Kaggle', frame)
            
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break
        
        cap.release()
        cv2.destroyAllWindows()
        print("✅ Programme terminé")



        from ultralytics import YOLO

model = YOLO('detection/best.pt')
print("Classes du modèle :", model.names)