"""
Module d'envoi d'alertes vers le serveur Flask.
Appelé par interface.py lorsqu'un sac oublié est détecté.
"""

import requests
import threading
import cv2
import os
import tempfile

FLASK_URL = "http://localhost:5000"

_alerte_en_cours = False


def envoyer_alerte_flask(frame_bgr=None):
    """
    Envoie une alerte (avec photo optionnelle) au serveur Flask.
    Tourne dans un thread séparé pour ne pas bloquer la détection.
    
    Args:
        frame_bgr: Image OpenCV (numpy array BGR) du moment de l'alerte.
    """
    def _envoyer():
        try:
            files = {}
            tmp_path = None

            if frame_bgr is not None:
                # Sauvegarder la frame dans un fichier temporaire
                tmp_fd, tmp_path = tempfile.mkstemp(suffix='.jpg')
                os.close(tmp_fd)
                cv2.imwrite(tmp_path, frame_bgr)
                files = {'photo': ('capture.jpg', open(tmp_path, 'rb'), 'image/jpeg')}

            resp = requests.post(
                f"{FLASK_URL}/api/alerte",
                files=files if files else None,
                timeout=5
            )
            if files:
                for f in files.values():
                    f[1].close()
            if tmp_path and os.path.exists(tmp_path):
                os.remove(tmp_path)

            if resp.status_code == 200:
                print("[FLASK] ✅ Alerte envoyée au serveur web")
            else:
                print(f"[FLASK] ⚠ Réponse inattendue : {resp.status_code}")

        except requests.exceptions.ConnectionError:
            print("[FLASK] ❌ Serveur Flask non disponible (http://localhost:5000)")
        except Exception as e:
            print(f"[FLASK] ❌ Erreur : {e}")

    threading.Thread(target=_envoyer, daemon=True).start()


def signaler_fin_alerte():
    """Signale au serveur Flask que l'alerte est terminée."""
    def _fin():
        try:
            requests.post(f"{FLASK_URL}/api/fin_alerte", timeout=3)
            print("[FLASK] ✅ Fin d'alerte signalée")
        except Exception:
            pass
    threading.Thread(target=_fin, daemon=True).start()
