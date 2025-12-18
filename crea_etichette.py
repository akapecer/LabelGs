import discogs_client
import qrcode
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

# Dimensioni in millimetri (mm)
LABEL_WIDTH = 90
LABEL_HEIGHT = 38 # Aggiornato come richiesto (3.8 cm)
PAGE_WIDTH_A4 = 210
PAGE_HEIGHT_A4 = 297
MARGIN_TOP = (PAGE_HEIGHT_A4 - (8 * LABEL_HEIGHT)) / 2
MARGIN_LEFT = (PAGE_WIDTH_A4 - (2 * LABEL_WIDTH)) / 2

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

    def add_label(self, item_data, start_x=0, start_y=0):
        """
        Aggiunge una singola etichetta alla pagina corrente.
        start_x e start_y definiscono il punto di partenza del disegno.
        """
        x = start_x
        y = start_y

        # --- DISEGNA IL BORDO DELL'ETICHETTA (opzionale, utile per il debug) ---
        self.set_draw_color(200, 200, 200) # Grigio chiaro
        self.rect(x, y, LABEL_WIDTH, LABEL_HEIGHT)

        # --- 1. INSERISCI LOGO E QR CODE IN BASSO A DESTRA, AFFIANCATI ---
        qr_size = 18
        logo_w = 15
        
        # Posiziona il QR Code
        qr_code_path = self._generate_qr_code(item_data['url'], item_data['id'])
        if qr_code_path:
            self.image(qr_code_path, x + LABEL_WIDTH - qr_size - 2, y + LABEL_HEIGHT - qr_size - 2, qr_size)
            os.remove(qr_code_path) # Rimuovi il file temporaneo del QR code

        # Posiziona il Logo alla sinistra del QR Code
        try:
            logo_path = LOGO_FILE
            if os.path.exists(logo_path):
                with Image.open(logo_path) as img:
                    img_w, img_h = img.size
                    aspect_ratio = img_h / img_w
                    logo_h = logo_w * aspect_ratio
                    # Calcola la y per allineare il logo in basso
                    self.image(logo_path, x + LABEL_WIDTH - qr_size - logo_w - 4, y + LABEL_HEIGHT - logo_h - 2, logo_w)
            else:
                print(f"Attenzione: File logo '{LOGO_FILE}' non trovato. L'area del logo rimarrà vuota.")
        except Exception as e:
            print(f"\nAttenzione: Errore durante l'inserimento del logo: {e}")

        # --- 3. INSERISCI TESTI ---
        current_y = y + 2 # Inizio del blocco di testo

        # Artista e Titolo
        self.set_xy(x + 2, current_y)
        self.set_font('DejaVu', 'B', 9) # Usa il font Unicode
        
        # Artista e Titolo (tronca se troppo lungo)
        artist_title = f"{item_data['artist']} - {item_data['title']}"
        self.multi_cell(LABEL_WIDTH - 28, 4, artist_title, align='L') # multi_cell non ha ln
        current_y = self.get_y() + 1 # Spazio dopo Artista/Titolo

        # Label, Catno, Anno, Paese
        self.set_xy(x + 3, current_y)
        self.set_font('DejaVu', '', 8) # Usa il font Unicode
        details = f"{item_data['label']} ({item_data['catno']}) - {item_data['year']}, {item_data['country']}"
        self.cell(LABEL_WIDTH - 28, 4, details, new_x=XPos.LMARGIN, new_y=YPos.NEXT, align='L') # Aggiornato per deprecation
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
        self.set_xy(x + 3, y + LABEL_HEIGHT - 7)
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

def create_single_label_pdf(item_data, output_folder):
    pdf = PDF(orientation='P', unit='mm', format=(LABEL_WIDTH, LABEL_HEIGHT))
    pdf.add_page()
    pdf.set_left_margin(0)
    pdf.set_right_margin(0)
    pdf.set_top_margin(0)
    pdf.set_auto_page_break(auto=False, margin=0) # Disattiva i margini e il page break automatico
    pdf.add_label(item_data, start_x=0, start_y=0) # Disegna partendo da (0,0)
    filename = sanitize_filename(f"{item_data['artist']} - {item_data['title']} - {item_data['id']}") + ".pdf"
    pdf.output(os.path.join(output_folder, filename))

