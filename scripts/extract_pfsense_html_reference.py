"""
Build the rendered pfSense CE 2.8.1 HTML reference library.

Default behavior launches Firefox, opens pfSense, pauses for one manual login,
then reuses that same authenticated browser session for the full extraction.
"""

import argparse
import csv
import json
import os
import re
import sys
import time
import traceback
from collections import OrderedDict
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urljoin, urlparse, urlunparse

from selenium.common.exceptions import TimeoutException, WebDriverException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as ec
from selenium.webdriver.support.ui import WebDriverWait


SCRIPT_DIR = Path(__file__).resolve().parent
OLD_ROOT = SCRIPT_DIR / "libs" / "html reference" / "pfSense_2.3.5_HTML"
NEW_ROOT = SCRIPT_DIR / "libs" / "html reference" / "pfSense_2.8.1_HTML"
OLD_MANIFEST = OLD_ROOT / "_manifest.csv"
NEW_MANIFEST = NEW_ROOT / "_manifest.csv"
REPORT_JSON = NEW_ROOT / "_extraction_report.json"
DEFAULT_TIMEOUT = 90


class LinkParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() != "a":
            return
        attr_map = dict(attrs)
        href = attr_map.get("href")
        if href:
            self.links.append(href)


def load_project_config():
    os.chdir(str(SCRIPT_DIR))
    if str(SCRIPT_DIR) not in sys.path:
        sys.path.insert(0, str(SCRIPT_DIR))
    from libs.a_00_includes_config import (  # pylint: disable=import-error
        CaptivePortalZoneName,
        LANInterfaceIP,
        LANInterfacePort,
        WANInterfaceIDs,
    )

    return {
        "LANInterfaceIP": LANInterfaceIP,
        "LANInterfacePort": LANInterfacePort,
        "WANInterfaceIDs": [item.lower() for item in WANInterfaceIDs if item],
        "CaptivePortalZoneName": CaptivePortalZoneName,
    }


def build_base_url(config, override):
    if override:
        return override.rstrip("/")
    host = str(config["LANInterfaceIP"]).strip()
    return "http://{}".format(host)


def endpoint_to_filename(endpoint):
    parsed = urlparse(endpoint)
    name = parsed.path.lstrip("/").replace("/", "__")
    if not name:
        name = "index.php"
    if parsed.query:
        name += "_" + parsed.query.replace("&", "_").replace("?", "_").replace("/", "__")
    return name + ".html"


def normalize_endpoint(endpoint):
    if not endpoint:
        return "/"
    parsed = urlparse(endpoint)
    path = parsed.path or "/"
    query_pairs = parse_qsl(parsed.query, keep_blank_values=True)
    query = urlencode(query_pairs, doseq=True, safe="/")
    return urlunparse(("", "", path, "", query, ""))


def replace_query_value(endpoint, key, value):
    parsed = urlparse(endpoint)
    pairs = parse_qsl(parsed.query, keep_blank_values=True)
    changed = False
    new_pairs = []
    for pair_key, pair_value in pairs:
        if pair_key == key and pair_value == "":
            new_pairs.append((pair_key, value))
            changed = True
        else:
            new_pairs.append((pair_key, pair_value))
    if not changed:
        return None
    return urlunparse(("", "", parsed.path, "", urlencode(new_pairs, doseq=True, safe="/"), ""))


def load_manifest():
    if not OLD_MANIFEST.exists():
        raise FileNotFoundError("Old manifest not found: {}".format(OLD_MANIFEST))

    records = []
    with OLD_MANIFEST.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            endpoint = normalize_endpoint(row.get("endpoint", ""))
            filename = row.get("filename") or endpoint_to_filename(endpoint)
            records.append(
                {
                    "endpoint": endpoint,
                    "filename": filename,
                    "old_title": row.get("title", ""),
                    "old_status": row.get("status", ""),
                    "source": "old_manifest",
                }
            )
    return records


