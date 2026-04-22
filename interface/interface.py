import tkinter as tk
from tkinter import font as tkfont
from tkinter import filedialog
import cv2
from PIL import Image, ImageTk
import threading
import sys
import os
import time
import numpy as np

# ── Chemins relatifs pour les imports ────────────────────────────────────────
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE_DIR, 'detection'))
sys.path.insert(0, os.path.join(BASE_DIR, 'tracking'))
sys.path.insert(0, os.path.join(BASE_DIR, 'flask_app'))

from detect import detecter_objets
from tracking import verifier_sacs

# Import du notifier Flask (optionnel – ne bloque pas si Flask n'est pas lancé)
try:
    from flask_notifier import envoyer_alerte_flask, signaler_fin_alerte
    FLASK_DISPONIBLE = True
except ImportError:
    FLASK_DISPONIBLE = False
    def envoyer_alerte_flask(frame=None): pass
    def signaler_fin_alerte(): pass

# ── Configuration email ───────────────────────────────────────────────────────
# L'email est désormais géré via le serveur Flask (http://localhost:5000)
# Configurez-le depuis l'interface web → section "Configuration Email".
# Les paramètres ci-dessous sont conservés comme fallback (si Flask non lancé).
import smtplib
import json
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.image import MIMEImage

_CONFIG_EMAIL_FILE = os.path.join(BASE_DIR, 'flask_app', 'config_email.json')

