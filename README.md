# LabelGs: Generatore di Etichette per Vinili

Questo script permette di generare etichette in formato PDF per i vinili presenti nella tua collezione di Discogs.

## Installazione e Uso

Segui questi 3 semplici passaggi.

### Passaggio 1: Installa Python (da fare solo una volta)

Se non hai mai installato Python, scaricalo dal sito ufficiale e installalo.
- **Link per il download**: [python.org/downloads](https://www.python.org/downloads/)
- **Per Windows**: Durante l'installazione, **spunta la casella "Add Python to PATH"**.
- **Per Mac**: Scarica il pacchetto di installazione (`.pkg`) e avvialo. Segui le istruzioni a schermo. L'installazione è standard e non richiede configurazioni particolari.

### Passaggio 2: Configura lo Script

Apri il file `config.ini` con un editor di testo (come Blocco Note o TextEdit) e compila i seguenti campi:

1.  **`user_token`**: Inserisci il tuo token personale di Discogs. Puoi generarlo andando su `Impostazioni > Sviluppatori` sul sito di Discogs.
2.  **`grading_custom_field_name`**: Inserisci il nome esatto del campo personalizzato che usi nella tua collezione Discogs per indicare il grading (es. `Grading`, `Condizione`, ecc.). Se non lo usi, puoi lasciare il valore predefinito.

Dopo aver inserito le tue informazioni, **salva il file e chiudilo**.

### Passaggio 3: Avvia lo Script

Fai semplicemente doppio clic sul file corrispondente al tuo sistema operativo:
- **Per Windows**: Fai doppio clic sul collegamento **"LabelGs"** con l'icona personalizzata.
- **Per Mac**: Fai doppio clic sull'applicazione **"LabelGs.app"**. La prima volta, potrebbe essere necessario fare clic con il tasto destro e scegliere "Apri".

Si aprirà un'interfaccia grafica semplice e intuitiva da cui potrai:
- **Stampare gli ultimi dischi aggiunti**: Inserisci un numero e clicca "Stampa Recenti".
- **Filtrare per genere**: Scrivi un genere e clicca "Filtra e Stampa".
- **Stampare tutta la collezione**: Clicca il pulsante "Stampa Tutta la Collezione".
- **Rimuovere un disco venduto**: Inserisci l'ID del disco (che trovi sull'etichetta) e clicca "Rimuovi".

**Nota**: La prima volta che avvii lo script, l'installazione automatica potrebbe richiedere qualche minuto. Dalle volte successive, l'avvio sarà immediato.

---

### Risoluzione Problemi (Solo per Utenti Mac)

Se, dopo aver fatto clic con il tasto destro e scelto "Apri", visualizzi ancora un messaggio di errore che indica che l'applicazione è "danneggiata" o "incompleta", segui questi passaggi per autorizzarla manualmente:

1.  Apri l'applicazione **Terminale** (la trovi in `Applicazioni > Utility`).
2.  Scrivi `chmod +x ` nel terminale (con uno spazio alla fine) ma **non premere Invio**.
3.  Apri la cartella del progetto e naviga fino a `LabelGs.app/Contents/MacOS/`.
4.  **Trascina** il file `LabelGs` (quello senza estensione) dalla cartella `MacOS` direttamente nella finestra del Terminale. Il percorso completo del file apparirà automaticamente.
5.  Ora premi **Invio** nel Terminale.

Chiudi il Terminale e prova a riavviare `LabelGs.app`. Ora si aprirà correttamente.

Al termine, troverai tutte le etichette salvate come file PDF separati nella cartella `etichette_singole`.