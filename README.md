# Student Notes - DevOps Assignment 3 (FA23-BSE-065)

A small Flask web application that stores notes in a PostgreSQL database.

| Part | Technology |
|------|------------|
| Web app | Python 3.12, Flask, Gunicorn (container `notes-app`, port 5000) |
| Database | PostgreSQL 16 (container `notes-db`, volume `notes-data`) |
| Tests | Selenium + pytest in their own Docker image (`selenium-tests/`) |
| CI/CD | Jenkins declarative pipeline (`Jenkinsfile`), started by a GitHub webhook |

Pipeline stages: Code Linting (flake8) -> Code Build -> Containerized Deployment ->
Containerized Selenium Testing (JUnit XML `reports/report.xml`) -> Email Notification.
