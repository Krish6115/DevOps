from libs.a_00_includes_config import *
from libs.a_00_includes_driver import *
from libs.a_00_includes_functions import *

for PackageName in PackagesToInstall:
    installPackage(PackageName)
# reboot(LANInterfacePort)
