from monitoring.notification import send_notification


if __name__ == "__main__":
    result = send_notification(
        event_type="gateway_WAN",
        title="Gateway status test",
        message="This is a test notification from the pfSense monitoring framework.",
        severity="info",
        metadata={"gateway": "WAN"}
    )
    print(result)