def get_filtered_items(all_items):
    """
    Mostra un menu all'utente per filtrare la lista di articoli da stampare.
    """
    print("\n--- Opzioni di Stampa ---")
    print("1. Stampa etichette per TUTTI i dischi")
    print("2. Stampa etichette solo per gli ULTIMI dischi aggiunti")
    print("3. Filtra per GENERE musicale")
    print("4. Rimuovi un disco VENDUTO dalla collezione")
    print("5. Esci dal programma")

    while True:
        choice = input("Scegli un'opzione (1-5): ").strip()
        if choice == '1':
            return all_items

        elif choice == '2':
            while True:
                try:
                    num_recent = int(input("Quanti dischi recenti vuoi stampare? "))
                    # La collezione è già ordinata per data di aggiunta decrescente
                    return list(itertools.islice(all_items, num_recent))
                except ValueError:
                    print("Errore: Inserisci un numero valido.")

        elif choice == '3':
            filter_genre = input("Inserisci il genere per cui filtrare (es. Rock, Funk, Electronic): ").strip().lower()
            if not filter_genre:
                print("Nessun genere inserito, ritorno al menu.")
                continue
            
            # Filtra la lista
            filtered_list = [
                item for item in all_items 
                if item.release.genres and filter_genre in [g.lower() for g in item.release.genres]
            ]
            
            if not filtered_list:
                print(f"Nessun disco trovato per il genere '{filter_genre}'. Ritorno al menu.")
                continue
            
            return filtered_list

        elif choice == '4':
            # Restituisce un valore speciale per indicare l'azione di rimozione
            return 'REMOVE_ITEM_ACTION'

        elif choice == '5':
            print("Uscita dal programma.")
            exit()
        else:
            print("Scelta non valida. Riprova.")

def main():
    """
    Funzione principale che orchestra il processo.
    """
    from tqdm import tqdm # Importa tqdm qui per evitare dipendenze non necessarie se lo script fallisce prima
    print("Avvio dello script per la generazione di etichette...")

    # Cartella per i file singoli
    output_folder = 'etichette_singole'

    if not DISCOGS_USER_TOKEN or DISCOGS_USER_TOKEN == 'IL_TUO_USER_TOKEN':
        print("Errore: Il token utente di Discogs non è stato impostato nel file 'config.ini'.")
        return

    global GRADING_CUSTOM_FIELD_NAME
    try:
        GRADING_CUSTOM_FIELD_NAME = config.get('collection', 'grading_custom_field_name')
    except (configparser.NoSectionError, configparser.NoOptionError) as e:
        print(f"Attenzione: Chiave '{e.option}' non trovata nella sezione '[{e.section}]' del config. Assicurati che sia presente se vuoi usare il grading personalizzato.")
        return

    # --- CONNESSIONE A DISCOGS E RECUPERO INVENTARIO ---
    try:
        client = discogs_client.Client('LabelGenerator/0.1', user_token=DISCOGS_USER_TOKEN)
        me = client.identity()
        # Modifica: Accedi alla cartella principale della collezione (cartella 0 = "All")
        collection_folder = me.collection_folders[0]
        items_to_process = collection_folder.releases
        print(f"Connesso a Discogs come '{me.username}'. Trovati {len(items_to_process)} articoli nella collezione.")
    except Exception as e:
        print(f"Errore fatale: Impossibile connettersi a Discogs o recuperare l'inventario. Controlla il token. Dettagli: {e}")
        return

    if not items_to_process:
        print("Nessun articolo trovato nella collezione. Uscita.")
        return

    # --- FILTRO DEGLI ARTICOLI ---
    action_result = get_filtered_items(items_to_process)
    
    # Gestisce l'azione di rimozione
    if action_result == 'REMOVE_ITEM_ACTION':
        while True:
            try:
                release_id_to_remove = int(input("Inserisci l'ID del disco da rimuovere (o 0 per tornare al menu): ").strip())
                if release_id_to_remove == 0:
                    main() # Riavvia la funzione main per mostrare di nuovo il menu
                    return
                
                # L'API richiede l'instance_id, non il release_id. Dobbiamo trovarlo.
                item_to_remove = next((item for item in items_to_process if item.id == release_id_to_remove), None)

                if item_to_remove:
                    print(f"Trovato: {item_to_remove.release.title}. Confermi la rimozione dalla collezione? (s/n)")
                    confirm = input().strip().lower()
                    if confirm == 's':
                        collection_folder.delete(item_to_remove)
                        print("Disco rimosso con successo!")
                        break
                else:
                    print(f"Errore: Nessun disco con ID {release_id_to_remove} trovato nella tua collezione.")
            except ValueError:
                print("Errore: Inserisci un ID numerico valido.")
        return # Termina lo script dopo la rimozione

    items_to_print = action_result
    print(f"\nPerfetto! Verranno generate {len(items_to_print)} etichette.")
    # Attendi un secondo per dare tempo di leggere il messaggio
    time.sleep(1)

    # Crea la cartella di output se non esiste
    os.makedirs(output_folder, exist_ok=True)
    print("Inizio elaborazione articoli e creazione etichette...")
    
    # Itera su ogni articolo dell'inventario
    for collection_item in tqdm(items_to_print, desc="Elaborazione articoli"):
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
            if GRADING_CUSTOM_FIELD_NAME:
                # collection_item.data è un dizionario che contiene i campi personalizzati
                # Usiamo .get() per evitare errori se il campo non esiste per un dato articolo
                custom_grading_value = collection_item.data.get(GRADING_CUSTOM_FIELD_NAME, 'N/A')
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
            create_single_label_pdf(item_data, output_folder)

        except Exception as e:
            tqdm.write(f"Errore durante l'elaborazione dell'articolo ID {release.id} ({release.title}). Sarà saltato. Dettagli: {e}")

    print(f"\nOperazione completata con successo!")
    print(f"Le etichette singole sono state salvate nella cartella: '{output_folder}'")

if __name__ == '__main__':
    main()
