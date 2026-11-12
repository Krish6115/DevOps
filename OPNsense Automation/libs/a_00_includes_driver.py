from typing import Optional

from selenium import webdriver
from selenium.common.exceptions import WebDriverException
from selenium.webdriver.firefox.firefox_binary import FirefoxBinary
from selenium.webdriver.support.ui import WebDriverWait


_driver = None
_wait = None


class DriverError(RuntimeError):
    pass


def create_driver(config):
    global _driver, _wait
    if _driver is not None:
        return _driver
    if not config.selenium.enabled:
        raise DriverError("Selenium is disabled in config.ini; enable [selenium] only for GUI fallback or bootstrap")
    try:
        from selenium.webdriver.firefox.options import Options
        options = Options()
        if config.selenium.firefox_binary:
            options.binary_location = config.selenium.firefox_binary
        if config.selenium.headless:
            options.add_argument("-headless")
        options.accept_insecure_certs = True
        options.set_preference("browser.cache.check_doc_frequency", 1)
        kwargs = {"options": options}
        if config.selenium.geckodriver:
            kwargs["executable_path"] = config.selenium.geckodriver
        _driver = webdriver.Firefox(**kwargs)
        _driver.implicitly_wait(config.selenium.implicit_wait)
        _wait = WebDriverWait(_driver, config.selenium.timeout)
        return _driver
    except WebDriverException as exc:
        raise DriverError("Unable to start Firefox/GeckoDriver: " + str(exc))


def get_driver():
    if _driver is None:
        raise DriverError("Selenium driver has not been created. Call create_driver(config) explicitly.")
    return _driver


def get_wait(config=None):
    global _wait
    if _wait is not None:
        return _wait
    if _driver is None:
        raise DriverError("Selenium wait requested before driver creation")
    timeout = config.selenium.timeout if config is not None else 60
    _wait = WebDriverWait(_driver, timeout)
    return _wait


def close_driver():
    global _driver, _wait
    if _driver is not None:
        try:
            _driver.quit()
        finally:
            _driver = None
            _wait = None
