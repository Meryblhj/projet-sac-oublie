import os
os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = "rtsp_transport;udp"
os.environ["OMP_NUM_THREADS"] = "1"

import tkinter as tk
from tkinter import filedialog
import cv2
from PIL import Image, ImageTk
import threading
import sys
import time
import json
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.image import MIMEImage

# ── Chemins : interface.py est dans /interface/, donc on remonte d'un niveau ──
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # ✅ __file__
sys.path.insert(0, os.path.join(BASE_DIR, 'detection'))
sys.path.insert(0, os.path.join(BASE_DIR, 'tracking'))
sys.path.insert(0, os.path.join(BASE_DIR, 'flask_app'))

from detect import detecter_objets
from tracking import verifier_sacs

# ── Import Flask notifier (optionnel) ────────────────────────────────────────
try:
    from flask_notifier import envoyer_alerte_flask, signaler_fin_alerte
    FLASK_DISPONIBLE = True
except ImportError:
    FLASK_DISPONIBLE = False
    def envoyer_alerte_flask(frame=None): pass
    def signaler_fin_alerte(): pass

# ── Config email ──────────────────────────────────────────────────────────────
_CONFIG_EMAIL_FILE = os.path.join(BASE_DIR, 'flask_app', 'config_email.json')

def _lire_config_email():
    # ✅ Config directe — plus besoin du fichier JSON
    return {
        "expediteur":   "soufiantidrarini04@gmail.com",
        "mot_de_passe": "swzd ssfq gyvm zpot",
        "destinataire": "lotfy.wafa@gmail.com",
        "actif": True
    }

DELAI_EMAIL = 60
_dernier_envoi_email = 0

def envoyer_email_alerte_direct(frame=None):
    global _dernier_envoi_email
    maintenant = time.time()
    if maintenant - _dernier_envoi_email < DELAI_EMAIL:
        return
    cfg = _lire_config_email()
    if not cfg.get('actif') or not cfg.get('expediteur'):
        print("[EMAIL] ⚠ Envoi désactivé ou config incomplète")
        return
    _dernier_envoi_email = maintenant

    def _envoyer():
        try:
            msg = MIMEMultipart()
            msg['From']    = cfg['expediteur']
            msg['To']      = cfg['destinataire']
            msg['Subject'] = "⚠ ALERTE – Sac oublié détecté"
            corps = (
                f"Bonjour,\n\n"
                f"Un sac oublié a été détecté.\n\n"
                f"🕐 Heure : {time.strftime('%H:%M:%S')}\n"
                f"📅 Date  : {time.strftime('%d/%m/%Y')}\n\n"
                f"Veuillez vérifier la zone immédiatement.\n"
                f"Une capture d'écran est jointe à cet email.\n\n"
                f"Cordialement,\nSystème de détection automatique"
            )
            msg.attach(MIMEText(corps, 'plain', 'utf-8'))
            if frame is not None:
                ret, buffer = cv2.imencode('.jpg', frame)
                if ret:
                    msg.attach(MIMEImage(buffer.tobytes(), name="capture_alerte.jpg"))
            with smtplib.SMTP_SSL('smtp.gmail.com', 465) as srv:
                srv.login(cfg['expediteur'], cfg['mot_de_passe'])
                srv.send_message(msg)
            print(f"[EMAIL] ✅ Email envoyé à {cfg['destinataire']}")
        except Exception as e:
            print(f"[EMAIL] ❌ Erreur : {e}")

    threading.Thread(target=_envoyer, daemon=True).start()


