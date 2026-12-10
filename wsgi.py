"""Gunicorn entry point: prepare the database, then serve the Flask app."""
from app import app, init_db

init_db()

__all__ = ["app"]
