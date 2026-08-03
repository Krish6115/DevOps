import socket
from datetime import datetime


def _timestamp():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


class EventContext:
    def __init__(
        self,
        event_type,
        hostname=None,
        timestamp=None,
        severity="info",
        metadata=None,
        status=None,
        source_monitor=None,
        notification_id=None
    ):
        self.event_type = event_type
        self.hostname = hostname or socket.gethostname()
        self.timestamp = timestamp or _timestamp()
        self.severity = severity
        self.metadata = metadata or {}
        self.status = status
        self.source_monitor = source_monitor
        self.notification_id = notification_id

    def to_dict(self):
        return {
            "event_type": self.event_type,
            "hostname": self.hostname,
            "timestamp": self.timestamp,
            "severity": self.severity,
            "metadata": self.metadata,
            "status": self.status,
            "source_monitor": self.source_monitor,
            "notification_id": self.notification_id
        }

    @classmethod
    def from_dict(cls, data):
        data = data or {}
        return cls(
            event_type=data.get("event_type"),
            hostname=data.get("hostname"),
            timestamp=data.get("timestamp"),
            severity=data.get("severity", "info"),
            metadata=data.get("metadata") or {},
            status=data.get("status"),
            source_monitor=data.get("source_monitor"),
            notification_id=data.get("notification_id")
        )

