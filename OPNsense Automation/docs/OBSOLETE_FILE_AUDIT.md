# OBSOLETE FILE AUDIT & RETIREMENT ANALYSIS

Date: 2026-09-21  
Repository: `C:\Users\Admin\Desktop\Opnsense`  
Status: Pre-Deletion Audit & Reference Analysis  

---

## 1. Executive Summary

This audit evaluates candidate legacy, compatibility, superseded, and experimental files across the repository to determine eligibility for deletion or archival. Every file was analyzed against active runtime imports, unit tests, configuration files, and canonical documentation.

---

## 2. File Audit Matrix

| File | Reason | References | Replacement | Action |
|------|--------|------------|-------------|--------|
| `libs/a_17_pfBlocker.py` | Superseded pfSense-style Module 17 shim; only imports and delegates to native blocklists module | None in `composite_run.py`, tests, or runtime modules (only historical doc references) | `libs/a_17_opnsenseBlocklists.py` | **DELETE** |
| `libs/__pycache__/a_17_pfBlocker.cpython-314.pyc` | Compiled bytecode for deleted compatibility shim | None | Automatically regenerated for active modules only | **DELETE** |
| `tools/__pycache__/run_full_automation_sequence.cpython-314.pyc` | Outdated compiled bytecode referencing old scratch runner path | None | Regenerated from updated `tools/run_full_automation_sequence.py` | **DELETE** |

---

## 3. Analysis of Target: Old Module 17 (`libs/a_17_pfBlocker.py`)

- **Current Implementation**:
  A 27-line backward-compatibility delegation shim:
  ```python
  from libs.a_17_opnsenseBlocklists import (
      MODULE_NAME, SEARCH_DNSBL_ENDPOINT, GET_DNSBL_ENDPOINT, ADD_DNSBL_ENDPOINT,
      SET_DNSBL_ENDPOINT, DEL_DNSBL_ENDPOINT, RECONFIGURE_ENDPOINT, DNSBL_SERVICE_ENDPOINT,
      build_blocklists_plan, desired_blocklists_state, run,
  )
  def build_pfblocker_plan(config, payload=None):
      return build_blocklists_plan(config, payload)
  ```
- **Dependency Audit**:
  - `composite_run.py`: Uses `libs.a_17_opnsenseBlocklists` (lines 17 & 46). Does NOT import `a_17_pfBlocker`.
  - Production modules (`libs/a_*.py`): Zero imports.
  - Tests (`tests/test_modules_14_20.py`, `tests/test_module17_blocklists.py`): Import `a_17_opnsenseBlocklists`. Zero tests import `a_17_pfBlocker`.
  - Tools (`tools/step_by_step_runner.py`): Imports `a_17_opnsenseBlocklists`.
- **Unique Functionality**: None. 100% of functional DNSBL, Unbound domain blocking, external feeds, and schedule-based filtering logic resides natively in `libs/a_17_opnsenseBlocklists.py`.
- **Decision**: **DELETE**. Retaining legacy compatibility shims creates confusion and violates clean repository hygiene for the final handover.

---

## 4. Analysis of Candidate Categories

### A. Superseded pfSense Implementations
- `libs/a_17_pfBlocker.py` was the only remaining superseded pfSense-named runtime file. All other modules use native OPNsense API endpoints and naming conventions.

### B. Duplicate OPNsense Implementations
- Audited all modules (DHCP, DNS, FreeRADIUS, Gateways, Firewall/Aliases, Captive Portal, Watchdog, DynDNS, Traffic Shaper, WOL, Backup, Power Restore).
- All 25 modules have exactly one authoritative implementation in `libs/`. No duplicate implementations exist.

### C. Abandoned Migration Artifacts & Tools
- Verified `tools/step_by_step_runner.py` and `tools/run_full_automation_sequence.py`. Both are active operator utilities.
- Dangling reference in `tools/run_full_automation_sequence.py` line 44 (`scratch/step_by_step_runner.py`) was remediated to `tools/step_by_step_runner.py`.

### D. Recovery & Evidence Retention
- Backups under `backups/` and production logs under `logs/` contain necessary recovery and audit evidence and must be retained.
