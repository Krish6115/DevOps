import ipaddress
import re
from typing import Any, Dict, List

from libs.a_00_includes_functions import redact

MAC_RE = re.compile(r"^[0-9a-f]{2}([-:][0-9a-f]{2}){5}$", re.I)
USERNAME_RE = re.compile(r"^[0-9a-zA-Z@._\-\/:]{1,128}$")
# Matches exact OPNsense FreeRADIUS password regex (excluding rejected chars: @, *, ;, <, >, ?, [, ], ^, |, ~)
PASSWORD_RE = re.compile(r"^[0-9a-zA-Z._\-!$%&+/={}:]{1,128}$")


def bool_value(value: Any) -> str:
    return "1" if str(value).strip().lower() in ("1", "yes", "true", "on", "enabled") else "0"


def selected_value(options: Any) -> str:
    if isinstance(options, dict):
        for key, value in options.items():
            if isinstance(value, dict) and str(value.get("selected", "0")) == "1":
                return str(value.get("value", key))
    return str(options or "")


def option_payload(value: str) -> Dict[str, Dict[str, Any]]:
    return {str(value): {"value": str(value), "selected": 1}}


def rows(payload: Any) -> List[Dict[str, Any]]:
    if isinstance(payload, dict) and isinstance(payload.get("rows"), list):
        return payload["rows"]
    return []


def is_missing_plugin_error(exc: Exception) -> bool:
    return "HTTP error 404" in str(exc) or "Endpoint not found" in str(exc)


def gateway_dependency_message() -> str:
    return "FreeRADIUS plugin API is not available. Install/verify os-freeradius through Module 03 or a controlled package checkpoint before running Modules 11-13."


def build_approval_gate(config, approved: bool, conflicts: List[Dict[str, Any]], gate_name: str) -> Dict[str, Any]:
    reasons = []
    if config.dry_run:
        reasons.append("dry_run is enabled")
    if config.api.read_only:
        reasons.append("api.read_only is enabled")
    if not approved:
        reasons.append(gate_name + " is false")
    if conflicts:
        reasons.append("conflicts are present")
    return {"allowed": (not config.dry_run) and (not config.api.read_only) and approved and not conflicts, "reasons": reasons}


def normalize_mac(value: str, separator: str = "-") -> str:
    value = str(value or "").strip().lower().replace(":", "-")
    if separator == ":":
        value = value.replace("-", ":")
    return value


def validate_mac(value: str) -> bool:
    return bool(MAC_RE.match(str(value or "").strip()))


def parse_radius_users(workbook_rows: List[List[str]]) -> List[Dict[str, str]]:
    desired = []
    for row in workbook_rows:
        sno = row[0].strip() if len(row) > 0 else ""
        if not sno:
            continue
        desired.append({
            "sno": sno,
            "username": row[1].strip() if len(row) > 1 else "",
            "password": row[2].strip() if len(row) > 2 else "",
            "simuse": row[3].strip() if len(row) > 3 else "",
            "description": row[4].strip() if len(row) > 4 else "",
            "sessiontimeout": row[5].strip() if len(row) > 5 else "",
            "logintime": row[6].strip() if len(row) > 6 else "",
            "amountoftime": row[7].strip() if len(row) > 7 else "",
            "traffic": row[8].strip() if len(row) > 8 else "",
            "bandwidth_up": row[9].strip() if len(row) > 9 else "",
            "bandwidth_down": row[10].strip() if len(row) > 10 else "",
        })
    return desired


def parse_radius_macs(workbook_rows: List[List[str]], password_source: str = "mac", shared_secret: str = "") -> List[Dict[str, str]]:
    desired = []
    for row in workbook_rows:
        sno = row[0].strip() if len(row) > 0 else ""
        if not sno:
            continue
        mac = normalize_mac(row[1] if len(row) > 1 else "-", "-")
        password = mac if password_source == "mac" else shared_secret
        desired.append({
            "sno": sno,
            "mac": mac,
            "username": mac,
            "password": password,
            "description": row[2].strip() if len(row) > 2 else "",
            "sessiontimeout": row[3].strip() if len(row) > 3 else "",
            "logintime": row[4].strip() if len(row) > 4 else "",
            "amountoftime": row[5].strip() if len(row) > 5 else "",
            "traffic": row[6].strip() if len(row) > 6 else "",
            "bandwidth_up": row[7].strip() if len(row) > 7 else "",
            "bandwidth_down": row[8].strip() if len(row) > 8 else "",
        })
    return desired


def user_identity_map(payload: Any) -> Dict[str, Dict[str, Any]]:
    result = {}
    for row in rows(payload):
        username = str(row.get("username") or row.get("name") or "").strip().lower()
        if username:
            result[username] = row
    return result


