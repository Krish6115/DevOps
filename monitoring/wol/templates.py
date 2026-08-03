SERVER_SCRIPT_TEMPLATE = """#!/usr/bin/env python3
import datetime

print("Wake-on-LAN server placeholder executed at", datetime.datetime.now())
"""


CLIENT_SCRIPT_TEMPLATE = """#!/usr/bin/env python3
import datetime

print("Wake-on-LAN client placeholder executed at", datetime.datetime.now())
"""


CONFIG_TEMPLATE = """[wol]
mode={mode}
service_name={service_name}
log_directory={log_directory}
"""


def render_config(mode, config):
    return CONFIG_TEMPLATE.format(
        mode=mode,
        service_name=config.service_name(),
        log_directory=config.log_directory()
    )

