from ultralytics import YOLO

# Charger le modèle pré-entraîné
model = YOLO('yolov8n.pt')

# Entraîner sur ton dataset
model.train(
    data='dataset/data.yaml',
    epochs=50,
    imgsz=640,
    batch=8,
    device='cpu',
    workers=0
)

print("✅ Entraînement terminé !")