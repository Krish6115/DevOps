from libs.a_00_includes_config import *
from libs.a_00_includes_driver import *
from libs.a_00_includes_functions import *


ensureOnPage("http://"+LANInterfaceIP+":"+LANInterfacePort+"/", "topmenu")

if driver.find_elements(By.ID, "btnstore"):
    print("Dashboard is reachable and supports widget storage.", flush=True)
else:
    print("Dashboard is reachable; pfSense 2.8.1 legacy widget layout controls are unavailable, skipping cosmetic dashboard layout changes.", flush=True)