def discover_script_endpoint_hints():
    endpoints = set()
    pattern = re.compile(r"/[A-Za-z0-9_./-]+\.php(?:\?[A-Za-z0-9_./=&-]*)?")
    for folder_name in ("libs_older_version", "libs"):
        folder = SCRIPT_DIR / folder_name
        if not folder.exists():
            continue
        for path in folder.glob("*.py"):
            text = path.read_text(encoding="utf-8", errors="ignore")
            for match in pattern.finditer(text):
                endpoints.add(normalize_endpoint(match.group(0)))
    return endpoints


def merge_records(manifest_records, script_hints, include_script_only=False):
    records_by_filename = OrderedDict()
    duplicate_count = 0

    for row in manifest_records:
        filename = row["filename"]
        if filename in records_by_filename:
            duplicate_count += 1
            continue
        row["used_by_script_hint"] = row["endpoint"] in script_hints
        records_by_filename[filename] = row

    if include_script_only:
        for endpoint in sorted(script_hints):
            parsed = urlparse(endpoint)
            if not parsed.path.startswith("/") or parsed.path.count("/") > 1:
                continue
            filename = endpoint_to_filename(endpoint)
            if filename in records_by_filename:
                continue
            records_by_filename[filename] = {
                "endpoint": endpoint,
                "filename": filename,
                "old_title": "",
                "old_status": "",
                "source": "script_hint",
                "used_by_script_hint": True,
            }

    return list(records_by_filename.values()), duplicate_count


def get_driver_from_project():
    os.chdir(str(SCRIPT_DIR))
    if str(SCRIPT_DIR) not in sys.path:
        sys.path.insert(0, str(SCRIPT_DIR))
    from libs.a_00_includes_driver import driver  # pylint: disable=import-error

    return driver


def wait_for_manual_login(driver, base_url):
    if not getattr(driver, "session_id", None):
        raise RuntimeError("Selenium driver is not valid; no active session_id is present.")

    driver.get(base_url + "/")
    wait_for_rendered_page(driver, DEFAULT_TIMEOUT)
    print("")
    print("Please login to pfSense manually.")
    print("After login, navigate to the Dashboard.")
    input("Press ENTER here to continue.")

    wait_for_rendered_page(driver, DEFAULT_TIMEOUT)
    html = rendered_dom(driver)
    if is_login_dom(html):
        raise RuntimeError("Login page is still displayed. Please run again and press ENTER after Dashboard loads.")
    print("Driver verified. Current page: {}".format(driver.current_url))


def wait_for_rendered_page(driver, timeout):
    wait = WebDriverWait(driver, timeout)
    wait.until(lambda drv: drv.execute_script("return document.readyState") == "complete")
    wait.until(ec.presence_of_element_located((By.TAG_NAME, "body")))
    try:
        wait.until(
            lambda drv: drv.execute_script(
                "return !window.jQuery || (jQuery.active === 0 && jQuery(':animated').length === 0)"
            )
        )
    except WebDriverException:
        pass
    time.sleep(0.4)


def rendered_dom(driver):
    return driver.execute_script("return document.documentElement.outerHTML;")


def is_login_dom(html):
    lowered = html.lower()
    return "usernamefld" in lowered and "passwordfld" in lowered


def is_missing_dom(driver, html):
    title = (driver.title or "").lower()
    lowered = html.lower()
    return "404 not found" in title or "404 not found" in lowered or "not found on this server" in lowered


def collect_current_links(driver, base_url):
    html = rendered_dom(driver)
    parser = LinkParser()
    parser.feed(html)
    links = set()
    for href in parser.links:
        absolute = urljoin(base_url + "/", href)
        parsed = urlparse(absolute)
        if not parsed.path.endswith(".php"):
            continue
        links.add(normalize_endpoint(urlunparse(("", "", parsed.path, "", parsed.query, ""))))
    return links