def _lire_config_email():
    if os.path.exists(_CONFIG_EMAIL_FILE):
        with open(_CONFIG_EMAIL_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {"expediteur": "", "mot_de_passe": "", "destinataire": "", "actif": False}

EMAIL_EXPEDITEUR   = ""   # Lu depuis config_email.json via Flask
EMAIL_MOT_DE_PASSE = ""   # Lu depuis config_email.json via Flask
EMAIL_RESPONSABLE  = ""   # Lu depuis config_email.json via Flask

# ── Délai anti-spam : n'envoie un email que toutes les 60 secondes ─────────
DELAI_EMAIL = 60
_dernier_envoi_email = 0


def envoyer_email_alerte_direct(frame=None):
    """
    Fallback : envoie un email d'alerte directement (sans Flask).
    Lit la config depuis config_email.json.
    Attache une capture d'écran si fournie.
    """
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
            
            # Attacher l'image
            if frame is not None:
                ret, buffer = cv2.imencode('.jpg', frame)
                if ret:
                    image_mime = MIMEImage(buffer.tobytes(), name="capture_alerte.jpg")
                    msg.attach(image_mime)

            with smtplib.SMTP_SSL('smtp.gmail.com', 465) as srv:
                srv.login(cfg['expediteur'], cfg['mot_de_passe'])
                srv.send_message(msg)
            print(f"[EMAIL] ✅ Email envoyé à {cfg['destinataire']}")
        except Exception as e:
            print(f"[EMAIL] ❌ Erreur : {e}")

    threading.Thread(target=_envoyer, daemon=True).start()


# ── Classe principale de l'interface ─────────────────────────────────────────
class InterfaceSacOublie:

    # Couleurs
    COULEUR_BG          = "#0f1117"
    COULEUR_CARTE       = "#1a1d27"
    COULEUR_BORDURE     = "#2a2d3e"
    COULEUR_ACCENT      = "#4f8ef7"
    COULEUR_VERT        = "#22c55e"
    COULEUR_ROUGE       = "#ef4444"
    COULEUR_ORANGE      = "#f97316"
    COULEUR_TEXTE       = "#e2e8f0"
    COULEUR_TEXTE_DIM   = "#64748b"

    def __init__(self, root: tk.Tk):
        self.root = root
        self._configurer_fenetre()
        self._construire_ui()

        # État de détection
        self.personne_detectee = False
        self.sac_detecte       = False
        self.alerte_active     = False
        self._derniere_frame   = None  # Dernière frame BGR pour photo alerte

        # Webcam
        self.cap     = None
        self.running = False
        self._demarrer_webcam()

    # ── Configuration fenêtre ─────────────────────────────────────────────────
    def _configurer_fenetre(self):
        self.root.title("Système de Surveillance – Détection Sac Oublié")
        self.root.configure(bg=self.COULEUR_BG)
        self.root.geometry("1100x700")
        self.root.minsize(900, 600)
        self.root.resizable(True, True)

    # ── Construction de l'interface ───────────────────────────────────────────
    def _construire_ui(self):
        # -- En-tête --
        self._creer_entete()

        # -- Contenu principal (webcam + panneau droite) --
        main = tk.Frame(self.root, bg=self.COULEUR_BG)
        main.pack(fill='both', expand=True, padx=16, pady=(0, 16))
        main.columnconfigure(0, weight=3)
        main.columnconfigure(1, weight=1)
        main.rowconfigure(0, weight=1)

        # Flux vidéo
        self._creer_zone_video(main)

        # Panneau de statuts
        self._creer_panneau_statuts(main)

    def _creer_entete(self):
        entete = tk.Frame(self.root, bg=self.COULEUR_CARTE, height=64)
        entete.pack(fill='x')
        entete.pack_propagate(False)

        # Icône + titre
        tk.Label(
            entete,
            text="🎒  Détection de Sac Oublié",
            font=("Segoe UI", 16, "bold"),
            bg=self.COULEUR_CARTE,
            fg=self.COULEUR_TEXTE,
        ).pack(side='left', padx=20, pady=16)

        # Boutons pour choisir la source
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

        # Indicateur de connexion source
        self.lbl_cam_status = tk.Label(
            entete,
            text="● Source inactive",
            font=("Segoe UI", 10),
            bg=self.COULEUR_CARTE,
            fg=self.COULEUR_TEXTE_DIM,
        )
        self.lbl_cam_status.pack(side='right', padx=20)

        # Séparateur
        sep = tk.Frame(self.root, bg=self.COULEUR_BORDURE, height=1)
        sep.pack(fill='x')

    def _creer_zone_video(self, parent):
        """Zone d'affichage du flux webcam."""
        cadre = tk.Frame(
            parent,
            bg=self.COULEUR_CARTE,
            bd=0,
            highlightthickness=1,
            highlightbackground=self.COULEUR_BORDURE,
        )
        cadre.grid(row=0, column=0, sticky='nsew', padx=(0, 8), pady=8)

        # Label titre de la zone
        tk.Label(
            cadre,
            text="📷  Flux en direct",
            font=("Segoe UI", 10, "bold"),
            bg=self.COULEUR_CARTE,
            fg=self.COULEUR_TEXTE_DIM,
            anchor='w',
        ).pack(fill='x', padx=12, pady=(10, 4))

        # Canvas vidéo
        self.canvas_video = tk.Label(
            cadre,
            bg="#000000",
            text="Connexion à la webcam...",
            font=("Segoe UI", 13),
            fg=self.COULEUR_TEXTE_DIM,
        )
        self.canvas_video.pack(fill='both', expand=True, padx=8, pady=(0, 8))

    def _creer_panneau_statuts(self, parent):
        """Panneau droit : statuts + alerte."""
        panneau = tk.Frame(parent, bg=self.COULEUR_BG)
        panneau.grid(row=0, column=1, sticky='nsew', pady=8)

        # ---- Carte Statuts ------------------------------------------------
        self._creer_carte_statuts(panneau)

        # ---- Carte Alerte -------------------------------------------------
        self._creer_carte_alerte(panneau)

        # ---- Carte Log ----------------------------------------------------
        self._creer_carte_log(panneau)

    def _creer_carte_statuts(self, parent):
        carte = self._carte(parent, "📊  Statut de détection")

        # Personne
        ligne_p = tk.Frame(carte, bg=self.COULEUR_CARTE)
        ligne_p.pack(fill='x', pady=(8, 4), padx=4)
        tk.Label(ligne_p, text="👤  Personne",
                 font=("Segoe UI", 11), bg=self.COULEUR_CARTE,
                 fg=self.COULEUR_TEXTE, anchor='w').pack(side='left')
        self.badge_personne = tk.Label(
            ligne_p, text="Non détectée",
            font=("Segoe UI", 9, "bold"),
            bg=self.COULEUR_BORDURE, fg=self.COULEUR_TEXTE_DIM,
            padx=8, pady=2
        )
        self.badge_personne.pack(side='right')

        # Sac
        ligne_s = tk.Frame(carte, bg=self.COULEUR_CARTE)
        ligne_s.pack(fill='x', pady=4, padx=4)
        tk.Label(ligne_s, text="🎒  Sac",
                 font=("Segoe UI", 11), bg=self.COULEUR_CARTE,
                 fg=self.COULEUR_TEXTE, anchor='w').pack(side='left')
        self.badge_sac = tk.Label(
            ligne_s, text="Non détecté",
            font=("Segoe UI", 9, "bold"),
            bg=self.COULEUR_BORDURE, fg=self.COULEUR_TEXTE_DIM,
            padx=8, pady=2
        )
        self.badge_sac.pack(side='right')

    def _creer_carte_alerte(self, parent):
        self.cadre_alerte = self._carte(parent, "🚨  Alerte")

        self.lbl_alerte = tk.Label(
            self.cadre_alerte,
            text="Aucune alerte",
            font=("Segoe UI", 12, "bold"),
            bg=self.COULEUR_CARTE,
            fg=self.COULEUR_TEXTE_DIM,
            wraplength=200,
            justify='center',
        )
        self.lbl_alerte.pack(expand=True, pady=12)

        self.lbl_heure_alerte = tk.Label(
            self.cadre_alerte,
            text="",
            font=("Segoe UI", 9),
            bg=self.COULEUR_CARTE,
            fg=self.COULEUR_TEXTE_DIM,
        )
        self.lbl_heure_alerte.pack(pady=(0, 8))

    def _creer_carte_log(self, parent):
        carte = self._carte(parent, "📋  Journal")

        self.txt_log = tk.Text(
            carte,
            height=8,
            bg="#0d0f18",
            fg="#94a3b8",
            font=("Consolas", 8),
            relief='flat',
            border=0,
            state='disabled',
            wrap='word',
        )
        self.txt_log.pack(fill='both', expand=True, padx=4, pady=(4, 8))

        # Tags de couleur pour le journal
        self.txt_log.tag_config('ok',    foreground=self.COULEUR_VERT)
        self.txt_log.tag_config('alerte', foreground=self.COULEUR_ROUGE)
        self.txt_log.tag_config('info',  foreground=self.COULEUR_ACCENT)

    # ── Widgets utilitaires ───────────────────────────────────────────────────
    def _carte(self, parent, titre: str) -> tk.Frame:
        """Crée une carte avec titre et retourne le frame interne."""
        externe = tk.Frame(
            parent,
            bg=self.COULEUR_CARTE,
            highlightthickness=1,
            highlightbackground=self.COULEUR_BORDURE,
        )
        externe.pack(fill='x', pady=(0, 8))

        tk.Label(
            externe,
            text=titre,
            font=("Segoe UI", 9, "bold"),
            bg=self.COULEUR_CARTE,
            fg=self.COULEUR_TEXTE_DIM,
            anchor='w',
        ).pack(fill='x', padx=10, pady=(8, 4))

        # Séparateur interne
        tk.Frame(externe, bg=self.COULEUR_BORDURE, height=1).pack(fill='x', padx=10)
        return externe

    def _log(self, message: str, tag: str = 'info'):
        """Ajoute une ligne dans le journal."""
        heure = time.strftime('%H:%M:%S')
        self.txt_log.configure(state='normal')
        self.txt_log.insert('end', f"[{heure}] {message}\n", tag)
        self.txt_log.see('end')
        self.txt_log.configure(state='disabled')

    # ── Mise à jour de l'UI depuis les résultats de détection ─────────────────
    def _mettre_a_jour_statuts(self, personne: bool, sac: bool, alerte: bool):
        # Statut personne
        if personne:
            self.badge_personne.config(
                text="✅ Détectée",
                bg=self.COULEUR_VERT,
                fg="white"
            )
        else:
            self.badge_personne.config(
                text="Non détectée",
                bg=self.COULEUR_BORDURE,
                fg=self.COULEUR_TEXTE_DIM
            )

        # Statut sac
        if sac:
            self.badge_sac.config(
                text="✅ Détecté",
                bg=self.COULEUR_VERT,
                fg="white"
            )
        else:
            self.badge_sac.config(
                text="Non détecté",
                bg=self.COULEUR_BORDURE,
                fg=self.COULEUR_TEXTE_DIM
            )

        # Alerte
        if alerte and not self.alerte_active:
            self.alerte_active = True
            self.lbl_alerte.config(
                text="⚠ SAC OUBLIÉ !\nAlerte envoyée au responsable.",
                fg=self.COULEUR_ROUGE,
                bg=self.COULEUR_CARTE,
            )
            self.lbl_heure_alerte.config(
                text=f"🕐 {time.strftime('%H:%M:%S')}",
                fg=self.COULEUR_ORANGE,
            )
            self.cadre_alerte.config(highlightbackground=self.COULEUR_ROUGE)
            self._log("⚠ SAC OUBLIÉ détecté – alerte envoyée.", 'alerte')
            # Envoyer via Flask (prioritaire) + fallback email direct
            envoyer_alerte_flask(self._derniere_frame)
            envoyer_email_alerte_direct(self._derniere_frame)
            self._animer_alerte()

        elif not alerte and self.alerte_active:
            self.alerte_active = False
            self.lbl_alerte.config(
                text="Aucune alerte",
                fg=self.COULEUR_TEXTE_DIM,
            )
            self.lbl_heure_alerte.config(text="")
            self.cadre_alerte.config(highlightbackground=self.COULEUR_BORDURE)
            self._log("✅ Situation revenue à la normale.", 'ok')
            signaler_fin_alerte()

        # Logs ponctuels
        if personne != self.personne_detectee:
            self.personne_detectee = personne
            if personne:
                self._log("👤 Personne détectée.", 'ok')
            else:
                self._log("👤 Personne plus présente.", 'info')

        if sac != self.sac_detecte:
            self.sac_detecte = sac
            if sac:
                self._log("🎒 Sac détecté.", 'ok')
            else:
                self._log("🎒 Sac disparu de la scène.", 'info')

    def _animer_alerte(self, toggle: bool = True):
        """Fait clignoter le texte d'alerte si active."""
        if not self.alerte_active:
            return
        couleur = self.COULEUR_ROUGE if toggle else self.COULEUR_ORANGE
        self.lbl_alerte.config(fg=couleur)
        self.root.after(500, self._animer_alerte, not toggle)

    # ── Source Vidéo / Webcam ──────────────────────────────────────────────────
    def _arreter_source(self):
        """Arrête proprement le flux en cours."""
        self.running = False
        time.sleep(0.1) # Laisser le temps à la boucle de finir
        if self.cap:
            self.cap.release()
            self.cap = None

    def _demarrer_webcam(self):
        self._arreter_source()
        self.cap = cv2.VideoCapture(0)
        if self.cap.isOpened():
            self.running = True
            self.lbl_cam_status.config(
                text="● Webcam active",
                fg=self.COULEUR_VERT,
            )
            self._log("📷 Webcam connectée.", 'ok')
            threading.Thread(target=self._boucle_detection, daemon=True).start()
        else:
            self.lbl_cam_status.config(
                text="● Webcam introuvable",
                fg=self.COULEUR_ROUGE,
            )
            self._log("❌ Impossible d'ouvrir la webcam.", 'alerte')

    def _charger_video(self):
        chemin_video = filedialog.askopenfilename(
            title="Sélectionner une vidéo",
            filetypes=(("Vidéos", "*.mp4 *.avi *.mov *.mkv"), ("Tous les fichiers", "*.*"))
        )
        if not chemin_video:
            return

        self._arreter_source()
        self.cap = cv2.VideoCapture(chemin_video)
        if self.cap.isOpened():
            self.running = True
            self.lbl_cam_status.config(
                text="● Vidéo active",
                fg=self.COULEUR_VERT,
            )
            self._log(f"📁 Vidéo chargée : {os.path.basename(chemin_video)}.", 'ok')
            threading.Thread(target=self._boucle_detection, daemon=True).start()
        else:
            self.lbl_cam_status.config(
                text="● Vidéo introuvable",
                fg=self.COULEUR_ROUGE,
            )
            self._log("❌ Impossible d'ouvrir la vidéo.", 'alerte')

    def _source_terminee(self):
        """Appelée quand la vidéo se termine (fin du fichier ou erreur)."""
        if self.running:
            self.running = False
            self.lbl_cam_status.config(text="● Source terminée", fg=self.COULEUR_ORANGE)
            self._log("⏹️ Flux vidéo terminé.", 'info')
            if self.cap:
                self.cap.release()
                self.cap = None

    def _boucle_detection(self):
        """Tourne dans un thread secondaire : capture + détection."""
        while self.running:
            ret, frame = self.cap.read()
            if not ret:
                self.root.after(0, self._source_terminee)
                break

            # Détection YOLO
            personnes, sacs_detectes, frame_annote = detecter_objets(frame)

            # Vérification sac oublié
            alertes = verifier_sacs(sacs_detectes, personnes)

            # Garder la frame courante pour la photo d'alerte
            self._derniere_frame = frame_annote.copy()

            personne_present = len(personnes) > 0
            sac_present      = len(sacs_detectes) > 0
            alerte_active    = len(alertes) > 0

            # Dessiner cadre rouge sur sacs oubliés
            for sac in alertes:
                x1, y1, x2, y2 = map(int, sac)
                cv2.rectangle(frame_annote, (x1, y1), (x2, y2), (0, 0, 255), 3)
                cv2.putText(frame_annote, "SAC OUBLIE!", (x1, y1 - 12),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)

            # Convertir pour Tkinter
            frame_rgb = cv2.cvtColor(frame_annote, cv2.COLOR_BGR2RGB)
            img = Image.fromarray(frame_rgb)

            # Mise à jour UI (dans le thread principal)
            self.root.after(0, self._afficher_frame, img, personne_present, sac_present, alerte_active)

    def _afficher_frame(self, img: Image.Image, personne: bool, sac: bool, alerte: bool):
        """Appelé dans le thread principal pour mettre à jour l'UI."""
        # Redimensionner pour le canvas
        w = self.canvas_video.winfo_width()
        h = self.canvas_video.winfo_height()
        if w > 10 and h > 10:
            img = img.resize((w, h), Image.LANCZOS)

        photo = ImageTk.PhotoImage(img)
        self.canvas_video.config(image=photo, text="")
        self.canvas_video.image = photo  # garder référence

        # Mettre à jour statuts
        self._mettre_a_jour_statuts(personne, sac, alerte)

    def quitter(self):
        self.running = False
        if self.cap:
            self.cap.release()
        self.root.destroy()


# ── Point d'entrée ────────────────────────────────────────────────────────────
if __name__ == "__main__":
    root = tk.Tk()
    app  = InterfaceSacOublie(root)
    root.protocol("WM_DELETE_WINDOW", app.quitter)
    root.mainloop()
