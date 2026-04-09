from ultralytics import YOLO
import cv2

# Charger le modèle YOLOv8
model = YOLO('yolov8n.pt')

# Ouvrir la webcam
cap = cv2.VideoCapture(0)

while True:
    ret, frame = cap.read()
    if not ret:
        break
    
    # Détecter les objets
    results = model(frame)
    
    # Afficher les résultats
    for r in results:
        for box in r.boxes:
            # Récupérer la classe détectée
            class_id = int(box.cls[0])
            class_name = model.names[class_id]
            
            # Garder seulement "person" et "backpack" (sac)
            if class_name in ['person', 'backpack']:
                # Récupérer les coordonnées du rectangle
                x1, y1, x2, y2 = map(int, box.xyxy[0])
                
                # Choisir la couleur
                color = (0, 255, 0) if class_name == 'person' else (0, 0, 255)
                
                # Dessiner le rectangle
                cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
                
                # Ajouter le label
                cv2.putText(frame, class_name, (x1, y1-10), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)
    
    # Afficher la vidéo
    cv2.imshow('Detection', frame)
    
    # Appuyer sur 'q' pour quitter
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
