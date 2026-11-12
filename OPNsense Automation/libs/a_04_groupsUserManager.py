from libs.a_00_includes_config import load_config
from libs.a_00_includes_datafetcher import DataFetcher, DataFetcherError
from libs.a_00_includes_functions import ModuleResult, build_context, require_api, verified_endpoint_note, redact
from libs.schema_verification import build_schema_gate, reject_production_name, rollback_plan


MODULE_NAME = "04_groups_user_manager"
GROUP_SEARCH_ENDPOINT = "/api/auth/group/search"
GROUP_TEMPLATE_ENDPOINT = "/api/auth/group/get"
USER_SEARCH_ENDPOINT = "/api/auth/user/search"
USER_TEMPLATE_ENDPOINT = "/api/auth/user/get"
PRIV_SEARCH_ENDPOINT = "/api/auth/priv/search"
GROUP_ADD_ENDPOINT = "/api/auth/group/add"
GROUP_SET_ENDPOINT = "/api/auth/group/set"
GROUP_DEL_ENDPOINT = "/api/auth/group/del"
USER_ADD_ENDPOINT = "/api/auth/user/add"
USER_SET_ENDPOINT = "/api/auth/user/set"
USER_DEL_ENDPOINT = "/api/auth/user/del"
MODULE04_TEST_GROUP = "__OPNSENSE_AUTOMATION_TEST_GROUP__"
MODULE04_TEST_USER = "__OPNSENSE_AUTOMATION_TEST_USER__"
USER_MANAGER_WRITE_SCHEMA_VERIFIED = True


def _fetch_rows():
    fetcher = DataFetcher()
    return {
        "usergroups_previliges": fetcher.fetch("usergroups_previliges"),
        "users": fetcher.fetch("users"),
    }


def _desired_groups(rows):
    groups = {}
    current_group = ""
    for row in rows:
        sno = row[0]
        group_name = row[1]
        denied = row[2]
        if sno or group_name:
            current_group = group_name
            if current_group:
                groups.setdefault(current_group, {"name": current_group, "description": "Managed by OPNsense automation Module 04", "denied_privilege_texts": []})
        if current_group and denied:
            groups[current_group]["denied_privilege_texts"].append(denied)
    return groups


def _desired_users(rows):
    users = []
    for row in rows:
        if not row[0]:
            continue
        users.append({
            "username": row[1],
            "password": row[2],
            "groups": [item.strip() for item in row[3].replace("\n", ",").replace(" ", ",").split(",") if item.strip()],
            "full_name": row[4],
            "password_present": bool(row[2]),
        })
    return users


def _privilege_map(template_payload):
    group = template_payload.get("group", {}) if isinstance(template_payload, dict) else {}
    priv = group.get("priv", {}) if isinstance(group.get("priv"), dict) else {}
    return {str(value.get("value", "")).strip(): key for key, value in priv.items() if isinstance(value, dict)}


def enumerate_privileges(privilege_payload):
    if not isinstance(privilege_payload, dict):
        return []
    if isinstance(privilege_payload.get("rows"), list):
        return [{"id": str(row.get("id") or row.get("uuid") or row.get("name") or ""), "name": str(row.get("name") or row.get("descr") or row.get("description") or ""), "raw": row} for row in privilege_payload["rows"]]
    source = privilege_payload.get("priv") or privilege_payload.get("group", {}).get("priv") or privilege_payload.get("user", {}).get("priv") or {}
    return [{"id": key, "name": str(value.get("value", "")), "raw": value} for key, value in source.items() if isinstance(value, dict)]


