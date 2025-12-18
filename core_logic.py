import discogs_client
import qrcode
from tqdm import tqdm
from fpdf import FPDF
from PIL import Image
import os
import time # Importa la libreria time per i ritardi
import configparser
from fpdf.enums import XPos, YPos # Importa XPos e YPos per i parametri deprecati di fpdf2
import itertools # Aggiunto per gestire la paginazione

# --- CONFIGURAZIONE INIZIALE ---
# Legge la configurazione dal file config.ini
config = configparser.ConfigParser()
if not config.read('config.ini'):
    print("Errore: File 'config.ini' non trovato. Assicurati che esista e sia nella stessa cartella dello script.")
    exit()

try:
    DISCOGS_USER_TOKEN = config.get('discogs', 'user_token')
except (configparser.NoSectionError, configparser.NoOptionError):
    print("Errore: 'user_token' non trovato nel file config.ini. Assicurati che sia presente nella sezione [discogs].")
    exit()

# Il nome del file del tuo logo (deve trovarsi nella stessa cartella dello script).
LOGO_FILE = 'logo.png'
# Nome del file PDF che verrà generato.
GRADING_CUSTOM_FIELD_NAME = '' # Verrà letto da config.ini
OUTPUT_PDF_NAME = 'etichette_negozio.pdf'

