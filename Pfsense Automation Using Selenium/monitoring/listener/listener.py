try:
    from monitoring.listener.event_context import EventContext
    from monitoring.listener.plugin_manager import PluginManager
except ImportError:
    from event_context import EventContext
    from plugin_manager import PluginManager


def dispatch_event(event_context, config_file=None):
    if isinstance(event_context, dict):
        event_context = EventContext.from_dict(event_context)
    manager = PluginManager(config_file)
    manager.discover_plugins()
    results = manager.execute_plugins(event_context)
    return {
        "event_type": event_context.event_type,
        "plugins_executed": len(results),
        "successes": len([item for item in results if item.get("success")]),
        "failures": len([item for item in results if not item.get("success")]),
        "results": results
    }