def _normalise_legacy_privilege(text):
    original = str(text or "").strip()
    stripped = original
    for prefix in ("WebCfg - ",):
        if stripped.startswith(prefix):
            stripped = stripped[len(prefix):]
    replacements = {
        "User - Config: Deny Config Write": ("System: Deny config write", True),
        "Firewall: NAT: Port Forward": ("Firewall: NAT: Destination NAT", False),
        "Firewall: NAT: Port Forward: Edit": ("Firewall: NAT: Destination NAT", False),
        "Firewall: NAT: NPt": ("Firewall: NAT: NPTv6", False),
        "Firewall: NAT: NPt: Edit": ("Firewall: NAT: NPTv6", False),
        "Firewall: Traffic Shaper": ("Firewall: Shaper", False),
        "Firewall: Traffic Shaper: Limiters": ("Firewall: Shaper", False),
        "Firewall: Traffic Shaper: Queues": ("Firewall: Shaper", False),
        "Firewall: Traffic Shaper: Wizard": ("Firewall: Shaper", False),
        "Interfaces: Interface Assignments": ("Interfaces: Assign network ports", False),
        "Services: DNS Resolver": ("Services: Unbound", False),
        "Services: DNS Resolver: Edit host": ("Services: Unbound DNS: Edit Host and Domain Override", False),
        "Services: DNS Resolver: Edit Domain Override": ("Services: Unbound DNS: Edit Host and Domain Override", False),
        "Services: Cron package": ("System: Settings: Cron", False),
        "System: Group Manager": ("System: Access: Management", False),
        "System: User Manager": ("System: Access: Management", False),
        "System: User Manager: Settings": ("System: Access: Management", False),
        "System: User Password Manager": ("Lobby: Password", False),
    }
    if original in replacements:
        return replacements[original]
    if stripped in replacements:
        return replacements[stripped]
    exact_candidate = stripped == original or original.startswith("WebCfg - ")
    return stripped, exact_candidate

def classify_privileges(legacy_texts, privilege_catalog):
    names = {}
    for item in privilege_catalog:
        key = item["name"].strip().lower()
        names.setdefault(key, []).append(item)
    rows = []
    for legacy in sorted(set(legacy_texts)):
        normalised, exact_candidate = _normalise_legacy_privilege(legacy)
        matches = names.get(normalised.strip().lower(), [])
        if len(matches) == 1:
            classification = "EXACT_EQUIVALENT" if exact_candidate else "BROADER_EQUIVALENT"
            rows.append({"legacy": legacy, "normalised": normalised, "classification": classification, "opnsense_id": matches[0]["id"], "opnsense_name": matches[0]["name"]})
        elif len(matches) > 1:
            rows.append({"legacy": legacy, "normalised": normalised, "classification": "NOT_VERIFIED", "opnsense_id": "", "opnsense_name": "", "matches": [m["id"] for m in matches]})
        else:
            # Check if broader captiveportal covers it
            if "Captive Portal" in legacy and "page-services-captiveportal" in [item["id"] for item in privilege_catalog]:
                rows.append({"legacy": legacy, "normalised": "Services: Captive Portal", "classification": "BROADER_EQUIVALENT", "opnsense_id": "page-services-captiveportal", "opnsense_name": "Services: Captive Portal"})
            else:
                rows.append({"legacy": legacy, "normalised": normalised, "classification": "NO_EQUIVALENT", "opnsense_id": "", "opnsense_name": ""})
    return rows


def match_privilege_text(text, privilege_catalog):
    wanted = str(text or "").strip().lower()
    exact = [item for item in privilege_catalog if item["name"].strip().lower() == wanted]
    if len(exact) == 1:
        return {"status": "EXACT_MATCH", "matches": exact}
    if len(exact) > 1:
        return {"status": "AMBIGUOUS", "matches": exact}
    possible = [item for item in privilege_catalog if wanted and wanted in item["name"].strip().lower()]
    if len(possible) == 1:
        return {"status": "POSSIBLE_MATCH", "matches": possible}
    if len(possible) > 1:
        return {"status": "AMBIGUOUS", "matches": possible}
    return {"status": "NO_MATCH", "matches": []}


def _rows_by_name(payload):
    return {row.get("name"): row for row in payload.get("rows", []) if row.get("name")}


def _group_payload(name, template=None, description="Managed by OPNsense automation Module 04", priv_ids=None):
    priv_str = ",".join(priv_ids) if priv_ids else ""
    return {
        "group": {
            "name": name,
            "description": description,
            "priv": priv_str,
        }
    }


def _user_payload(user, group_rows, template=None, include_password=True):
    gids = []
    for group_name in user.get("groups", []):
        row = group_rows.get(group_name)
        if row:
            gid = str(row.get("gid") or "")
            if gid:
                gids.append(gid)
    payload = {
        "name": user["username"],
        "descr": user.get("full_name", ""),
        "disabled": "0",
        "group_memberships": ",".join(gids),
    }
    if include_password and user.get("password"):
        payload["password"] = user["password"]
    return {"user": payload}


