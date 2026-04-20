from ultralytics import YOLO

# Charger le modèle
model = YOLO("yolo11n.pt")  # télécharge automatiquement

# Entraîner
model.train(
    data="dataset/data.yaml",
    epochs=50,
    imgsz=640,
    batch=8,
    name="bag_person_model"
)

print("Entraînement terminé !")