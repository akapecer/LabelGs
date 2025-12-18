#!/bin/bash

# Naviga nella cartella principale del progetto, uscendo dalla struttura .app
cd "$(dirname "$0")/../.."

# Controlla se l'ambiente virtuale esiste. Se non esiste, lo crea e installa le dipendenze
if [ ! -d "venv" ]; then
    python3 -m venv venv
    source venv/bin/activate
    pip install -r requirements.txt
fi

source venv/bin/activate
python3 app_gui.py