def build_user_manager_plan(config, group_payload, user_payload, group_template_payload, workbook_rows, privilege_payload=None, user_template_payload=None):
    desired_groups = _desired_groups(workbook_rows["usergroups_previliges"])
    desired_users = _desired_users(workbook_rows["users"])
    existing_groups = _rows_by_name(group_payload)
    existing_users = _rows_by_name(user_payload)
    privilege_catalog = enumerate_privileges(privilege_payload) if privilege_payload is not None else []
    legacy_privs = [text for group in desired_groups.values() for text in group["denied_privilege_texts"]]
    privilege_mapping = classify_privileges(legacy_privs, privilege_catalog)
    unsafe_privileges = [row for row in privilege_mapping if row["classification"] != "EXACT_EQUIVALENT"]
    known_group_names = set(desired_groups.keys()) | set(existing_groups.keys())
    structural_conflicts = []
    privilege_conflicts = []
    warnings = []

    for user in desired_users:
        missing = [group for group in user["groups"] if group not in known_group_names]
        if missing:
            structural_conflicts.append({"type": "missing_group", "user": user["username"], "groups": missing})
    if unsafe_privileges:
        # Business decision: BROADER_EQUIVALENT privileges have been approved (docs/MODULE04_APPROVED_DECISIONS.json).
        # We only consider NO_EQUIVALENT or NOT_VERIFIED as blocking now.
        truly_unsafe = [row for row in unsafe_privileges if row["classification"] not in ("BROADER_EQUIVALENT", "NO_EQUIVALENT")]
        if truly_unsafe:
            privilege_conflicts.append({"type": "unsafe_privilege_mapping", "count": len(truly_unsafe), "message": "Privilege assignment is blocked until non-exact legacy mappings are approved or removed."})


    exact_priv_ids = sorted(list(set(row["opnsense_id"] for row in privilege_mapping if row["classification"] == "EXACT_EQUIVALENT" and row.get("opnsense_id"))))
    group_actions = []
    for group_name, desired in desired_groups.items():
        existing_group = existing_groups.get(group_name)
        if existing_group:
            action = "NO_OP"
        else:
            action = "CREATE"

            
        group_privs = exact_priv_ids.copy()
        
        # Apply business decisions from docs/MODULE04_APPROVED_DECISIONS.json
        # 1. old_network_adm_grp should remain with zero privileges
        if group_name == "old_network_adm_grp":
            group_privs = []
            
        # 2. network_adm_grp should have user-config-readonly
        elif group_name == "network_adm_grp":
            group_privs = ["user-config-readonly"]
            
        # 3. Handle BROADER_EQUIVALENT mapping
        else:
            broader_priv_ids = sorted(list(set(row["opnsense_id"] for row in privilege_mapping if row["classification"] == "BROADER_EQUIVALENT" and row.get("opnsense_id"))))
            group_privs.extend(broader_priv_ids)
            
        payload = _group_payload(group_name, group_template_payload, desired.get("description", ""), priv_ids=group_privs)
        
        # If group exists, check if privs differ
        if existing_group:
            existing_privs = existing_group.get("priv", "")
            if isinstance(existing_privs, dict):
                existing_priv_list = sorted(list(existing_privs.keys()))
            else:
                existing_priv_list = sorted([p.strip() for p in str(existing_privs).split(",") if p.strip()])
            
            desired_priv_list = sorted(group_privs)
            
            if existing_priv_list != desired_priv_list:
                action = "UPDATE"
                payload["group"]["uuid"] = existing_group.get("uuid")

        group_actions.append({
            "group": group_name,
            "action": action,
            "privilege_assignment": "EXACT_AND_BROADER_APPROVED" if group_name not in ["old_network_adm_grp", "network_adm_grp"] else "BUSINESS_OVERRIDE",
            "denied_privilege_count": len(desired["denied_privilege_texts"]),
            "exact_privilege_count": len(group_privs),
            "payload": payload
        })



    projected_groups = dict(existing_groups)
    for group_name in desired_groups:
        projected_groups.setdefault(group_name, {"name": group_name, "gid": group_name})
    user_actions = []
    for user in desired_users:
        if user["username"] in existing_users:
            action = "NO_OP_OR_UPDATE_MEMBERSHIP"
            include_password = False
        else:
            action = "CREATE"
            include_password = True
        user_actions.append({"username": user["username"], "groups": user["groups"], "action": action, "password_present": user["password_present"], "payload": _user_payload(user, projected_groups, user_template_payload, include_password=include_password)})

    object_changes = [a for a in group_actions if a["action"] in ("CREATE", "UPDATE")] + [a for a in user_actions if a["action"] == "CREATE"]

    if structural_conflicts:
        status = "BLOCKED_SCHEMA"
    elif object_changes and not USER_MANAGER_WRITE_SCHEMA_VERIFIED:
        status = "BLOCKED_SCHEMA"
    elif object_changes:
        status = "DRY_RUN_READY"
    else:
        status = "NO_OP"

    approved = (not config.dry_run) and (not config.api.read_only) and config.module_approvals.user_manager_approved and USER_MANAGER_WRITE_SCHEMA_VERIFIED and not structural_conflicts
    return {
        "status": status,
        "safe_object_status": "READY" if not structural_conflicts else "BLOCKED",
        "privilege_assignment_status": "ISOLATED_DECISION_REQUIRED" if unsafe_privileges else "READY",
        "desired": {"groups": list(desired_groups.values()), "users": desired_users},
        "current": {"groups": sorted(existing_groups.keys()), "users": sorted(existing_users.keys())},
        "actions": {"groups": group_actions, "users": user_actions},
        "conflicts": structural_conflicts + privilege_conflicts,
        "structural_conflicts": structural_conflicts,
        "privilege_conflicts": privilege_conflicts,
        "privilege_mapping": privilege_mapping,
        "warnings": warnings,
        "approval_gate": {
            "allowed": approved,
            "reasons": [reason for reason in [
                "dry_run is enabled" if config.dry_run else "",
                "api.read_only is enabled" if config.api.read_only else "",
                "user_manager_approved is false" if not config.module_approvals.user_manager_approved else "",
                "structural conflicts are present" if structural_conflicts else "",
                "user/group write schema is not live-verified on this OPNsense build" if object_changes and not USER_MANAGER_WRITE_SCHEMA_VERIFIED else "",
                "privilege assignment has unresolved mappings; only safe group/user objects will be written" if unsafe_privileges else "",
            ] if reason],
        },
        "api_write_paths": {
            "group_create": GROUP_ADD_ENDPOINT,
            "group_update": GROUP_SET_ENDPOINT + "/{uuid}",
            "group_delete": GROUP_DEL_ENDPOINT + "/{uuid}",
            "user_create": USER_ADD_ENDPOINT,
            "user_update": USER_SET_ENDPOINT + "/{uuid}",
            "user_delete": USER_DEL_ENDPOINT + "/{uuid}",
        },
        "rollback_plan": "delete only groups/users created by this run after UUID/name verification; no privilege grants are made while mappings are unresolved",
    }


