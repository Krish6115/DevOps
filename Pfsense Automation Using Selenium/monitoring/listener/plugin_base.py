class PluginBase:
    PLUGIN_NAME = None
    SUPPORTED_EVENTS = ()

    def validate(self):
        if not self.PLUGIN_NAME or not isinstance(self.PLUGIN_NAME, str):
            raise ValueError("PLUGIN_NAME must be a non-empty string")
        if not isinstance(self.SUPPORTED_EVENTS, (list, tuple, set)):
            raise ValueError("SUPPORTED_EVENTS must be a list, tuple, or set")
        if len(self.SUPPORTED_EVENTS) == 0:
            raise ValueError("SUPPORTED_EVENTS must not be empty")
        if not callable(getattr(self, "execute", None)):
            raise ValueError("execute(context) must be callable")

    def supports(self, event_type):
        return "*" in self.SUPPORTED_EVENTS or event_type in self.SUPPORTED_EVENTS

    def execute(self, context):
        raise NotImplementedError("Plugins must implement execute(context)")


class ModulePluginAdapter(PluginBase):
    def __init__(self, module):
        self.module = module
        self.PLUGIN_NAME = getattr(module, "PLUGIN_NAME", None)
        self.SUPPORTED_EVENTS = getattr(module, "SUPPORTED_EVENTS", ())

    def execute(self, context):
        return self.module.execute(context)

