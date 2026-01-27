# c:\Users\SaintPeter\Desktop\LAVORI2025\FLACODISCOGSLABEL\etichette-discogs\web_app.py
from flask import Flask, render_template, request, send_file, flash, redirect, url_for, session
import core_logic
import os
import threading
import uuid
import shutil
import itertools
import time
import configparser

app = Flask(__name__)
app.secret_key = 'chiave_segreta_per_sessione_demo' # In produzione usare una chiave random sicura

# --- CONFIGURAZIONE SICUREZZA ---
config = configparser.ConfigParser()
config.read('config.ini')

# Priorità: Variabile d'ambiente -> Config.ini -> Default
WEB_PASSWORD = os.environ.get('WEB_PASSWORD')
if not WEB_PASSWORD:
    try:
        WEB_PASSWORD = config.get('security', 'web_password')
    except (configparser.NoSectionError, configparser.NoOptionError):
        WEB_PASSWORD = 'admin'
        print("ATTENZIONE: Password web non trovata. Uso default: 'admin'")

# Cache globale semplice per la sessione corrente (Single User Demo)
# In un'app multi-utente reale, questi dati andrebbero in un database o nella sessione utente server-side
collection_cache = {
    "items": [],
    "folder": None,
    "username": None,
    "is_loading": False
}

# Nome del file dove verrà salvato il logo caricato dall'utente
USER_LOGO_FILE = 'user_configured_logo.png'

# --- GESTIONE LOGIN ---
@app.before_request
def require_login():
    # Elenco degli endpoint accessibili senza login (login stesso e file statici css/js)
    allowed_routes = ['login', 'static', 'serve_manifest', 'serve_sw', 'favicon']
    if request.endpoint not in allowed_routes and request.endpoint is not None:
        if not session.get('logged_in'):
            return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        password = request.form.get('password')
        if password == WEB_PASSWORD:
            session['logged_in'] = True
            return redirect(url_for('index'))
        else:
            flash("Password errata.", "danger")
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('logged_in', None)
    flash("Logout effettuato.", "info")
    return redirect(url_for('login'))

@app.route('/')
def index():
    has_user_logo = os.path.exists(USER_LOGO_FILE)
    return render_template('index.html', data=collection_cache, has_user_logo=has_user_logo, timestamp=int(time.time()))

@app.route('/load_collection', methods=['POST'])
def load_collection():
    if collection_cache["is_loading"]:
        flash("Caricamento già in corso...", "warning")
        return redirect(url_for('index'))

    collection_cache["is_loading"] = True
    flash("Connessione a Discogs avviata. Attendi...", "info")

    def worker():
        try:
            items, folder, username = core_logic.get_discogs_collection()
            collection_cache["items"] = items
            collection_cache["folder"] = folder
            collection_cache["username"] = username
            # Nota: Flash messages da thread separati non appaiono subito senza refresh o websocket
            # Qui ci affidiamo al fatto che l'utente ricarichi o veda lo stato aggiornato
        except Exception as e:
            print(f"Errore caricamento: {e}")
        finally:
            collection_cache["is_loading"] = False

    threading.Thread(target=worker).start()
    return redirect(url_for('index'))

@app.route('/generate', methods=['POST'])
def generate():
    if not collection_cache["items"]:
        flash("Carica prima la collezione!", "danger")
        return redirect(url_for('index'))

    # Recupera parametri dal form
    try:
        label_width = int(request.form.get('label_width', 90))
        label_height = int(request.form.get('label_height', 38))
        logo_width = int(request.form.get('logo_width', 15))
        qr_code_size = int(request.form.get('qr_code_size', 18))
        action = request.form.get('action')
        include_qr = 'include_qr' in request.form
        custom_qr_url = request.form.get('custom_qr_url', '').strip()
    except ValueError:
        flash("Parametri dimensionali non validi.", "danger")
        return redirect(url_for('index'))

    # Filtra gli elementi
    items_to_print = []
    if action == 'recent':
        try:
            num = int(request.form.get('num_recent', 10))
            items_to_print = list(itertools.islice(collection_cache["items"], num))
        except ValueError:
            flash("Numero recenti non valido.", "danger")
            return redirect(url_for('index'))
    elif action == 'genre':
        genre = request.form.get('genre_filter', '').strip().lower()
        if not genre:
            flash("Inserisci un genere.", "danger")
            return redirect(url_for('index'))
        items_to_print = [
            item for item in collection_cache["items"] 
            if item.release.genres and genre in [g.lower() for g in item.release.genres]
        ]
    elif action == 'all':
        items_to_print = list(collection_cache["items"])
    
    if not items_to_print:
        flash("Nessun disco trovato con i criteri selezionati.", "warning")
        return redirect(url_for('index'))

    # Generazione
    session_id = str(uuid.uuid4())
    output_dir = os.path.join('temp_web_output', session_id)
    
    # Gestione Logo Personalizzato Persistente
    # Se l'utente carica un file, lo salviamo come logo predefinito utente
    custom_logo_path = None
    if 'logo_file' in request.files:
        file = request.files['logo_file']
        if file and file.filename != '':
            file.save(USER_LOGO_FILE)

    # Se esiste un logo utente salvato, usiamo quello
    if os.path.exists(USER_LOGO_FILE):
        custom_logo_path = USER_LOGO_FILE

    try:
        # Chiama la logica core
        core_logic.generate_labels(
            items_to_print, 
            label_width, 
            label_height, 
            logo_width, 
            qr_code_size, 
            update_progress_callback=None,
            output_base_folder=output_dir,
            custom_logo_path=custom_logo_path,
            include_qr=include_qr,
            custom_qr_url=custom_qr_url
        )

        # Crea ZIP
        zip_filename = f"etichette_{session_id}"
        zip_path = os.path.join('temp_web_output', zip_filename)
        shutil.make_archive(zip_path, 'zip', output_dir)
        
        # Pulizia cartella PDF (opzionale, teniamo lo zip)
        shutil.rmtree(output_dir)

        return send_file(zip_path + '.zip', as_attachment=True, download_name='etichette_discogs.zip')

    except Exception as e:
        flash(f"Errore durante la generazione: {e}", "danger")
        return redirect(url_for('index'))

