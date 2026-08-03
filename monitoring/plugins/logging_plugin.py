PLUGIN_NAME = "logging_plugin"
SUPPORTED_EVENTS = (
    "gateway_down",
    "gateway_up",
    "disk_warning",
    "disk_critical",
    "disk_recovered",
    "service_down",
    "service_up",
    "interface_down",
    "temperature_high",
    "bandwidth_high",
    "*"
)


def execute(context):
    return {
        "message": "EventContext received",
        "context": context.to_dict()
    }