class PDF(FPDF):
    """
    Classe personalizzata per gestire l'impaginazione e la creazione delle etichette.
    """
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.label_count = 0
        self.col = 0
        self.row = 0
        # Aggiunge il font Unicode. Assicurati che il file .ttf sia nella cartella.
        # Rimuoviamo uni=True che è deprecato e registriamo tutti gli stili.
        try:
            self.add_font('DejaVu', '', 'DejaVuSans.ttf')
            self.add_font('DejaVu', 'B', 'DejaVuSans-Bold.ttf')
            self.add_font('DejaVu', 'I', 'DejaVuSans-Oblique.ttf')
        except RuntimeError as e:
            print(f"ERRORE: Font DejaVu non trovato. Assicurati che i file 'DejaVuSans.ttf', 'DejaVuSans-Bold.ttf' e 'DejaVuSans-Oblique.ttf' siano nella cartella dello script. Dettagli: {e}")
            exit()

    def add_label(self, item_data, label_width, label_height, logo_width, qr_code_size, start_x=0, start_y=0):
        """
        Aggiunge una singola etichetta alla pagina corrente.
        start_x e start_y definiscono il punto di partenza del disegno.
        """
        x = start_x
        y = start_y

        # --- DISEGNA IL BORDO DELL'ETICHETTA (opzionale, utile per il debug) ---
        self.set_draw_color(200, 200, 200) # Grigio chiaro
        self.rect(x, y, label_width, label_height)

        # --- 1. INSERISCI LOGO (IN ALTO) E QR CODE (IN BASSO) A DESTRA ---
        # Posiziona il Logo in alto a destra
        try:
            logo_path = LOGO_FILE
            if os.path.exists(logo_path):
                with Image.open(logo_path) as img:
                    # Calcola l'altezza del logo mantenendo l'aspect ratio
                    logo_h = logo_width * (img.height / img.width)
                    self.image(logo_path, x + label_width - logo_width - 4, y + 2, logo_width)
            else:
                print(f"Attenzione: File logo '{LOGO_FILE}' non trovato. L'area del logo rimarrà vuota.")
        except Exception as e:
            print(f"\nAttenzione: Errore durante l'inserimento del logo: {e}")

        # Posiziona il QR Code in basso a destra
        qr_code_path = self._generate_qr_code(item_data['url'], item_data['id'])
        if qr_code_path:
            self.image(qr_code_path, x + label_width - qr_code_size - 2, y + label_height - qr_code_size - 2, qr_code_size)
            os.remove(qr_code_path) # Rimuovi il file temporaneo del QR code


        # --- 3. INSERISCI TESTI ---
        current_y = y + 2 # Inizio del blocco di testo

        # Artista e Titolo
        self.set_xy(x + 2, current_y)
        self.set_font('DejaVu', 'B', 9) # Usa il font Unicode

        # Artista e Titolo (tronca se troppo lungo)
        artist_title = f"{item_data['artist']} - {item_data['title']}"
        self.multi_cell(label_width - 28, 4, artist_title, align='L') # multi_cell non ha ln
        current_y = self.get_y() + 1 # Spazio dopo Artista/Titolo

        # Label, Catno, Anno, Paese
        self.set_xy(x + 3, current_y)
        self.set_font('DejaVu', '', 8) # Usa il font Unicode
        details = f"{item_data['label']} ({item_data['catno']}) - {item_data['year']}, {item_data['country']}"
        self.cell(label_width - 28, 4, details, new_x=XPos.LMARGIN, new_y=YPos.NEXT, align='L') # Aggiornato per deprecation
        current_y = self.get_y() + 1 # Spazio dopo Label/Catno/Anno/Paese
        
        # Grading (se presente)
        if item_data['custom_grading'] and item_data['custom_grading'] != 'N/A':
            self.set_xy(x + 3, current_y)
            self.set_font('DejaVu', 'I', 8) # Corsivo per il grading
            self.cell(0, 4, f"Grading: {item_data['custom_grading']}", new_x=XPos.LMARGIN, new_y=YPos.NEXT, align='L')
            current_y = self.get_y() # Nessuno spazio extra se c'è il grading, il genere segue subito

        # Genere
        self.set_xy(x + 3, current_y) # Usa current_y aggiornato (o non aggiornato se grading saltato)
        self.set_font('DejaVu', '', 8)
        self.cell(0, 4, f"Genere: {', '.join(item_data['genres'])}", new_x=XPos.LMARGIN, new_y=YPos.NEXT, align='L')

        # ID dell'articolo in collezione
        # Posizionato in modo assoluto dal basso per mantenere la coerenza
        self.set_xy(x + 3, y + label_height - 7)
        self.set_font('DejaVu', '', 7) # Usa il font Unicode
        self.cell(0, 5, f"ID: {item_data['id']}", new_x=XPos.LMARGIN, new_y=YPos.NEXT, align='L')

    def _generate_qr_code(self, url, item_id):
        """
        Genera un'immagine QR code temporanea e restituisce il percorso.
        """
        try:
            qr = qrcode.QRCode(
                version=1,
                error_correction=qrcode.constants.ERROR_CORRECT_L,
                box_size=10,
                border=2,
            )
            qr.add_data(url)
            qr.make(fit=True)
            img = qr.make_image(fill_color="black", back_color="white")
            
            # Salva il QR code in un file temporaneo
            filename = f"temp_qr_{item_id}.png"
            img.save(filename)
            return filename
        except Exception as e:
            print(f"Errore durante la generazione del QR Code per l'item {item_id}: {e}")
            return None

def sanitize_filename(name):
    """
    Rimuove i caratteri non validi per un nome di file.
    """
    return "".join(c for c in name if c.isalnum() or c in (' ', '.', '_')).rstrip()

def create_single_label_pdf(item_data, output_folder, label_width, label_height, logo_width, qr_code_size):
    pdf = PDF(orientation='P', unit='mm', format=(label_width, label_height))
    pdf.add_page()
    pdf.set_left_margin(0)
    pdf.set_right_margin(0)
    pdf.set_top_margin(0)
    pdf.set_auto_page_break(auto=False, margin=0) # Disattiva i margini e il page break automatico
    pdf.add_label(item_data, label_width, label_height, logo_width, qr_code_size, start_x=0, start_y=0) # Disegna partendo da (0,0)
    filename = sanitize_filename(f"{item_data['artist']} - {item_data['title']} - {item_data['id']}") + ".pdf"
    pdf.output(os.path.join(output_folder, filename))

