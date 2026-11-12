import os
import time
from pathlib import Path
from typing import Dict, Any, Optional

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException

from libs.a_00_includes_config import load_config
from libs.a_00_includes_driver import create_driver, close_driver, get_driver


SCREENSHOT_DIR = Path(r"C:\Users\Admin\.gemini\antigravity-ide\brain\ae55e61e-54cd-4510-aae7-e852d91eedda\screenshots")


class WebGUIVerifier:
    def __init__(self, config=None, username="root", password="opensense"):
        self.config = config or load_config()
        self.base_url = (getattr(self.config, "management_base_url", "") or self.config.api.base_url).rstrip("/")
        self.username = username
        self.password = password
        self.driver = None
        SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)

    def start(self):
        if self.driver is None:
            self.driver = create_driver(self.config)
        return self

    def login(self) -> bool:
        self.start()
        self.driver.get(self.base_url + "/")
        time.sleep(2)
        if "Login" in self.driver.title or "login" in self.driver.current_url.lower():
            try:
                user_input = self.driver.find_element(By.NAME, "usernamefld")
                user_input.clear()
                user_input.send_keys(self.username)
                pass_input = self.driver.find_element(By.NAME, "passwordfld")
                pass_input.clear()
                pass_input.send_keys(self.password)
                self.driver.find_element(By.NAME, "login").click()
                time.sleep(3)
            except Exception:
                pass
        return "Dashboard" in self.driver.title or "dashboard" in self.driver.current_url.lower()

    def verify_page(self, path: str, screenshot_name: str, wait_selector: Optional[str] = None, expected_texts: Optional[list] = None) -> Dict[str, Any]:
        self.login()
        target_url = self.base_url + ("" if path.startswith("/") else "/") + path
        self.driver.get(target_url)
        time.sleep(3)

        if wait_selector:
            try:
                WebDriverWait(self.driver, 10).until(EC.presence_of_element_located((By.CSS_SELECTOR, wait_selector)))
            except TimeoutException:
                pass

        fname = screenshot_name if screenshot_name.endswith(".png") else f"{screenshot_name}.png"
        screenshot_file = SCREENSHOT_DIR / fname
        self.driver.save_screenshot(str(screenshot_file))

        page_source = self.driver.page_source
        body_text = self.driver.find_element(By.TAG_NAME, "body").text if self.driver.find_elements(By.TAG_NAME, "body") else ""

        matches = {}
        if expected_texts:
            for text in expected_texts:
                matches[text] = (text in body_text or text in page_source)

        return {
            "url": self.driver.current_url,
            "title": self.driver.title,
            "screenshot": str(screenshot_file),
            "matches": matches,
            "all_matched": all(matches.values()) if matches else True,
            "body_snippet": body_text[:500],
        }

    def close(self):
        close_driver()
        self.driver = None


def verify_webgui_path(path: str, screenshot_name: str, wait_selector: Optional[str] = None, expected_texts: Optional[list] = None) -> Dict[str, Any]:
    verifier = WebGUIVerifier()
    try:
        return verifier.verify_page(path, screenshot_name, wait_selector, expected_texts)
    finally:
        verifier.close()
