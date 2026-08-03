"""
a_00_includes_driver — Initialize the Selenium Firefox WebDriver.

The driver is initialized once and reused by all subsequent modules.
GeckoDriver is resolved from the project root automatically.

Requirements:
    - Firefox must be installed at the default path.
    - geckodriver.exe must be placed in the project root or inside
      a 'geckodriver-v<version>-win64/' subfolder.
    - Download GeckoDriver from: https://github.com/mozilla/geckodriver/releases
"""

import os
import traceback

import selenium
from selenium import webdriver
from selenium.common.exceptions import WebDriverException
from selenium.webdriver.remote.remote_connection import RemoteConnection
from selenium.webdriver.support.ui import WebDriverWait


try:
    driver
    wait
except NameError:
    CURRENT_SCRIPT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    GECKODRIVER_037_PATH = os.path.join(CURRENT_SCRIPT_DIR, "geckodriver-v0.37.0-win64", "geckodriver.exe")
    GECKODRIVER_PATH = (
        GECKODRIVER_037_PATH
        if os.path.exists(GECKODRIVER_037_PATH)
        else os.path.join(CURRENT_SCRIPT_DIR, "geckodriver.exe")
    )
    FIREFOX_BINARY_PATH = r"C:\Program Files\Mozilla Firefox\firefox.exe"

    FFprofile = webdriver.FirefoxProfile()
    FFprofile.DEFAULT_PREFERENCES['frozen']["browser.cache.check_doc_frequency"] = 1
    FFprofile.set_preference("dom.ipc.processCount", 1)
    FFprofile.set_preference("security.sandbox.content.level", 0)
    FFprofile.set_preference("layers.acceleration.disabled", True)
    FFprofile.set_preference("gfx.webrender.force-disabled", True)
    os.environ["MOZ_DISABLE_CONTENT_SANDBOX"] = "1"
    RemoteConnection.set_timeout(300)

    print("Selenium startup debug:")
    print("  Selenium version: " + selenium.__version__)
    print("  Firefox executable: " + FIREFOX_BINARY_PATH)
    print("  Geckodriver path: " + GECKODRIVER_PATH)
    print("  Firefox profile path: " + FFprofile.path)

    try:
        driver = webdriver.Firefox(
            firefox_profile=FFprofile,
            executable_path=GECKODRIVER_PATH,
            service_log_path=os.path.join(CURRENT_SCRIPT_DIR, "geckodriver.log"),
        )
    except WebDriverException:
        print("Current exception stack:")
        traceback.print_exc()
        raise

    driver.implicitly_wait(30)
    driver.maximize_window()
    wait = WebDriverWait(driver, 300)