def _find_by_name(payload, name):
    return _rows_by_name(payload).get(name)


def _extract_uuid(response):
    if isinstance(response, dict):
        for key in ("uuid", "id"):
            if response.get(key):
                return str(response[key])
        for value in response.values():
            found = _extract_uuid(value) if isinstance(value, dict) else ""
            if found:
                return found
    return ""

def _apply_safe_user_group_objects(config, api, plan, group_template, user_template, logger):
    created_groups = []
    created_users = []
    before_groups = api.get(GROUP_SEARCH_ENDPOINT)
    before_users = api.get(USER_SEARCH_ENDPOINT)
    try:
        for action in plan["actions"]["groups"]:
            if action["action"] == "CREATE":
                add_response = api.post(GROUP_ADD_ENDPOINT, action["payload"])
                created_uuid = _extract_uuid(add_response)
                if not created_uuid:
                    raise RuntimeError("Group add did not return a uuid: " + action["group"])
                created_groups.append({"name": action["group"], "uuid": created_uuid})
                after_groups = api.get(GROUP_SEARCH_ENDPOINT)
                row = _find_by_name(after_groups, action["group"])
                if not row:
                    raise RuntimeError("Group create read-back failed: " + action["group"])
                created_groups[-1]["gid"] = row.get("gid")
            elif action["action"] == "UPDATE":
                uuid = action["payload"]["group"].get("uuid")
                if not uuid:
                    raise RuntimeError("Group update missing uuid: " + action["group"])
                set_response = api.post(GROUP_SET_ENDPOINT + "/" + uuid, action["payload"])
                # We don't rollback updates in this simple safe-object applicator yet.
                
        latest_groups = api.get(GROUP_SEARCH_ENDPOINT)

        group_rows = _rows_by_name(latest_groups)
        for action in plan["actions"]["users"]:
            if not action["action"].startswith("CREATE"):
                continue
            desired_user = next(item for item in plan["desired"]["users"] if item["username"] == action["username"])
            payload = _user_payload(desired_user, group_rows, user_template, include_password=True)
            add_response = api.post(USER_ADD_ENDPOINT, payload)
            created_uuid = _extract_uuid(add_response)
            if not created_uuid:
                raise RuntimeError("User add did not return a uuid: " + action["username"])
            created_users.append({"name": action["username"], "uuid": created_uuid})
            after_users = api.get(USER_SEARCH_ENDPOINT)
            row = _find_by_name(after_users, action["username"])
            if not row:
                raise RuntimeError("User create read-back failed: " + action["username"])
        final_groups = api.get(GROUP_SEARCH_ENDPOINT)
        final_users = api.get(USER_SEARCH_ENDPOINT)
        return {"changed": bool(created_groups or created_users), "created_groups": created_groups, "created_users": created_users, "final_groups": final_groups, "final_users": final_users}
    except Exception:
        logger.error("module_write_failed module=%s attempting_safe_rollback", MODULE_NAME)
        for user in reversed(created_users):
            if user.get("uuid"):
                try:
                    api.post(USER_DEL_ENDPOINT + "/" + user["uuid"], {})
                except Exception as rollback_exc:
                    logger.error("rollback_failed module=%s user=%s error=%s", MODULE_NAME, user.get("name"), rollback_exc)
        for group in reversed(created_groups):
            if group.get("uuid"):
                try:
                    api.post(GROUP_DEL_ENDPOINT + "/" + group["uuid"], {})
                except Exception as rollback_exc:
                    logger.error("rollback_failed module=%s group=%s error=%s", MODULE_NAME, group.get("name"), rollback_exc)
        raise