def candidate_endpoints(record, config, current_links):
    endpoint = record["endpoint"]
    candidates = []

    def add(candidate):
        if candidate and candidate not in candidates:
            candidates.append(candidate)

    add(endpoint)

    zone = config.get("CaptivePortalZoneName")
    add(replace_query_value(endpoint, "zone", zone) if zone else None)

    wan_ids = config.get("WANInterfaceIDs") or ["wan"]
    add(replace_query_value(endpoint, "if", wan_ids[0]))
    add(replace_query_value(endpoint, "groupid", "0"))
    add(replace_query_value(endpoint, "id", "0"))

    parsed = urlparse(endpoint)
    basename = parsed.path.rsplit("/", 1)[-1]
    if endpoint not in current_links:
        for link in sorted(current_links):
            if urlparse(link).path.rsplit("/", 1)[-1] == basename:
                add(link)

    return candidates


def capture_one(driver, base_url, record, config, current_links, timeout):
    last_missing = None
    for endpoint in candidate_endpoints(record, config, current_links):
        url = urljoin(base_url + "/", endpoint.lstrip("/"))
        driver.get(url)
        wait_for_rendered_page(driver, timeout)
        html = rendered_dom(driver)

        if is_login_dom(html):
            raise RuntimeError("Authentication required; login page rendered at {}".format(driver.current_url))

        if is_missing_dom(driver, html):
            last_missing = {
                "endpoint": endpoint,
                "url": driver.current_url,
                "title": driver.title,
                "reason": "missing_or_404",
            }
            continue

        target = NEW_ROOT / record["filename"]
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(html, encoding="utf-8", newline="")
        return {
            "status": "exported",
            "endpoint": endpoint,
            "url": driver.current_url,
            "filename": record["filename"],
            "title": driver.title,
            "bytes": len(html.encode("utf-8")),
        }

    if last_missing:
        return {
            "status": "missing",
            "endpoint": record["endpoint"],
            "url": last_missing["url"],
            "filename": record["filename"],
            "title": last_missing["title"],
            "reason": last_missing["reason"],
        }

    return {
        "status": "missing",
        "endpoint": record["endpoint"],
        "url": "",
        "filename": record["filename"],
        "title": "",
        "reason": "no_candidate_endpoint",
    }


def write_manifest(results):
    NEW_ROOT.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "endpoint",
        "resolved_endpoint",
        "url",
        "filename",
        "title",
        "old_title",
        "source",
        "status",
        "reason",
        "bytes",
    ]
    with NEW_MANIFEST.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for result in results:
            writer.writerow({name: result.get(name, "") for name in fieldnames})


def print_report(results, duplicate_count, execution_time=None):
    exported = [row for row in results if row["status"] == "exported"]
    failed = [row for row in results if row["status"] == "failed"]
    missing = [row for row in results if row["status"] == "missing"]

    print("")
    print("pfSense CE 2.8.1 HTML extraction report")
    print("Total pages discovered: {}".format(len(results)))
    print("Successful pages: {}".format(len(exported)))
    print("Total pages exported: {}".format(len(exported)))
    print("Failed pages: {}".format(len(failed)))
    for row in failed:
        print("  - {} :: {}".format(row["filename"], row.get("reason", "")))
    print("Missing pages: {}".format(len(missing)))
    for row in missing:
        print("  - {} :: {}".format(row["filename"], row.get("reason", "")))
    print("Duplicate pages skipped: {}".format(duplicate_count))
    if execution_time is not None:
        print("Execution time: {:.2f} seconds".format(execution_time))
    print("Output folder: {}".format(NEW_ROOT))