# ── Classe principale ─────────────────────────────────────────────────────────
class InterfaceSacOublie:

    COULEUR_BG        = "#0f1117"
    COULEUR_CARTE     = "#1a1d27"
    COULEUR_BORDURE   = "#2a2d3e"
    COULEUR_ACCENT    = "#4f8ef7"
    COULEUR_VERT      = "#22c55e"
    COULEUR_ROUGE     = "#ef4444"
    COULEUR_ORANGE    = "#f97316"
    COULEUR_TEXTE     = "#e2e8f0"
    COULEUR_TEXTE_DIM = "#64748b"

    def __init__(self, root: tk.Tk):  # ✅ __init__
        self.root = root
        self._configurer_fenetre()
        self._construire_ui()

        self.personne_detectee = False
        self.sac_detecte       = False
        self.alerte_active     = False
        self._derniere_frame   = None

        self.cap     = None
        self.running = False

    # ── Fenêtre ───────────────────────────────────────────────────────────────
    def _configurer_fenetre(self):
        self.root.title("Système de Surveillance – Détection Sac Oublié")
        self.root.configure(bg=self.COULEUR_BG)
        self.root.geometry("1100x700")
        self.root.minsize(900, 600)
        self.root.resizable(True, True)

    # ── UI ────────────────────────────────────────────────────────────────────
    def _construire_ui(self):
        self._creer_entete()
        main = tk.Frame(self.root, bg=self.COULEUR_BG)
        main.pack(fill='both', expand=True, padx=16, pady=(0, 16))
        main.columnconfigure(0, weight=3)
        main.columnconfigure(1, weight=1)
        main.rowconfigure(0, weight=1)
        self._creer_zone_video(main)
        self._creer_panneau_statuts(main)

    def _creer_entete(self):
        entete = tk.Frame(self.root, bg=self.COULEUR_CARTE, height=64)
        entete.pack(fill='x')
        entete.pack_propagate(False)

        tk.Label(
            entete, text="🎒  Détection de Sac Oublié",
            font=("Segoe UI", 16, "bold"),
            bg=self.COULEUR_CARTE, fg=self.COULEUR_TEXTE,
        ).pack(side='left', padx=20, pady=16)

        self.btn_video = tk.Button(
            entete, text="📁 Charger Vidéo", font=("Segoe UI", 9, "bold"),
            bg=self.COULEUR_ACCENT, fg="white",
            activebackground="#3b71ca", activeforeground="white",
            relief='flat', padx=10, cursor="hand2", command=self._charger_video
        )
        self.btn_video.pack(side='right', padx=(10, 20), pady=16)

        self.btn_cam = tk.Button(
            entete, text="📷 Webcam", font=("Segoe UI", 9, "bold"),
            bg=self.COULEUR_ACCENT, fg="white",
            activebackground="#3b71ca", activeforeground="white",
            relief='flat', padx=10, cursor="hand2", command=self._demarrer_webcam
        )
        self.btn_cam.pack(side='right', padx=10, pady=16)

        self.lbl_cam_status = tk.Label(
            entete, text="● Choisissez une source",
            font=("Segoe UI", 10),
            bg=self.COULEUR_CARTE, fg=self.COULEUR_TEXTE_DIM,
        )
        self.lbl_cam_status.pack(side='right', padx=20)

        tk.Frame(self.root, bg=self.COULEUR_BORDURE, height=1).pack(fill='x')

    def _creer_zone_video(self, parent):
        cadre = tk.Frame(
            parent, bg=self.COULEUR_CARTE, bd=0,
            highlightthickness=1, highlightbackground=self.COULEUR_BORDURE,
        )
        cadre.grid(row=0, column=0, sticky='nsew', padx=(0, 8), pady=8)

        tk.Label(
            cadre, text="📷  Flux en direct",
            font=("Segoe UI", 10, "bold"),
            bg=self.COULEUR_CARTE, fg=self.COULEUR_TEXTE_DIM, anchor='w',
        ).pack(fill='x', padx=12, pady=(10, 4))

        self.canvas_video = tk.Label(
            cadre, bg="#000000",
            text="Choisissez  📷 Webcam  ou  📁 Charger Vidéo  pour démarrer",
            font=("Segoe UI", 12), fg=self.COULEUR_TEXTE_DIM,
        )
        self.canvas_video.pack(fill='both', expand=True, padx=8, pady=(0, 8))

    def _creer_panneau_statuts(self, parent):
        panneau = tk.Frame(parent, bg=self.COULEUR_BG)
        panneau.grid(row=0, column=1, sticky='nsew', pady=8)
        self._creer_carte_statuts(panneau)
        self._creer_carte_alerte(panneau)
        self._creer_carte_log(panneau)

    def _creer_carte_statuts(self, parent):
        carte = self._carte(parent, "📊  Statut de détection")

        ligne_p = tk.Frame(carte, bg=self.COULEUR_CARTE)
        ligne_p.pack(fill='x', pady=(8, 4), padx=4)
        tk.Label(ligne_p, text="👤  Personne",
                 font=("Segoe UI", 11), bg=self.COULEUR_CARTE,
                 fg=self.COULEUR_TEXTE, anchor='w').pack(side='left')
        self.badge_personne = tk.Label(
            ligne_p, text="Non détectée",
            font=("Segoe UI", 9, "bold"),
            bg=self.COULEUR_BORDURE, fg=self.COULEUR_TEXTE_DIM, padx=8, pady=2
        )
        self.badge_personne.pack(side='right')

        ligne_s = tk.Frame(carte, bg=self.COULEUR_CARTE)
        ligne_s.pack(fill='x', pady=4, padx=4)
        tk.Label(ligne_s, text="🎒  Sac",
                 font=("Segoe UI", 11), bg=self.COULEUR_CARTE,
                 fg=self.COULEUR_TEXTE, anchor='w').pack(side='left')
        self.badge_sac = tk.Label(
            ligne_s, text="Non détecté",
            font=("Segoe UI", 9, "bold"),
            bg=self.COULEUR_BORDURE, fg=self.COULEUR_TEXTE_DIM, padx=8, pady=2
        )
        self.badge_sac.pack(side='right')

    def _creer_carte_alerte(self, parent):
        self.cadre_alerte = self._carte(parent, "🚨  Alerte")
        self.lbl_alerte = tk.Label(
            self.cadre_alerte, text="Aucune alerte",
            font=("Segoe UI", 12, "bold"),
            bg=self.COULEUR_CARTE, fg=self.COULEUR_TEXTE_DIM,
            wraplength=200, justify='center',
        )
        self.lbl_alerte.pack(expand=True, pady=12)
        self.lbl_heure_alerte = tk.Label(
            self.cadre_alerte, text="",
            font=("Segoe UI", 9),
            bg=self.COULEUR_CARTE, fg=self.COULEUR_TEXTE_DIM,
        )
        self.lbl_heure_alerte.pack(pady=(0, 8))

    def _creer_carte_log(self, parent):
        carte = self._carte(parent, "📋  Journal")
        self.txt_log = tk.Text(
            carte, height=8, bg="#0d0f18", fg="#94a3b8",
            font=("Consolas", 8), relief='flat', border=0,
            state='disabled', wrap='word',
        )
        self.txt_log.pack(fill='both', expand=True, padx=4, pady=(4, 8))
        self.txt_log.tag_config('ok',     foreground=self.COULEUR_VERT)
        self.txt_log.tag_config('alerte', foreground=self.COULEUR_ROUGE)
        self.txt_log.tag_config('info',   foreground=self.COULEUR_ACCENT)

    # ── Utilitaires ───────────────────────────────────────────────────────────
    def _carte(self, parent, titre: str) -> tk.Frame:
        externe = tk.Frame(
            parent, bg=self.COULEUR_CARTE,
            highlightthickness=1, highlightbackground=self.COULEUR_BORDURE,
        )
        externe.pack(fill='x', pady=(0, 8))
        tk.Label(
            externe, text=titre, font=("Segoe UI", 9, "bold"),
            bg=self.COULEUR_CARTE, fg=self.COULEUR_TEXTE_DIM, anchor='w',
        ).pack(fill='x', padx=10, pady=(8, 4))
        tk.Frame(externe, bg=self.COULEUR_BORDURE, height=1).pack(fill='x', padx=10)
        return externe

    def _log(self, message: str, tag: str = 'info'):
        heure = time.strftime('%H:%M:%S')
        self.txt_log.configure(state='normal')
        self.txt_log.insert('end', f"[{heure}] {message}\n", tag)
        self.txt_log.see('end')
        self.txt_log.configure(state='disabled')

    # ── Statuts ───────────────────────────────────────────────────────────────
    def _mettre_a_jour_statuts(self, personne: bool, sac: bool, alerte: bool):
        if personne:
            self.badge_personne.config(text="✅ Détectée",  bg=self.COULEUR_VERT,    fg="white")
        else:
            self.badge_personne.config(text="Non détectée", bg=self.COULEUR_BORDURE, fg=self.COULEUR_TEXTE_DIM)

        if sac:
            self.badge_sac.config(text="✅ Détecté",  bg=self.COULEUR_VERT,    fg="white")
        else:
            self.badge_sac.config(text="Non détecté", bg=self.COULEUR_BORDURE, fg=self.COULEUR_TEXTE_DIM)

        if alerte and not self.alerte_active:
            self.alerte_active = True
            self.lbl_alerte.config(
                text="⚠ SAC OUBLIÉ !\nAlerte envoyée au responsable.",
                fg=self.COULEUR_ROUGE,
            )
            self.lbl_heure_alerte.config(
                text=f"🕐 {time.strftime('%H:%M:%S')}",
                fg=self.COULEUR_ORANGE,
            )
            self.cadre_alerte.config(highlightbackground=self.COULEUR_ROUGE)
            self._log("⚠ SAC OUBLIÉ détecté – alerte envoyée.", 'alerte')
            envoyer_alerte_flask(self._derniere_frame)
            envoyer_email_alerte_direct(self._derniere_frame)
            self._animer_alerte()

        elif not alerte and self.alerte_active:
            self.alerte_active = False
            self.lbl_alerte.config(text="Aucune alerte", fg=self.COULEUR_TEXTE_DIM)
            self.lbl_heure_alerte.config(text="")
            self.cadre_alerte.config(highlightbackground=self.COULEUR_BORDURE)
            self._log("✅ Situation revenue à la normale.", 'ok')
            signaler_fin_alerte()

        if personne != self.personne_detectee:
            self.personne_detectee = personne
            self._log("👤 Personne détectée." if personne else "👤 Personne plus présente.",
                      'ok' if personne else 'info')

        if sac != self.sac_detecte:
            self.sac_detecte = sac
            self._log("🎒 Sac détecté." if sac else "🎒 Sac disparu de la scène.",
                      'ok' if sac else 'info')

    def _animer_alerte(self, toggle: bool = True):
        if not self.alerte_active:
            return
        self.lbl_alerte.config(fg=self.COULEUR_ROUGE if toggle else self.COULEUR_ORANGE)
        self.root.after(500, self._animer_alerte, not toggle)

    # ── Gestion source ────────────────────────────────────────────────────────
    def _arreter_source(self):
        self.running = False
        if self.cap:
            self.cap.release()
            self.cap = None

    def _demarrer_webcam(self):
        self._arreter_source()
        self.cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

        if self.cap.isOpened():
            self.running = True
            self.lbl_cam_status.config(text="● Webcam active", fg=self.COULEUR_VERT)
            self._log("📷 Webcam connectée.", 'ok')
            threading.Thread(target=self._boucle_detection, daemon=True).start()
        else:
            self.lbl_cam_status.config(text="● Webcam introuvable", fg=self.COULEUR_ROUGE)
            self._log("❌ Impossible d'ouvrir la webcam.", 'alerte')

    def _charger_video(self):
        chemin = filedialog.askopenfilename(
            title="Sélectionner une vidéo",
            filetypes=(("Vidéos", "*.mp4 *.avi *.mov *.mkv"), ("Tous les fichiers", "*.*"))  # ✅ * corrigé
        )
        if not chemin:
            return
        self._arreter_source()
        self.cap = cv2.VideoCapture(chemin)
        if self.cap.isOpened():
            self.running = True
            self.lbl_cam_status.config(text="● Vidéo active", fg=self.COULEUR_VERT)
            self._log(f"📁 Vidéo chargée : {os.path.basename(chemin)}.", 'ok')
            threading.Thread(target=self._boucle_detection, daemon=True).start()
        else:
            self.lbl_cam_status.config(text="● Vidéo introuvable", fg=self.COULEUR_ROUGE)
            self._log("❌ Impossible d'ouvrir la vidéo.", 'alerte')

    def _source_terminee(self):
        if self.running:
            self.running = False
            self.lbl_cam_status.config(text="● Source terminée", fg=self.COULEUR_ORANGE)
            self._log("⏹️ Flux vidéo terminé.", 'info')
            if self.cap:
                self.cap.release()
                self.cap = None

    # ── Boucle détection (thread secondaire) ──────────────────────────────────
    def _boucle_detection(self):
        while self.running:
            if not self.cap or not self.cap.isOpened():
                break

            ret, frame = self.cap.read()
            if not ret:
                self.root.after(0, self._source_terminee)
                break

            personnes, sacs_detectes, frame_annote = detecter_objets(frame)
            alertes = verifier_sacs(sacs_detectes, personnes)

            self._derniere_frame = frame.copy()

            for sac in alertes:
                x1, y1, x2, y2 = map(int, sac)
                cv2.rectangle(frame_annote, (x1, y1), (x2, y2), (0, 0, 255), 3)
                cv2.putText(frame_annote, "SAC OUBLIE!", (x1, y1 - 12),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)

            frame_rgb = cv2.cvtColor(frame_annote, cv2.COLOR_BGR2RGB)
            img = Image.fromarray(frame_rgb)

            personne_present = len(personnes) > 0
            sac_present      = len(sacs_detectes) > 0
            alerte_present   = len(alertes) > 0

            self.root.after(0, self._afficher_frame, img, personne_present, sac_present, alerte_present)

    def _afficher_frame(self, img: Image.Image, personne: bool, sac: bool, alerte: bool):
        w = self.canvas_video.winfo_width()
        h = self.canvas_video.winfo_height()
        if w > 10 and h > 10:
            img = img.resize((w, h), Image.LANCZOS)
        photo = ImageTk.PhotoImage(img)
        self.canvas_video.config(image=photo, text="")
        self.canvas_video.image = photo
        self._mettre_a_jour_statuts(personne, sac, alerte)

    # ── Fermeture ─────────────────────────────────────────────────────────────
    def quitter(self):
        self.running = False
        if self.cap:
            self.cap.release()
        self.root.destroy()


# ── Point d'entrée ────────────────────────────────────────────────────────────
if __name__ == "__main__":  # ✅ __name__ et __main__
    root = tk.Tk()
    app  = InterfaceSacOublie(root)
    root.protocol("WM_DELETE_WINDOW", app.quitter)
    root.mainloop()