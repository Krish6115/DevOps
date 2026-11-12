from libs.a_00_includes_config import *
from libs.a_00_includes_driver import *
from libs.a_00_includes_functions import *


def runDiagCommand(command):
    ensureOnPage("http://"+LANInterfaceIP+":"+LANInterfacePort+"/diag_command.php", "txtCommand")
    fillText(None, None, "txtCommand", "ID", command)
    clickBtn(None, None, "//button[@name='submit' and @value='EXEC']", "XPATH", checkForStale =True)
    output = driver.find_elements(By.TAG_NAME, "pre")
    if len(output) > 0:
        return output[-1].text
    return ""


runDiagCommand("mkdir -p "+HomeDirectory+" "+HomeDirectory+"/"+LogsDirectory+" "+HomeDirectory+"/"+EmailDirectory)

runDiagCommand(
    "if [ ! -f "+HomeDirectory+"/"+INIFilename+" ]; then "
    "script -q /dev/null /usr/local/bin/wget -P "+HomeDirectory+" --content-disposition "
    "\"http://your-file-server.example.com/path/to/file\" | "
    "grep \"Saving to: \" | cut -d '=' -f2 | sed 's/.$//' | sed 's/^Saving to: //' | sed 's/^.//' | sed 's/.$//' | xargs dos2unix; "
    "fi"
)

runDiagCommand(
    "if [ ! -f "+HomeDirectory+"/"+ShellScriptName+" ]; then "
    "script -q /dev/null /usr/local/bin/wget -P "+HomeDirectory+" --content-disposition "
    "\"http://your-file-server.example.com/path/to/file\" | "
    "grep \"Saving to: \" | cut -d '=' -f2 | sed 's/.$//' | sed 's/^Saving to: //' | sed 's/^.//' | sed 's/.$//' | xargs dos2unix; "
    "fi"
)

runDiagCommand("grep -qxF \"/usr/local/bin/bash "+HomeDirectory+"/"+ShellScriptName+"\" /usr/local/etc/rc.d/powerrestore_run.sh 2>/dev/null || echo \"/usr/local/bin/bash "+HomeDirectory+"/"+ShellScriptName+"\" >> /usr/local/etc/rc.d/powerrestore_run.sh")
runDiagCommand("chmod 755 "+HomeDirectory+"/"+ShellScriptName+" /usr/local/etc/rc.d/powerrestore_run.sh 2>/dev/null")

for filename in [INIFilename, ShellScriptName]:
    runDiagCommand("if [ -f "+HomeDirectory+"/"+filename+" ]; then sed -i \"\" 's@â• INIFilenameâ•£@"+INIFilename+"@g' "+HomeDirectory+"/"+filename+"; fi")
    runDiagCommand("if [ -f "+HomeDirectory+"/"+filename+" ]; then sed -i \"\" 's@â• ShellScriptNameâ•£@"+ShellScriptName+"@g' "+HomeDirectory+"/"+filename+"; fi")
    runDiagCommand("if [ -f "+HomeDirectory+"/"+filename+" ]; then sed -i \"\" 's@â• HomeDirectoryâ•£@"+HomeDirectory+"@g' "+HomeDirectory+"/"+filename+"; fi")
    runDiagCommand("if [ -f "+HomeDirectory+"/"+filename+" ]; then sed -i \"\" 's@â• LogsDirectoryâ•£@"+LogsDirectory+"@g' "+HomeDirectory+"/"+filename+"; fi")
    runDiagCommand("if [ -f "+HomeDirectory+"/"+filename+" ]; then sed -i \"\" 's@â• EmailDirectoryâ•£@"+EmailDirectory+"@g' "+HomeDirectory+"/"+filename+"; fi")

add_cron("*/30", "*", "*", "*", "*", "root", "/usr/local/bin/bash "+HomeDirectory+"/"+ShellScriptName)
