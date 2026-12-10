"""Selenium test cases for the Student Notes web application."""
import os
import uuid

import pytest
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

BASE_URL = os.environ.get("BASE_URL", "http://notes-app:5000")


@pytest.fixture
def driver():
    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1280,900")
    browser = webdriver.Chrome(service=Service("/usr/bin/chromedriver"),
                               options=options)
    browser.implicitly_wait(5)
    yield browser
    browser.quit()


def test_home_page_loads(driver):
    """TC1: the home page opens with the right title, heading and form."""
    driver.get(BASE_URL + "/")
    assert "Student Notes" in driver.title
    assert driver.find_element(By.ID, "heading").text == "Student Notes"
    assert driver.find_element(By.ID, "title").is_displayed()
    assert driver.find_element(By.ID, "body").is_displayed()
    assert driver.find_element(By.ID, "add-btn").text == "Add Note"


def test_add_note_is_saved_in_database(driver):
    """TC2: a note added through the form is stored and still shown after a reload."""
    title = "Selenium note " + uuid.uuid4().hex[:6]
    driver.get(BASE_URL + "/")
    driver.find_element(By.ID, "title").send_keys(title)
    driver.find_element(By.ID, "body").send_keys("Added by an automated Selenium test.")
    driver.find_element(By.ID, "add-btn").click()
    WebDriverWait(driver, 10).until(
        EC.text_to_be_present_in_element((By.ID, "notes"), title))

    driver.refresh()  # data must come back from PostgreSQL, not from the page
    titles = [e.text for e in driver.find_elements(By.CLASS_NAME, "note-title")]
    assert title in titles


def test_delete_note(driver):
    """TC3: a note can be deleted and disappears from the list."""
    title = "Delete me " + uuid.uuid4().hex[:6]
    driver.get(BASE_URL + "/")
    driver.find_element(By.ID, "title").send_keys(title)
    driver.find_element(By.ID, "body").send_keys("This note will be deleted.")
    driver.find_element(By.ID, "add-btn").click()
    note = WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.XPATH, f"//h3[text()='{title}']/..")))
    note.find_element(By.CLASS_NAME, "delete-btn").click()
    WebDriverWait(driver, 10).until(EC.staleness_of(note))  # page reloaded
    titles = [e.text for e in driver.find_elements(By.CLASS_NAME, "note-title")]
    assert title not in titles


def test_health_shows_database_connected(driver):
    """TC4: the /health endpoint confirms the app can reach the database container."""
    driver.get(BASE_URL + "/health")
    text = driver.find_element(By.TAG_NAME, "body").text
    assert '"database": "connected"' in text or '"database":"connected"' in text
    assert "PostgreSQL" in text
