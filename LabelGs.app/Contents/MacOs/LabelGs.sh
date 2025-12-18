#!/bin/bash

# Esegue tutto in una sub-shell in background per non bloccare l'UI
(
    # Naviga nella cartella principale del progetto, partendo dalla posizione dello script
    cd "$(dirname "$0")/../../.." || exit
    
    # Se l'ambiente virtuale non esiste, lo crea e installa le dipendenze
    [ ! -d "venv" ] && python3 -m venv venv && source venv/bin/activate && pip install -r requirements.txt
    
    # Attiva l'ambiente virtuale e avvia l'applicazione Python
    source venv/bin/activate
    python3 app_gui.py
) &