def client_identity_map(payload: Any) -> Dict[str, Dict[str, Any]]:
    result = {}
    for row in rows(payload):
        name = str(row.get("name") or row.get("client") or row.get("shortname") or "").strip().lower()
        if name:
            result[name] = row
    return result


import struct


def compute_nt_hash(password: str) -> str:
    """Computes the standard RFC 1320 MD4 NTLM hash for NT-Password representation in FreeRADIUS."""
    def F(x, y, z): return (x & y) | (~x & z)
    def G(x, y, z): return (x & y) | (x & z) | (y & z)
    def H(x, y, z): return x ^ y ^ z
    def lshift(x, n): return ((x << n) & 0xffffffff) | (x >> (32 - n))

    message = password.encode("utf-16le")
    msg_len = len(message)
    message += b"\x80"
    message += b"\x00" * ((56 - (len(message) % 64)) % 64)
    message += struct.pack("<Q", msg_len * 8)

    A, B, C, D = 0x67452301, 0xefcdab89, 0x98badcfe, 0x10325476

    for i in range(0, len(message), 64):
        X = struct.unpack("<16I", message[i:i+64])
        AA, BB, CC, DD = A, B, C, D

        for j, s in [(0,3), (1,7), (2,11), (3,19), (4,3), (5,7), (6,11), (7,19),
                     (8,3), (9,7), (10,11), (11,19), (12,3), (13,7), (14,11), (15,19)]:
            A = lshift((A + F(B, C, D) + X[j]) & 0xffffffff, s)
            A, B, C, D = D, A, B, C

        for j, s in [(0,3), (4,5), (8,9), (12,13), (1,3), (5,5), (9,9), (13,13),
                     (2,3), (6,5), (10,9), (14,13), (3,3), (7,5), (11,9), (15,13)]:
            A = lshift((A + G(B, C, D) + X[j] + 0x5a827999) & 0xffffffff, s)
            A, B, C, D = D, A, B, C

        for j, s in [(0,3), (8,9), (4,11), (12,15), (2,3), (10,9), (6,11), (14,15),
                     (1,3), (9,9), (5,11), (13,15), (3,3), (11,9), (7,11), (15,15)]:
            A = lshift((A + H(B, C, D) + X[j] + 0x6ed9eba1) & 0xffffffff, s)
            A, B, C, D = D, A, B, C

        A = (A + AA) & 0xffffffff
        B = (B + BB) & 0xffffffff
        C = (C + CC) & 0xffffffff
        D = (D + DD) & 0xffffffff

    return struct.pack("<4I", A, B, C, D).hex().upper()


def validate_user_item(item: Dict[str, str], conflicts: List[Dict[str, Any]], identity_field: str = "username") -> None:
    username = item.get("username", "")
    if not USERNAME_RE.match(username):
        conflicts.append({"type": "invalid_radius_username", "identity": username, "sno": item.get("sno")})
    password = item.get("password", "")
    if not password:
        conflicts.append({"type": "invalid_radius_password", "identity": username, "sno": item.get("sno"), "message": "Password is empty."})
    for key in ("simuse", "sessiontimeout", "amountoftime", "traffic", "bandwidth_up", "bandwidth_down"):
        value = item.get(key, "")
        if value and not str(value).isdigit():
            conflicts.append({"type": "invalid_numeric_radius_field", "identity": username, "field": key, "value": value, "sno": item.get("sno")})


def build_user_payload(item: Dict[str, str], password_encryption: str) -> Dict[str, Any]:
    raw_password = item.get("password", "")
    if password_encryption == "Cleartext-Password" and PASSWORD_RE.match(raw_password):
        final_password = raw_password
        final_encryption = "Cleartext-Password"
    else:
        final_password = compute_nt_hash(raw_password)
        final_encryption = "NT-Password"

    user = {
        "enabled": "1",
        "username": item["username"],
        "password": final_password,
        "passwordencryption": final_encryption,
        "description": item.get("description", ""),
    }
    if item.get("logintime"):
        user["logintime"] = item["logintime"]
    if item.get("simuse"):
        user["simuse"] = item["simuse"]
    return {"user": user}


def compare_existing_user(existing: Dict[str, Any], desired: Dict[str, str]) -> List[Dict[str, Any]]:
    mismatches = []
    current_desc = str(existing.get("description", existing.get("descr", ""))).strip()
    if current_desc and current_desc != desired.get("description", ""):
        mismatches.append({"field": "description", "current": current_desc, "desired": desired.get("description", "")})
    return mismatches


def redact_plan(plan: Dict[str, Any]) -> Dict[str, Any]:
    return redact(plan)