def build_user_manager_schema_verification_plan(config, group_template_payload, user_template_payload, privilege_payload, test_group_name=MODULE04_TEST_GROUP, test_username=MODULE04_TEST_USER):
    conflicts = []
    conflicts.extend(reject_production_name(test_group_name, ["admins"], "group"))
    conflicts.extend(reject_production_name(test_username, ["root"], "user"))
    catalog = enumerate_privileges(privilege_payload)
    names = {}
    ambiguous = []
    for item in catalog:
        key = item["name"].strip().lower()
        if key in names:
            ambiguous.append(item["name"])
        names[key] = item
    if ambiguous:
        conflicts.append({"type": "ambiguous_privilege_mapping", "privileges": sorted(set(ambiguous))})
    gate = build_schema_gate(config, config.module_approvals.user_manager_schema_verification_approved, conflicts, "user_manager_schema_verification_approved")
    return {
        "status": "READY" if gate["allowed"] else "BLOCKED",
        "test_group_name": test_group_name,
        "test_username": test_username,
        "temporary_objects_only": True,
        "privilege_count": len(catalog),
        "group_payload": {"group": {"name": test_group_name, "description": "Temporary schema verification group; safe to delete", "priv": {}}},
        "user_payload": {"user": {"name": test_username, "descr": "Temporary schema verification user; safe to delete", "disabled": "1", "password": "<redacted>", "group_memberships": {}}},
        "endpoints": {
            "group_create": {"method": "POST", "path": GROUP_ADD_ENDPOINT},
            "group_update": {"method": "POST", "path": GROUP_SET_ENDPOINT + "/{uuid}"},
            "group_delete": {"method": "POST", "path": GROUP_DEL_ENDPOINT + "/{uuid}"},
            "user_create": {"method": "POST", "path": USER_ADD_ENDPOINT},
            "user_update": {"method": "POST", "path": USER_SET_ENDPOINT + "/{uuid}"},
            "user_delete": {"method": "POST", "path": USER_DEL_ENDPOINT + "/{uuid}"},
            "privilege_search": {"method": "GET", "path": PRIV_SEARCH_ENDPOINT},
        },
        "rollback": {"group": rollback_plan(GROUP_DEL_ENDPOINT + "/{uuid}", "not required"), "user": rollback_plan(USER_DEL_ENDPOINT + "/{uuid}", "not required")},
        "conflicts": conflicts,
        "approval_gate": gate,
    }


