# Docker image of the Student Notes web application
FROM python:3.12-slim

WORKDIR /app

# install the Python dependencies first so this layer is cached
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# copy the application code
COPY app.py wsgi.py ./
COPY templates/ templates/

# database settings (overridden by docker run -e ...)
ENV DB_HOST=notes-db DB_PORT=5432 DB_NAME=notesdb DB_USER=notes DB_PASSWORD=notes

EXPOSE 5000
# --preload: the database table is created once, before the 2 workers start
CMD ["gunicorn", "--preload", "--bind", "0.0.0.0:5000", "--workers", "2", "--access-logfile", "-", "wsgi:app"]