@app.route('/remove', methods=['POST'])
def remove_item():
    try:
        item_id = int(request.form.get('remove_id'))
        result = core_logic.remove_item_from_collection(collection_cache["folder"], collection_cache["items"], item_id)
        flash(result, "info")
        
        # Ricarica rapida (opzionale, per aggiornare la lista locale)
        # In un caso reale dovremmo rimuovere l'item dalla lista locale senza rifare la chiamata API completa
        item_to_remove = next((item for item in collection_cache["items"] if item.id == item_id), None)
        if item_to_remove:
            collection_cache["items"].remove(item_to_remove)

    except ValueError:
        flash("ID non valido.", "danger")
    except Exception as e:
        flash(f"Errore: {e}", "danger")
    
    return redirect(url_for('index'))

@app.route('/download_sample_label')
def download_sample_label():
    try:
        # Recupera dimensioni dai parametri GET (o usa default se non presenti)
        label_width = int(request.args.get('width', 90))
        label_height = int(request.args.get('height', 38))
        logo_width = int(request.args.get('logo_width', 15))
        qr_code_size = int(request.args.get('qr_size', 18))
        include_qr = request.args.get('include_qr', 'true') == 'true'
        custom_qr_url = request.args.get('custom_qr_url', '').strip()

        # Dati fittizi per l'anteprima
        item_data = {
            'id': 0,
            'artist': 'Artista Demo',
            'title': 'Titolo Album Demo',
            'label': 'Label Records',
            'catno': 'CAT-123',
            'year': '2025',
            'country': 'Italy',
            'genres': ['Rock', 'Pop'],
            'custom_grading': 'Mint (M)',
            'url': 'https://www.discogs.com'
        }

        # Usa il logo utente se presente, altrimenti quello di default
        logo_path = USER_LOGO_FILE if os.path.exists(USER_LOGO_FILE) else core_logic.LOGO_FILE

        # Cartella temporanea unica per questa richiesta
        session_id = str(uuid.uuid4())
        output_dir = os.path.join('temp_web_output', f"sample_{session_id}")
        os.makedirs(output_dir, exist_ok=True)

        # Genera PDF
        core_logic.create_single_label_pdf(
            item_data, output_dir, label_width, label_height, logo_width, qr_code_size, logo_path=logo_path, include_qr=include_qr, custom_qr_url=custom_qr_url
        )

        # Recupera il file generato
        files = os.listdir(output_dir)
        if files:
            pdf_path = os.path.join(output_dir, files[0])
            return send_file(pdf_path, as_attachment=True, download_name='anteprima_etichetta.pdf')
        else:
            raise Exception("PDF non generato")

    except Exception as e:
        flash(f"Errore generazione anteprima: {e}", "danger")
        return redirect(url_for('index'))

@app.route('/user_logo_image')
def user_logo_image():
    if os.path.exists(USER_LOGO_FILE):
        return send_file(USER_LOGO_FILE)
    else:
        return "", 404

@app.route('/manifest.json')
def serve_manifest():
    return send_file('static/manifest.json', mimetype='application/manifest+json')

@app.route('/sw.js')
def serve_sw():
    return send_file('static/sw.js', mimetype='application/javascript')

@app.route('/favicon.ico')
def favicon():
    return send_file('static/icons/favicon.ico', mimetype='image/vnd.microsoft.icon')

if __name__ == '__main__':
    os.makedirs('temp_web_output', exist_ok=True)
    app.run(debug=True, port=5000)
