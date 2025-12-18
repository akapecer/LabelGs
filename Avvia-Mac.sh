#!/bin/bash

# Esegue tutto in una sub-shell in background per non bloccare l'UI
(
    # Naviga nella cartella principale del progetto, partendo dalla posizione dello script
    cd "$(dirname "$0")/../../.." || exit
    
    # Se l'ambiente virtuale non esiste, lo crea.
    [ ! -d "venv" ] && python3 -m venv venv
    
    # Attiva l'ambiente virtuale e avvia l'applicazione Python
    source venv/bin/activate
    # Assicura che tutte le dipendenze siano installate (pip installerà solo quelle mancanti)
    pip install -r requirements.txt
    python3 app_gui.py
) &