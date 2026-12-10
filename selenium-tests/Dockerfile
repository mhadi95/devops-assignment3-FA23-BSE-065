# Docker image with the Selenium test cases and everything they need
FROM python:3.12-slim

# Chromium browser and the matching ChromeDriver
RUN apt-get update \
    && apt-get install -y --no-install-recommends chromium chromium-driver \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /tests
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY test_notes_app.py .

# JUnit XML report is written to /tests/reports/report.xml (mounted from Jenkins)
ENV BASE_URL=http://notes-app:5000
CMD ["pytest", "-v", "-p", "no:cacheprovider", "--junitxml=/tests/reports/report.xml", "test_notes_app.py"]
