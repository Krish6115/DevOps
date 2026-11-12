import configparser
import ipaddress
import os
import re

from libs.a_00_includes_config import load_config, _secret
from libs.a_00_includes_datafetcher import DataFetcher
from libs.a_00_includes_functions import ModuleResult, build_context, require_api, verified_endpoint_note, redact


def cfg_value(config, section, option, default=""):
    parser = configparser.ConfigParser()
    parser.read(str(config.path), encoding="utf-8-sig")
    value = parser.get(section, option, fallback=default).strip()
    if value.startswith("env:"):
        return _secret(value)
    return value


def approval_gate(config, approved, conflicts):
    reasons = []
    if config.dry_run:
        reasons.append("dry_run is enabled")
    if config.api.read_only:
        reasons.append("api.read_only is enabled")
    if not approved:
        reasons.append("module approval gate is false")
    if conflicts:
        reasons.append("plan has conflicts")
    return {"allowed": not reasons, "reasons": reasons}


def normalize_mac(mac):
    return re.sub(r"[^0-9a-f]", "", str(mac).lower())


def zone_name(config):
    return cfg_value(config, "captive_portal", "zone_name", "office_zone")


def rows(payload):
    return payload.get("rows", []) if isinstance(payload, dict) else []