def get_discogs_collection():
    """
    Si connette a Discogs e recupera la collezione.
    Restituisce gli oggetti necessari per le altre operazioni.
    """
    if not DISCOGS_USER_TOKEN or DISCOGS_USER_TOKEN == 'IL_TUO_USER_TOKEN':
        raise Exception("Errore: Il token utente di Discogs non è stato impostato nel file 'config.ini'.")

    client = discogs_client.Client('LabelGenerator/0.1', user_token=DISCOGS_USER_TOKEN)
    me = client.identity()
    collection_folder = me.collection_folders[0]
    items_to_process = collection_folder.releases
    return items_to_process, collection_folder, me.username

def remove_item_from_collection(collection_folder, items_to_process, release_id_to_remove):
    """
    Rimuove un articolo dalla collezione dato il suo ID.
    """
    item_to_remove = next((item for item in items_to_process if item.id == release_id_to_remove), None)
    if not item_to_remove:
        return f"Errore: Nessun disco con ID {release_id_to_remove} trovato nella tua collezione."

    try:
        collection_folder.delete(item_to_remove)
        return f"Disco '{item_to_remove.release.title}' rimosso con successo!"
    except Exception as e:
        return f"Errore durante la rimozione: {e}"

def generate_labels(items_to_print, label_width, label_height, logo_width, qr_code_size, update_progress_callback=None):
    """
    Funzione principale che orchestra il processo di creazione delle etichette.
    """
    # Crea la cartella di output se non esiste
    output_folder = 'etichette_singole'
    os.makedirs(output_folder, exist_ok=True)

    try:
        grading_field_name = config.get('collection', 'grading_custom_field_name')
    except (configparser.NoSectionError, configparser.NoOptionError):
        grading_field_name = None

    total_items = len(items_to_print)

    # Itera su ogni articolo dell'inventario
    for i, collection_item in enumerate(items_to_print):
        # Modifica: l'oggetto 'release' è direttamente accessibile
        time.sleep(0.5) # Aggiunge un ritardo per rispettare il rate limiting di Discogs

        release = collection_item.release

        # --- ESTRAZIONE DATI CON GESTIONE VALORI MANCANTI ---
        try:
            # Unisce più artisti se presenti
            artist_name = ', '.join([artist.name for artist in release.artists])

            # Estrae i generi, gestendo l'assenza
            genres = release.genres if release.genres else ['N/A']

            # Estrae l'etichetta principale e il numero di catalogo
            main_label = release.labels[0] if release.labels else None

            custom_grading_value = 'N/A'
            if grading_field_name:
                # collection_item.data è un dizionario che contiene i campi personalizzati
                # Usiamo .get() per evitare errori se il campo non esiste per un dato articolo
                custom_grading_value = collection_item.data.get(grading_field_name, 'N/A')
                if not custom_grading_value.strip(): # Se il campo esiste ma è vuoto
                    custom_grading_value = 'N/A'
            item_data = {
                'id': release.id, # Usiamo l'ID della release
                'artist': artist_name.replace('&amp;', '&'),
                'title': release.title,
                'label': getattr(main_label, 'name', 'N/A') if main_label else 'N/A',
                'catno': getattr(main_label, 'catno', 'N/A') if main_label else 'N/A',
                'year': release.year if release.year != 0 else 'N/A',
                'country': release.country or 'N/A',
                'genres': genres,
                'custom_grading': custom_grading_value,
                'url': release.url # URL della pagina della release
            }
            
            # Aggiunge l'etichetta al PDF
            create_single_label_pdf(item_data, output_folder, label_width, label_height, logo_width, qr_code_size)
            
            if update_progress_callback:
                progress = (i + 1) / total_items * 100
                message = f"Generata etichetta per: {item_data['title']}"
                update_progress_callback(progress, message)

        except Exception as e:
            error_message = f"Errore su ID {release.id} ({release.title}): {e}"
            if update_progress_callback:
                update_progress_callback(None, error_message)

    return f"Operazione completata. Le etichette sono in '{output_folder}'."
