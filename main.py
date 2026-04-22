import os
os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = "rtsp_transport;udp"
os.environ["OMP_NUM_THREADS"] = "1"

import tkinter as tk
from tkinter import filedialog
import cv2
from PIL import Image, ImageTk
import time
import sys

# ── Imports projet ─────────────────
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(BASE_DIR, 'detection'))
sys.path.insert(0, os.path.join(BASE_DIR, 'tracking'))

from detect import detecter_objets
from tracking import verifier_sacs


# ─────────────────────────────────────────
class InterfaceSacOublie:

    def __init__(self, root):
        self.root = root
        self.root.title("Détection Sac Oublié")
        self.root.geometry("1000x650")

        # 🎥 zone vidéo
        self.canvas = tk.Label(root, bg="black")
        self.canvas.pack(fill="both", expand=True)

        # 🔘 boutons START
        frame_btn = tk.Frame(root)
        frame_btn.pack()

        tk.Button(frame_btn, text="📷 Webcam", command=self._demarrer_webcam).pack(side="left", padx=10)
        tk.Button(frame_btn, text="📁 Upload Vidéo", command=self._charger_video).pack(side="left", padx=10)

        # variables
        self.cap = None
        self.running = False
        self.last_frame = None

    # ── STOP SOURCE ─────────────────
    def _arreter_source(self):
        self.running = False
        if self.cap:
            self.cap.release()
            self.cap = None

    # ── WEBCAM ─────────────────
    def _demarrer_webcam(self):
        self._arreter_source()

        self.cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

        if self.cap.isOpened():
            self.running = True
            self._boucle()
        else:
            print("Erreur webcam")

    # ── UPLOAD VIDEO ─────────────────
    def _charger_video(self):
        path = filedialog.askopenfilename(
            filetypes=[("Videos", "*.mp4 *.avi *.mov *.mkv")]
        )

        if not path:
            return

        self._arreter_source()

        self.cap = cv2.VideoCapture(path)

        if self.cap.isOpened():
            self.running = True
            self._boucle()
        else:
            print("Erreur vidéo")

    # ── BOUCLE IA (IMPORTANT) ─────────────────
    def _boucle(self):
        if not self.running:
            return

        ret, frame = self.cap.read()
        if not ret:
            self._arreter_source()
            return

        # 🔍 DETECTION
        personnes, sacs, frame = detecter_objets(frame)
        alertes = verifier_sacs(sacs, personnes)

        # 🚨 SAC OUBLIÉ
        for sac in alertes:
            x1, y1, x2, y2 = map(int, sac)
            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 0, 255), 3)
            cv2.putText(frame, "SAC OUBLIE!", (x1, y1 - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)

        # 🎨 affichage
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        img = Image.fromarray(frame_rgb)

        img = img.resize((900, 550))

        photo = ImageTk.PhotoImage(img)
        self.canvas.config(image=photo)
        self.canvas.image = photo

        # 🔁 boucle
        self.root.after(10, self._boucle)

    # ── CLOSE ─────────────────
    def quitter(self):
        self._arreter_source()
        self.root.destroy()


# ── RUN ─────────────────
if __name__ == "__main__":
    root = tk.Tk()
    app = InterfaceSacOublie(root)
    root.protocol("WM_DELETE_WINDOW", app.quitter)
    root.mainloop()