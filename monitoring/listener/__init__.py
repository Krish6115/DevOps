"""
Listener / plugin framework for monitoring events.

Existing monitors and action engines can call dispatch_event() when they are
ready to publish events. The listener discovers plugins dynamically from the
configured plugin directory.
"""