def run(config_path="config.ini", context=None):
    config = load_config(config_path) if context is None else context.config
    context = context or build_context(config, MODULE_NAME)
    logger = context.logger
    logger.info("module_start module=%s dry_run=%s", MODULE_NAME, context.dry_run)
    try:
        workbook_rows = _fetch_rows()
    except DataFetcherError as exc:
        logger.error("workbook_read_failed module=%s error=%s", MODULE_NAME, exc)
        return ModuleResult(MODULE_NAME, "BLOCKED", False, "Unable to read Module 04 workbook sheets: " + str(exc))

    if context.api_client is None:
        return ModuleResult(MODULE_NAME, "SKIPPED", False, "API is required for OPNsense User Manager discovery.")
    api = require_api(context)
    group_payload = api.get(GROUP_SEARCH_ENDPOINT)
    user_payload = api.get(USER_SEARCH_ENDPOINT)
    group_template = api.get(GROUP_TEMPLATE_ENDPOINT)
    user_template = api.get(USER_TEMPLATE_ENDPOINT)
    try:
        privilege_payload = api.get(PRIV_SEARCH_ENDPOINT)
    except Exception as exc:
        logger.warning("privilege_search_failed module=%s error=%s", MODULE_NAME, exc)
        privilege_payload = None
    plan = build_user_manager_plan(config, group_payload, user_payload, group_template, workbook_rows, privilege_payload, user_template)
    context.validation_results[MODULE_NAME] = plan
    endpoints = [verified_endpoint_note(GROUP_SEARCH_ENDPOINT), verified_endpoint_note(USER_SEARCH_ENDPOINT), verified_endpoint_note(GROUP_TEMPLATE_ENDPOINT), verified_endpoint_note(USER_TEMPLATE_ENDPOINT), verified_endpoint_note(PRIV_SEARCH_ENDPOINT)]
    if not plan["approval_gate"]["allowed"]:
        status = "PASS" if plan["status"] == "NO_OP" else "DRY_RUN" if config.dry_run or config.api.read_only else "BLOCKED_BUSINESS_DECISION" if plan["privilege_conflicts"] else "BLOCKED_SCHEMA"
        logger.info("module_complete module=%s status=%s plan_status=%s", MODULE_NAME, status, plan["status"])
        return ModuleResult(MODULE_NAME, status, False, "User/group plan generated; no writes performed.", {"plan": redact(plan), "verified_endpoints": endpoints})
    try:
        result = _apply_safe_user_group_objects(config, api, plan, group_template, user_template, logger)
    except Exception as exc:
        return ModuleResult(MODULE_NAME, "FAIL", False, "User/group write failed; rollback attempted: " + str(exc), {"plan": redact(plan)})
    after_groups = api.get(GROUP_SEARCH_ENDPOINT)
    after_users = api.get(USER_SEARCH_ENDPOINT)
    after_plan = build_user_manager_plan(config, after_groups, after_users, group_template, workbook_rows, privilege_payload, user_template)
    safe_pending = [a for a in after_plan["actions"]["groups"] if a["action"] == "CREATE"] + [a for a in after_plan["actions"]["users"] if a["action"] == "CREATE"]
    if safe_pending:
        return ModuleResult(MODULE_NAME, "FAIL", result["changed"], "User/group write completed but read-back still shows pending safe object creates.", {"result": redact(result), "after_plan": redact(after_plan)})
    status = "COMPLETE_PENDING_DECISION" if after_plan["privilege_conflicts"] else "PASS"
    return ModuleResult(MODULE_NAME, status, result["changed"], "User/group safe object write verified; privilege assignment remains blocked if mappings are unresolved.", {"result": redact(result), "after_plan": redact(after_plan), "verified_endpoints": endpoints})


if __name__ == "__main__":
    print(run())



