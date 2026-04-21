"""
Flask App – Surveillance Sac Oublié
Affiche les alertes (photo + heure) et permet de configurer l'envoi d'email.
"""

from flask import Flask, render_template, request, jsonify, send_from_directory
import os
import json
import smtplib
import threading
import time
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.image import MIMEImage
from datetime import datetime

app = Flask(__name__)

# ── Dossier où les photos de sacs seront enregistrées ──────────────────────
BASE_DIR   = os.path.dirname(os.path.abspath(__file__))
PHOTOS_DIR = os.path.join(BASE_DIR, 'static', 'captures')
CONFIG_FILE = os.path.join(BASE_DIR, 'config_email.json')
os.makedirs(PHOTOS_DIR, exist_ok=True)

# ── État partagé (mis à jour par la détection) ─────────────────────────────
etat = {
    "alerte_active": False,
    "heure_alerte": None,
    "date_alerte": None,
    "photo_alerte": None,
    "historique": [],          # liste des dernières alertes
    "email_envoye": False,
    "derniere_mise_a_jour": None,
}

# ── Config email (chargée depuis fichier JSON) ─────────────────────────────
def charger_config():
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {
        "expediteur": "",
        "mot_de_passe": "",
        "destinataire": "",
        "actif": False
    }

def sauvegarder_config(config):
    with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
        json.dump(config, f, indent=2, ensure_ascii=False)

# ── Envoi email avec photo ──────────────────────────────────────────────────
_dernier_envoi = 0
DELAI_EMAIL = 60  # secondes entre deux emails

def envoyer_email_alerte(photo_path=None):
    """Envoie un email d'alerte (avec photo en pièce jointe si disponible)."""
    global _dernier_envoi
    maintenant = time.time()
    if maintenant - _dernier_envoi < DELAI_EMAIL:
        return False, "Anti-spam : email déjà envoyé il y a moins de 60 secondes"

    config = charger_config()
    if not config.get("actif"):
        return False, "Envoi email désactivé dans la configuration"
    if not config["expediteur"] or not config["mot_de_passe"] or not config["destinataire"]:
        return False, "Configuration email incomplète"

    _dernier_envoi = maintenant

    def _envoyer():
        try:
            msg = MIMEMultipart()
            msg['From']    = config["expediteur"]
            msg['To']      = config["destinataire"]
            msg['Subject'] = "⚠️ ALERTE – Sac oublié détecté"

            heure = datetime.now().strftime('%H:%M:%S')
            date  = datetime.now().strftime('%d/%m/%Y')

            corps = f"""\
Bonjour,

Le système de surveillance a détecté un sac laissé sans surveillance.

🕐 Heure de l'alerte : {heure}
📅 Date              : {date}

Veuillez vérifier la zone surveillée immédiatement.

Cordialement,
Système de détection automatique – Sac Oublié
            """
            msg.attach(MIMEText(corps, 'plain', 'utf-8'))

            # Joindre la photo si disponible
            if photo_path and os.path.exists(photo_path):
                with open(photo_path, 'rb') as f:
                    img_data = f.read()
                img_part = MIMEImage(img_data, name=os.path.basename(photo_path))
                img_part.add_header('Content-Disposition', 'attachment',
                                    filename=os.path.basename(photo_path))
                msg.attach(img_part)

            with smtplib.SMTP_SSL('smtp.gmail.com', 465) as serveur:
                serveur.login(config["expediteur"], config["mot_de_passe"])
                serveur.send_message(msg)

            print(f"[EMAIL] ✅ Alerte envoyée à {config['destinataire']}")
            etat["email_envoye"] = True
        except Exception as e:
            print(f"[EMAIL] ❌ Erreur : {e}")
            etat["email_envoye"] = False

    threading.Thread(target=_envoyer, daemon=True).start()
    return True, "Email en cours d'envoi..."


# ── Routes Flask ────────────────────────────────────────────────────────────

@app.route('/')
def index():
    """Page principale : tableau de bord des alertes."""
    config = charger_config()
    return render_template('index.html', etat=etat, config=config)


@app.route('/api/etat')
def api_etat():
    """Retourne l'état courant en JSON (pour le polling JS)."""
    return jsonify(etat)


@app.route('/api/alerte', methods=['POST'])
def api_alerte():
    """
    Reçoit une alerte depuis le script de détection.
    Payload attendu (multipart/form-data) :
      - photo : fichier image (optionnel)
    """
    now = datetime.now()
    heure = now.strftime('%H:%M:%S')
    date  = now.strftime('%d/%m/%Y')

    # Sauvegarder la photo si fournie
    photo_filename = None
    if 'photo' in request.files:
        f = request.files['photo']
        if f.filename:
            photo_filename = f"capture_{now.strftime('%Y%m%d_%H%M%S')}.jpg"
            f.save(os.path.join(PHOTOS_DIR, photo_filename))

    # Mettre à jour l'état
    etat["alerte_active"]       = True
    etat["heure_alerte"]        = heure
    etat["date_alerte"]         = date
    etat["photo_alerte"]        = photo_filename
    etat["email_envoye"]        = False
    etat["derniere_mise_a_jour"] = now.isoformat()

    # Ajouter à l'historique (max 20)
    entree = {
        "heure": heure,
        "date":  date,
        "photo": photo_filename,
    }
    etat["historique"].insert(0, entree)
    etat["historique"] = etat["historique"][:20]

    # Envoyer l'email
    photo_path = os.path.join(PHOTOS_DIR, photo_filename) if photo_filename else None
    ok, msg = envoyer_email_alerte(photo_path)

    return jsonify({"success": True, "email": msg})


@app.route('/api/fin_alerte', methods=['POST'])
def api_fin_alerte():
    """Signale la fin d'une alerte (sac récupéré)."""
    etat["alerte_active"] = False
    etat["derniere_mise_a_jour"] = datetime.now().isoformat()
    return jsonify({"success": True})


@app.route('/api/config', methods=['GET', 'POST'])
def api_config():
    """Lire ou sauvegarder la configuration email."""
    if request.method == 'GET':
        return jsonify(charger_config())

    data = request.get_json()
    config = {
        "expediteur":   data.get("expediteur", ""),
        "mot_de_passe": data.get("mot_de_passe", ""),
        "destinataire": data.get("destinataire", ""),
        "actif":        data.get("actif", False),
    }
    sauvegarder_config(config)
    return jsonify({"success": True, "message": "Configuration sauvegardée ✅"})


@app.route('/api/test_email', methods=['POST'])
def api_test_email():
    """Envoie un email de test."""
    global _dernier_envoi
    _dernier_envoi = 0  # Réinitialiser l'anti-spam pour le test
    ok, msg = envoyer_email_alerte()
    return jsonify({"success": ok, "message": msg})


@app.route('/static/captures/<filename>')
def serve_capture(filename):
    return send_from_directory(PHOTOS_DIR, filename)


if __name__ == '__main__':
    print("[FLASK] Serveur demarre sur http://localhost:5000")
    app.run(debug=True, host='0.0.0.0', port=5000)