def run_export(
    driver=None,
    base_url=None,
    timeout=DEFAULT_TIMEOUT,
    dry_run=False,
    include_script_only=False,
    manual_login=False,
    close_driver=False,
):
    start_time = time.time()
    config = load_project_config()
    base_url = build_base_url(config, base_url)
    manifest_records = load_manifest()
    script_hints = discover_script_endpoint_hints()
    records, duplicate_count = merge_records(manifest_records, script_hints, include_script_only=include_script_only)

    if dry_run:
        results = []
        for record in records:
            results.append(
                {
                    "endpoint": record["endpoint"],
                    "resolved_endpoint": record["endpoint"],
                    "url": urljoin(base_url + "/", record["endpoint"].lstrip("/")),
                    "filename": record["filename"],
                    "title": "",
                    "old_title": record.get("old_title", ""),
                    "source": record.get("source", ""),
                    "status": "dry_run",
                    "reason": "",
                    "bytes": "",
                }
            )
        write_manifest(results)
        print_report(results, duplicate_count, time.time() - start_time)
        return results

    if driver is None:
        driver = get_driver_from_project()
        manual_login = True

    if manual_login:
        wait_for_manual_login(driver, base_url)

    NEW_ROOT.mkdir(parents=True, exist_ok=True)

    results = []
    try:
        try:
            wait_for_rendered_page(driver, min(timeout, 15))
            current_links = collect_current_links(driver, base_url)
        except Exception:  # Navigation may not have happened yet; direct URLs still work.
            current_links = set()

        for index, record in enumerate(records, start=1):
            print("[{}/{}] {}".format(index, len(records), record["filename"]))
            try:
                result = capture_one(driver, base_url, record, config, current_links, timeout)
                result.update(
                    {
                        "endpoint": record["endpoint"],
                        "resolved_endpoint": result.get("endpoint", record["endpoint"]),
                        "filename": record["filename"],
                        "old_title": record.get("old_title", ""),
                        "source": record.get("source", ""),
                    }
                )
            except Exception as exc:  # Keep extracting after individual page failures.
                result = {
                    "endpoint": record["endpoint"],
                    "resolved_endpoint": "",
                    "url": getattr(driver, "current_url", ""),
                    "filename": record["filename"],
                    "title": getattr(driver, "title", ""),
                    "old_title": record.get("old_title", ""),
                    "source": record.get("source", ""),
                    "status": "failed",
                    "reason": "{}: {}".format(type(exc).__name__, exc),
                    "bytes": "",
                    "traceback": traceback.format_exc(),
                }
            results.append(result)
            write_manifest(results)

        report = {
            "generated_at": datetime.now().isoformat(timespec="seconds"),
            "base_url": base_url,
            "output_folder": str(NEW_ROOT),
            "total_pages_discovered": len(results),
            "total_pages_exported": len([row for row in results if row["status"] == "exported"]),
            "failed_pages": [row for row in results if row["status"] == "failed"],
            "missing_pages": [row for row in results if row["status"] == "missing"],
            "duplicate_pages_skipped": duplicate_count,
            "execution_time_seconds": time.time() - start_time,
            "results": results,
        }
        REPORT_JSON.write_text(json.dumps(report, indent=2), encoding="utf-8")
        print_report(results, duplicate_count, report["execution_time_seconds"])
        return results
    finally:
        if close_driver:
            try:
                driver.quit()
            except WebDriverException:
                pass


def parse_args():
    parser = argparse.ArgumentParser(
        description="Extract rendered pfSense CE 2.8.1 HTML references with Selenium."
    )
    parser.add_argument("--base-url", help="Override pfSense base URL, for example http://192.168.1.1:8000")
    parser.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT, help="Page render timeout in seconds")
    parser.add_argument("--dry-run", action="store_true", help="Build discovery manifest without opening pages")
    parser.add_argument(
        "--close-after",
        action="store_true",
        help="Close the project Firefox window after extraction",
    )
    parser.add_argument(
        "--include-script-only",
        action="store_true",
        help="Also scrape direct top-level .php URLs found in scripts but absent from the old manifest",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    run_export(
        base_url=args.base_url,
        timeout=args.timeout,
        dry_run=args.dry_run,
        include_script_only=args.include_script_only,
        close_driver=args.close_after,
    )
