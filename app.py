"""Student Notes - a small Flask web application that stores notes in PostgreSQL."""
import os
import time
import sys
DEBUG_MODE=True

import psycopg2
from flask import Flask, jsonify, redirect, render_template, request, url_for

app = Flask(__name__)

DB_CONFIG = {
    "host": os.environ.get("DB_HOST", "localhost"),
    "port": int(os.environ.get("DB_PORT", "5432")),
    "dbname": os.environ.get("DB_NAME", "notesdb"),
    "user": os.environ.get("DB_USER", "notes"),
    "password": os.environ.get("DB_PASSWORD", "notes"),
}


def get_connection():
    """Open a new connection to the PostgreSQL database server."""
    return psycopg2.connect(**DB_CONFIG)


def init_db(retries=30, delay=2):
    """Create the notes table, waiting for the database container to start."""
    for attempt in range(1, retries + 1):
        try:
            with get_connection() as conn, conn.cursor() as cur:
                cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS notes (
                        id SERIAL PRIMARY KEY,
                        title VARCHAR(100) NOT NULL,
                        body TEXT NOT NULL,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                    """
                )
            print(f"Database ready (attempt {attempt})", flush=True)
            return
        except psycopg2.OperationalError as error:
            print(f"Waiting for database ({attempt}/{retries}): {error}",
                  flush=True)
            time.sleep(delay)
    raise RuntimeError("Database server is not reachable")


@app.route("/")
def index():
    """Show the form and every note stored in the database."""
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT id, title, body, created_at FROM notes ORDER BY id DESC"
        )
        notes = cur.fetchall()
    return render_template("index.html", notes=notes)


@app.route("/add", methods=["POST"])
def add_note():
    """Insert a new note into the database."""
    title = request.form.get("title", "").strip()
    body = request.form.get("body", "").strip()
    if title and body:
        with get_connection() as conn, conn.cursor() as cur:
            cur.execute(
                "INSERT INTO notes (title, body) VALUES (%s, %s)",
                (title, body),
            )
    return redirect(url_for("index"))


@app.route("/delete/<int:note_id>", methods=["POST"])
def delete_note(note_id):
    """Delete one note from the database."""
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("DELETE FROM notes WHERE id = %s", (note_id,))
    return redirect(url_for("index"))


@app.route("/health")
def health():
    """Report whether the application can reach its database server."""
    try:
        with get_connection() as conn, conn.cursor() as cur:
            cur.execute("SELECT version(), COUNT(*) FROM notes")
            version, count = cur.fetchone()
        return jsonify(status="ok", database="connected",
                       db_host=DB_CONFIG["host"], db_version=version,
                       notes=count)
    except psycopg2.Error as error:
        return jsonify(status="error", database=str(error)), 500


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000)
