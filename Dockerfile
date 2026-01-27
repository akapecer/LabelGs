# Usa un'immagine Python leggera
FROM python:3.9-slim

# Imposta la cartella di lavoro
WORKDIR /app

# Copia il file dei requisiti e installa le dipendenze
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copia tutto il resto del codice nella cartella di lavoro
COPY . .

# Crea le cartelle necessarie per evitare errori di permessi
RUN mkdir -p temp_web_output etichette_singole

# Espone la porta 8000 (standard per Gunicorn)
EXPOSE 8000

# Comando di avvio: usa Gunicorn per servire l'app Flask
# 4 worker per gestire più richieste contemporaneamente
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "4", "--timeout", "120", "web_app:app"]