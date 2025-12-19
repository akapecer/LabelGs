#!/bin/bash

# Assicura che lo script sia eseguibile. Questo risolve i problemi di permessi
# quando l'app viene zippata da un sistema non-Mac (es. Windows).
chmod +x "$0"

# Esegue tutto in una sub-shell in background per non bloccare l'interfaccia utente di macOS
(
    # Naviga nella cartella principale del progetto, partendo dalla posizione dello script
    # che si trova dentro LabelGs.app/Contents/MacOS/
    cd "$(dirname "$0")/../../.." || exit
    
    # Se l'ambiente virtuale non esiste, lo crea.
    [ ! -d "venv" ] && python3 -m venv venv
    
    # Attiva l'ambiente virtuale
    source venv/bin/activate
    # Assicura che tutte le dipendenze siano installate (pip installerà solo quelle mancanti)
    pip install -r requirements.txt
    # Avvia l'applicazione Python
    python3 app_gui.py
) &