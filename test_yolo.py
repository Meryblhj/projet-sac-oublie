# Importer YOLOv8
from ultralytics import YOLO

# Charger le modèle YOLOv8 version Nano (léger et rapide)
model = YOLO('yolov8n.pt')

# Envoyer une image URL au modèle pour détecter les objets
results = model('https://ultralytics.com/images/bus.jpg')

# Afficher l'image avec les rectangles et labels des objets détectés
results[0].show()