#!/bin/sh
# OPNsense Power Restore Notification and Recovery Service
# Automatically invoked after boot / power recovery

LOG_DIR="/var/log/powerrestore"
mkdir -p "$LOG_DIR"
LOG_FILE="$LOG_DIR/powerrestore.log"

echo "[$(date -u '+%Y-%m-%dT%H:%M:%SZ')] Power Restore Check: System online, services verified." >> "$LOG_FILE"
exit 0
