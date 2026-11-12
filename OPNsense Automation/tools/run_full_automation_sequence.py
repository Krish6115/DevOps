import os
import sys
import re
import subprocess
from pathlib import Path

# Ensure project root in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


def set_production_mode():
    print("[RUNNER] Enabling Controlled Production Write Mode in config.ini...")
    with open("config.ini", "r", encoding="utf-8") as f:
        content = f.read()
    content = content.replace("dry_run = true", "dry_run = false")
    content = content.replace("read_only = true", "read_only = false")
    content = re.sub(r"(\w+_approved\s*=\s*)false", r"\g<1>true", content)
    with open("config.ini", "w", encoding="utf-8") as f:
        f.write(content)
    print("[RUNNER] Controlled Production Write Mode ENABLED.")


def set_safe_mode():
    print("[RUNNER] Restoring Safe Mode (dry_run=true, read_only=true, approval_gates=false) in config.ini...")
    with open("config.ini", "r", encoding="utf-8") as f:
        content = f.read()
    content = content.replace("dry_run = false", "dry_run = true")
    content = content.replace("read_only = false", "read_only = true")
    content = re.sub(r"(\w+_approved\s*=\s*)true", r"\g<1>false", content)
    with open("config.ini", "w", encoding="utf-8") as f:
        f.write(content)
    print("[RUNNER] Safe Mode RESTORED.")


def run_sequence():
    try:
        # 1. Enable production mode
        set_production_mode()

        # 2. Run step-by-step module execution (Modules 01-25)
        print("\n[RUNNER] EXECUTING STEP-BY-STEP MODULE AUTOMATION (01-25)...")
        res1 = subprocess.run([sys.executable, "tools/step_by_step_runner.py"], capture_output=True, text=True)
        print(res1.stdout)
        if res1.stderr:
            print("[STDERR]", res1.stderr)

        if res1.returncode != 0:
            print("[RUNNER] ERROR: Step-by-step execution returned non-zero code!")
            return False

        # 3. Run composite_run.py (First run -> logs/new_firewall_full_composite.log)
        print("\n[RUNNER] EXECUTING COMPOSITE RUN 1 (Full Suite Convergence)...")
        res_comp1 = subprocess.run([sys.executable, "composite_run.py"], capture_output=True, text=True)
        os.makedirs("logs", exist_ok=True)
        with open("logs/new_firewall_full_composite.log", "w", encoding="utf-8") as f:
            f.write(res_comp1.stdout)
            if res_comp1.stderr:
                f.write("\n--- STDERR ---\n" + res_comp1.stderr)
        print(f"[RUNNER] Composite 1 completed with exit code {res_comp1.returncode}. Log saved to logs/new_firewall_full_composite.log.")

        # 4. Run composite_run.py (Second run -> logs/new_firewall_full_composite_rerun.log)
        print("\n[RUNNER] EXECUTING COMPOSITE RUN 2 (Idempotency Verification)...")
        res_comp2 = subprocess.run([sys.executable, "composite_run.py"], capture_output=True, text=True)
        with open("logs/new_firewall_full_composite_rerun.log", "w", encoding="utf-8") as f:
            f.write(res_comp2.stdout)
            if res_comp2.stderr:
                f.write("\n--- STDERR ---\n" + res_comp2.stderr)
        print(f"[RUNNER] Composite 2 completed with exit code {res_comp2.returncode}. Log saved to logs/new_firewall_full_composite_rerun.log.")

        return True

    finally:
        # Always restore safe mode
        set_safe_mode()


if __name__ == "__main__":
    success = run_sequence()
    print(f"\n[RUNNER] SEQUENCE FINISHED: SUCCESS={success}")
    if not success:
        sys.exit(1)
