import tkinter as tk
from tkinter import ttk, messagebox
import threading
import itertools
from PIL import Image, ImageTk # Importa i componenti necessari da Pillow

# Importa le funzioni dal nostro file di logica
import core_logic

class App:
    def __init__(self, root):
        self.root = root
        self.root.title("LabelGs")
        self.root.geometry("500x500")

        # Imposta l'icona della finestra
        try:
            # Usa Pillow per caricare l'immagine in modo corretto
            img = Image.open('logo-labelgs.png') # Usa il nome corretto del file icona
            icon = ImageTk.PhotoImage(img)
            self.root.iconphoto(True, icon)
        except (FileNotFoundError, tk.TclError) as e:
            # Gestisce il caso in cui il file logo.png non sia presente
            print(f"Attenzione: file 'logo-labelgs.png' non trovato o errore di caricamento ({e}). Verrà usata l'icona predefinita.")

        # --- Variabili di stato ---
        self.items_to_process = []
        self.collection_folder = None
        self.is_processing = False # Rinominato per chiarezza

        # --- Creazione Widget ---
        main_frame = ttk.Frame(root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)

        # Sezione Stampa Recenti
        recent_frame = ttk.LabelFrame(main_frame, text="Stampa Recenti", padding="10")
        recent_frame.pack(fill=tk.X, pady=5)
        ttk.Label(recent_frame, text="Numero di dischi:").pack(side=tk.LEFT, padx=5)
        self.recent_entry = ttk.Entry(recent_frame, width=10)
        self.recent_entry.pack(side=tk.LEFT, padx=5)
        self.print_recent_button = ttk.Button(recent_frame, text="Stampa Recenti", command=self.print_recent)
        self.print_recent_button.pack(side=tk.LEFT, padx=5)

        # Sezione Filtra per Genere
        genre_frame = ttk.LabelFrame(main_frame, text="Filtra per Genere", padding="10")
        genre_frame.pack(fill=tk.X, pady=5)
        ttk.Label(genre_frame, text="Genere:").pack(side=tk.LEFT, padx=5)
        self.genre_entry = ttk.Entry(genre_frame, width=20)
        self.genre_entry.pack(side=tk.LEFT, padx=5)
        self.print_genre_button = ttk.Button(genre_frame, text="Filtra e Stampa", command=self.print_genre)
        self.print_genre_button.pack(side=tk.LEFT, padx=5)

        # Sezione Stampa Tutto
        all_frame = ttk.LabelFrame(main_frame, text="Stampa Tutto", padding="10")
        all_frame.pack(fill=tk.X, pady=5)
        self.print_all_button = ttk.Button(all_frame, text="Stampa Tutta la Collezione", command=self.print_all)
        self.print_all_button.pack(fill=tk.X)

        # Sezione Rimozione
        remove_frame = ttk.LabelFrame(main_frame, text="Rimuovi Disco Venduto", padding="10")
        remove_frame.pack(fill=tk.X, pady=5)
        ttk.Label(remove_frame, text="ID del disco:").pack(side=tk.LEFT, padx=5)
        self.remove_entry = ttk.Entry(remove_frame, width=15)
        self.remove_entry.pack(side=tk.LEFT, padx=5)
        self.remove_button = ttk.Button(remove_frame, text="Rimuovi dalla Collezione", command=self.remove_item)
        self.remove_button.pack(side=tk.LEFT, padx=5)

        # --- Sezione Configurazione Dimensioni Etichetta ---
        config_frame = ttk.LabelFrame(main_frame, text="Configurazione Dimensioni Etichetta (mm)", padding="10")
        config_frame.pack(fill=tk.X, pady=5)

        # Larghezza Etichetta
        ttk.Label(config_frame, text="Larghezza Etichetta:").grid(row=0, column=0, sticky="w", padx=5, pady=2)
        self.label_width_entry = ttk.Entry(config_frame, width=8)
        self.label_width_entry.insert(0, "90") # Valore di default
        self.label_width_entry.grid(row=0, column=1, sticky="w", padx=5, pady=2)

        # Altezza Etichetta
        ttk.Label(config_frame, text="Altezza Etichetta:").grid(row=0, column=2, sticky="w", padx=5, pady=2)
        self.label_height_entry = ttk.Entry(config_frame, width=8)
        self.label_height_entry.insert(0, "38") # Valore di default
        self.label_height_entry.grid(row=0, column=3, sticky="w", padx=5, pady=2)

        # Larghezza Logo
        ttk.Label(config_frame, text="Larghezza Logo:").grid(row=1, column=0, sticky="w", padx=5, pady=2)
        self.logo_width_entry = ttk.Entry(config_frame, width=8)
        self.logo_width_entry.insert(0, "15") # Valore di default
        self.logo_width_entry.grid(row=1, column=1, sticky="w", padx=5, pady=2)

        # Dimensione QR Code
        ttk.Label(config_frame, text="Dimensione QR Code:").grid(row=1, column=2, sticky="w", padx=5, pady=2)
        self.qr_code_size_entry = ttk.Entry(config_frame, width=8)
        self.qr_code_size_entry.insert(0, "18") # Valore di default
        self.qr_code_size_entry.grid(row=1, column=3, sticky="w", padx=5, pady=2)

        config_frame.columnconfigure(0, weight=1)

        # --- Area di Stato e Progresso ---
        status_frame = ttk.Frame(main_frame, padding="10")
        status_frame.pack(fill=tk.BOTH, expand=True)
        self.status_label = ttk.Label(status_frame, text="Pronto. Clicca un'azione per iniziare.")
        self.status_label.pack(anchor="w")
        self.progress_bar = ttk.Progressbar(status_frame, orient="horizontal", mode="determinate")
        self.progress_bar.pack(fill=tk.X, pady=5)

        # Carica la collezione all'avvio
        self.root.after(100, self.load_collection) # Carica dopo un breve ritardo per permettere alla GUI di avviarsi

    def set_ui_state(self, enabled):
        """Abilita o disabilita i pulsanti durante l'elaborazione."""
        state = tk.NORMAL if enabled else tk.DISABLED
        self.print_recent_button.config(state=state)
        self.print_genre_button.config(state=state)
        self.print_all_button.config(state=state)
        self.remove_button.config(state=state)
        self.is_processing = not enabled

    def update_status(self, progress, message):
        """Aggiorna la barra di progresso e il messaggio di stato dal thread."""
        if progress is not None:
            self.progress_bar['value'] = progress if progress <= 100 else 100 # Assicura che il valore non superi 100
        self.status_label.config(text=message)

    def load_collection(self):
        """Carica la collezione di Discogs in un thread separato per non bloccare la GUI."""
        self.set_ui_state(False)
        self.status_label.config(text="Connessione a Discogs in corso...")
        threading.Thread(target=self._load_collection_worker, daemon=True).start()

    def _load_collection_worker(self):
        try:
            self.items_to_process, self.collection_folder, username = core_logic.get_discogs_collection()
            message = f"Connesso come '{username}'. Trovati {len(self.items_to_process)} dischi. Pronto."
            self.root.after(0, self.update_status, 100, message)
        except Exception as e:
            messagebox.showerror("Errore di Connessione", str(e))
            self.root.after(0, self.update_status, 0, "Errore. Riavvia il programma.")
        finally:
            self.root.after(0, self.set_ui_state, True)

    def start_generation(self, items_to_print):
        """Avvia la generazione delle etichette in un thread, passando le dimensioni."""
        if self.is_processing: return
        if not items_to_print:
            messagebox.showwarning("Nessun Disco", "Nessun disco da stampare per la selezione corrente.")
            return

        try:
            label_width = int(self.label_width_entry.get())
            label_height = int(self.label_height_entry.get())
            logo_width = int(self.logo_width_entry.get())
            qr_code_size = int(self.qr_code_size_entry.get())
            if not all([label_width > 0, label_height > 0, logo_width > 0, qr_code_size > 0]):
                raise ValueError("Le dimensioni devono essere numeri positivi.")
        except ValueError as e:
            messagebox.showerror("Errore di Input", f"Controlla le dimensioni inserite: {e}")
            return

        self.set_ui_state(False)
        self.progress_bar['value'] = 0
        # Inizializza la barra di progresso con il numero totale di elementi
        self.progress_bar['maximum'] = len(items_to_print)
        self.status_label.config(text=f"Inizio generazione di {len(items_to_print)} etichette...")
        
        def worker(lw, lh, logow, qrs):
            result_message = core_logic.generate_labels(
                items_to_print, 
                lw, 
                lh, 
                logow, 
                qrs, 
                lambda p, m: self.root.after(0, self.update_status, p, m)
            )
            self.root.after(0, self.set_ui_state, True)
            messagebox.showinfo("Operazione Completata", result_message)

        threading.Thread(target=worker, args=(label_width, label_height, logo_width, qr_code_size), daemon=True).start()

    def print_recent(self):
        try:
            num_recent = int(self.recent_entry.get())
            items = list(itertools.islice(self.items_to_process, num_recent))
            self.start_generation(items)
        except ValueError:
            messagebox.showerror("Input non valido", "Inserisci un numero valido.")

    def print_genre(self):
        genre = self.genre_entry.get().strip().lower()
        if not genre:
            messagebox.showerror("Input non valido", "Inserisci un genere.")
            return
        
        items = [item for item in self.items_to_process if item.release.genres and genre in [g.lower() for g in item.release.genres]]
        self.start_generation(items)

    def print_all(self):
        self.start_generation(list(self.items_to_process))

    def remove_item(self):
        if self.is_processing: return
        try:
            item_id = int(self.remove_entry.get())
            
            item_to_remove = next((item for item in self.items_to_process if item.id == item_id), None)
            if not item_to_remove:
                messagebox.showerror("Errore", f"Nessun disco con ID {item_id} trovato.")
                return

            if messagebox.askyesno("Conferma Rimozione", f"Sei sicuro di voler rimuovere '{item_to_remove.release.title}' dalla tua collezione? L'azione è irreversibile."):
                self.set_ui_state(False)
                self.status_label.config(text=f"Rimozione di '{item_to_remove.release.title}' in corso...")
                
                def worker():
                    result = core_logic.remove_item_from_collection(self.collection_folder, self.items_to_process, item_id)
                    messagebox.showinfo("Risultato Rimozione", result)
                    # Ricarica la collezione per aggiornare lo stato
                    self.load_collection()

                threading.Thread(target=worker, daemon=True).start()

        except ValueError:
            messagebox.showerror("Input non valido", "Inserisci un ID numerico valido.")

if __name__ == "__main__":
    root = tk.Tk()
    app = App(root)
    root.mainloop()