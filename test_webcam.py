from ultralytics import YOLO
import cv2

# Charger le modèle YOLOv8 version Nano (léger et rapide)
model = YOLO('yolov8n.pt')

# Ouvrir la caméra du PC (0 = caméra principale)
cap = cv2.VideoCapture(0)

# Lire la vidéo image par image en continu
while True:
    # Lire une image de la caméra
    # ret = True si la lecture est OK
    # frame = l'image capturée
    ret, frame = cap.read()

    # Envoyer l'image à YOLOv8 pour détecter les objets
    results = model(frame)

    # Dessiner les rectangles et labels sur l'image
    frame = results[0].plot()

    # Afficher l'image avec les détections
    cv2.imshow('Detection', frame)

    # Si on appuie sur 'q' → arrêter le programme
    if cv2.waitKey(1) == ord('q'):
        break

# Libérer la caméra
cap.release()

# Fermer toutes les fenêtres OpenCV
cv2.destroyAllWindows()