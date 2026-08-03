<?php
$rangeOfFirstLastIP = (cidrToRange($_SERVER['SERVER_ADDR'] . "/24"));
if (ip2long($_SERVER['REMOTE_ADDR']) == (ip2long($rangeOfFirstLastIP[0]) + 1) || !(ip2long($_SERVER['REMOTE_ADDR']) <= ip2long($rangeOfFirstLastIP[1]) && ip2long($rangeOfFirstLastIP[0]) <= ip2long($_SERVER['REMOTE_ADDR'])))
{
	die();
}

if (!(isset($_POST['pwdchange'])))
{
	// if not display them form
	writeHead("", "", false);
	writeForm();
	writeFoot();
}
else
{
	// try to change the password
	$callshell = true;
	// get username and password
	$_POST['username'] = stripslashes(trim($_POST['username']));
	$_POST['oldpasswd'] = stripslashes(trim($_POST['oldpasswd'])); // if user skip our javascript ...
	$_POST['newpasswd'] = stripslashes(trim($_POST['newpasswd'])); // if user skip our javascript ...
	// make sure we can only change password if we have both username and password
	if (stripos($_POST['username'], ' ') !== false)
	{
		writeHead("Error: Username cannot contain spaces.", "", false);
		writeForm();
		writeFoot();
		die();
	}
	if (stripos($_POST['oldpasswd'], ' ') !== false)
	{
		writeHead("Error: Old Password cannot contain spaces.", "", false);
		writeForm();
		writeFoot();
		die();
	}
	if (stripos($_POST['newpasswd'], ' ') !== false)
	{
		writeHead("Error: New Password cannot contain spaces.", "", false);
		writeForm();
		writeFoot();
		die();
	}
	if (empty($_POST['username']))
	{
		$callshell = false;
	}
	if (empty($_POST['oldpasswd']))
	{
		$callshell = false;
	}
	if (empty($_POST['newpasswd']))
	{
		$callshell = false;
	}
	if ($callshell == true)
	{
		// command to check user exists.
		$userExistsCmd = 'cat /usr/local/etc/raddb/users | grep "^\"' . $_POST['username'] . '\" " | wc -l';
		exec($userExistsCmd, $userExists, $status); // $cmd - command, $output - output of $cmd, $status - useful to find if command failed or not

		if ($userExists[0] == "0")
		{
			$outputToHead = '<p><em>Username does not exists.</em></p>';
			writeHead("Password change failed", $outputToHead, false);
			writeFoot();
		}
		else if ($userExists[0] == "1")
		{
			// command to check if old password matches.
			$oldPasswordMatchCmd = 'cat /usr/local/etc/raddb/users | grep "^\"' . $_POST['username'] . '\" Cleartext-Password := \"' . MD5($_POST['oldpasswd']) . '\"$" | wc -l';
			exec($oldPasswordMatchCmd, $oldPasswordMatch, $status);

			if ($oldPasswordMatch[0] == "0")
			{
				$outputToHead = '<p><em>Old password does not match.</em></p>';
				writeHead("Password change failed", $outputToHead, false);
				writeFoot();
			}
			else if ($oldPasswordMatch[0] == "1")
			{
				// command to change password in pfsense config file
				copy("/cf/conf/config.xml", "/cf/conf/config.xml.bak");
				changeInPfSenseConfig($_POST['username'], MD5($_POST['newpasswd']));

				// command to check password changed in pfsense config file
				$newPasswordPfsenseMatchCmd = "cat /cf/conf/config.xml | pcregrep -M --buffer-size=1000K \"<varusersusername>".$_POST['username']."</varusersusername>\n.*<varuserspassword>".MD5($_POST['newpasswd'])."</varuserspassword>\" | wc -l ";
				exec($newPasswordPfsenseMatchCmd, $newPasswordPfsenseMatch, $status);
				
				if ($newPasswordPfsenseMatch[0] == "0")
				{
					$outputToHead = '<p><em>Password change failed due to unknown reasons, reverting file from backup.</em></p>';
					$outputToHead .= ', OutputOfCommand[0]:'.$newPasswordPfsenseMatch[0];
					copy("/cf/conf/config.xml.bak", "/cf/conf/config.xml");
					writeHead("Password change failed", $outputToHead, false);
					writeFoot();					
				}
				else if ($newPasswordPfsenseMatch[0] == "2")
				{
					require_once("/usr/local/pkg/freeradius.inc");
					freeradius_users_resync();
					sleep(1);
					freeradius_users_resync();
					sleep(3);
					// command to check password changed in raddb users
					$newPasswordRaddbMatchCmd = 'cat /usr/local/etc/raddb/users | grep "^\"' . $_POST['username'] . '\" Cleartext-Password := \"' . MD5($_POST['newpasswd']) . '\"$" | wc -l';
					exec($newPasswordRaddbMatchCmd, $newPasswordRaddbMatch, $status);
					if ($newPasswordRaddbMatch[0] == "1") {
						writeHead("Password changed successfully", "", true);
						writeFoot();
					} else {
						$outputToHead = '<p><em>Password change failed, updated in config but non reflected in radius, reverting file from backup.</em></p>';
						copy("/cf/conf/config.xml.bak", "/cf/conf/config.xml");						
						sleep(1);
						freeradius_users_resync();
						writeHead("Password change failed", $outputToHead, false);
						writeFoot();
					}				
				}
				else
				{
					$outputToHead = '<p><em>Unknown response found at New Password set check post processing at Location:03. Details:</em><br /></p>';
					$outputToHead .= ', newPasswordPfsenseMatch[0]:'.$newPasswordPfsenseMatch[0];
					copy("/cf/conf/config.xml.bak", "/cf/conf/config.xml");
					writeHead("Password change failed", $outputToHead, false);
					writeFoot();
				}
				unlink("/cf/conf/config.xml.bak");
			}
			else
			{
				$outputToHead = '<p><em>Unknown response found at Old Password match check at Location:02.</em></p>';
				writeHead("Password change failed", $outputToHead, false);
				writeFoot();
			}
		}
		else
		{
			$outputToHead = '<p><em>Unknown response found at Username exists check at Location:01.</em></p>';
			writeHead("Password change failed", $outputToHead, false);
			writeFoot();
		}
	}
	else
	{
		writeHead("Error - Please enter `username`, `old password` and `new password`.", "", false);
		writeForm();
		writeFoot();
	}
} // display html head
function writeHead($title, $info, $result)
{
	echo '
<!DOCTYPE HTML PUBLIC "-//W3C//DTD HTML 4.0 Transitional//EN">
<head>
  <meta charset="utf-8">
  <meta http-equiv="X-UA-Compatible" content="IE=edge,chrome=1">
  <title>Internet Server</title>';
	echo '<style type="text/css" media="screen">
a,abbr,acronym,address,applet,article,aside,audio,b,big,blockquote,body,canvas,caption,center,cite,code,dd,del,details,dfn,div,dl,dt,em,embed,fieldset,figcaption,figure,footer,form,h1,h2,h3,h4,h5,h6,header,hgroup,html,i,iframe,img,ins,kbd,label,legend,li,mark,menu,nav,object,ol,output,p,pre,q,ruby,s,samp,section,small,span,strike,strong,sub,summary,sup,table,tbody,td,tfoot,th,thead,time,tr,tt,u,ul,var,video{margin:0;padding:0;border:0;font:inherit;vertical-align:baseline}body{line-height:1;font:12px/20px \'Lucida Grande\',Verdana,sans-serif;color:#404040;background-color:#a78a7f}ol,ul{list-style:none}blockquote,q{quotes:none}blockquote:after,blockquote:before,q:after,q:before{content:\'\';content:none}table{border-collapse:collapse;border-spacing:0}::-moz-focus-inner{padding:0;border:0}:-moz-placeholder{color:#c7c1bb!important}::-webkit-input-placeholder{color:#c7c1bb}:-ms-input-placeholder{color:#c7c1bb!important}input,label,select,textarea{font-family:inherit;font-size:12px;-webkit-box-sizing:border-box;-moz-box-sizing:border-box;box-sizing:border-box}.login{margin:50px auto;padding:18px 20px;width:360px;background:#b5743f;background-clip:padding-box;border:1px solid #4d2f17;border-bottom-color:#4d2f17;border-radius:5px;background-image:-webkit-radial-gradient(cover,#d48544,#a66b3a);background-image:-moz-radial-gradient(cover,#d48544,#a66b3a);background-image:-o-radial-gradient(cover,#d48544,#a66b3a);background-image:radial-gradient(cover,#d48544,#a66b3a);-webkit-box-shadow:inset 0 1px rgba(255,255,255,.3),inset 0 0 1px 1px rgba(255,255,255,.1),0 2px 10px rgba(0,0,0,.5);box-shadow:inset 0 1px rgba(255,255,255,.3),inset 0 0 1px 1px rgba(255,255,255,.1),0 2px 10px rgba(0,0,0,.5)}.login-input,.login>h1{margin-bottom:20px;color:#fff}.login-input,.login-submit{display:block;width:100%;height:37px}.login>h1{font-size:16px;font-weight:700;text-align:center;text-shadow:0 -1px rgba(0,0,0,.4)}.login-input{padding:0 9px;text-shadow:0 1px #000;background:#5c412b;border:1px solid #3b2615;border-top-color:#26180d;border-radius:4px;background-image:-webkit-linear-gradient(top,rgba(0,0,0,.35),rgba(0,0,0,.2) 20%,rgba(0,0,0,0));background-image:-moz-linear-gradient(top,rgba(0,0,0,.35),rgba(0,0,0,.2) 20%,rgba(0,0,0,0));background-image:-o-linear-gradient(top,rgba(0,0,0,.35),rgba(0,0,0,.2) 20%,rgba(0,0,0,0));background-image:linear-gradient(to bottom,rgba(0,0,0,.35),rgba(0,0,0,.2) 20%,rgba(0,0,0,0));-webkit-box-shadow:inset 0 1px 2px rgba(0,0,0,.3),0 1px rgba(255,255,255,.2);box-shadow:inset 0 1px 2px rgba(0,0,0,.3),0 1px rgba(255,255,255,.2)}.login-input:focus{outline:0;background-color:#6b4b31;-webkit-box-shadow:inset 0 1px 2px rgba(0,0,0,.3),0 0 4px 1px rgba(255,255,255,.6);box-shadow:inset 0 1px 2px rgba(0,0,0,.3),0 0 4px 1px rgba(255,255,255,.6)}.lt-ie9 .login-input{line-height:35px}.login-submit{margin-bottom:15px;font-size:14px;font-weight:700;color:#784d29;text-align:center;text-shadow:0 1px rgba(255,255,255,.3);background:#adcbfa;background-clip:padding-box;border:1px solid #734a28;border-bottom-color:#664123;border-radius:4px;cursor:pointer;background-image:-webkit-linear-gradient(top,#fce3cf,#ebbc96);background-image:-moz-linear-gradient(top,#fce3cf,#ebbc96);background-image:-o-linear-gradient(top,#fce3cf,#ebbc96);background-image:linear-gradient(to bottom,#fce3cf,#ebbc96);-webkit-box-shadow:inset 0 1px rgba(255,255,255,.5),inset 0 0 7px rgba(255,255,255,.4),0 1px 1px rgba(0,0,0,.15);box-shadow:inset 0 1px rgba(255,255,255,.5),inset 0 0 7px rgba(255,255,255,.4),0 1px 1px rgba(0,0,0,.15)}.login-error,.login-p{text-align:center;margin-bottom:5px}.login-submit:active{background:#f2c7a4;-webkit-box-shadow:inset 0 1px 5px rgba(0,0,0,.4),0 1px rgba(255,255,255,.1);box-shadow:inset 0 1px 5px rgba(0,0,0,.4),0 1px rgba(255,255,255,.1)}.login-error{color:#A30205}@media (max-width:320px){.login{width:220px}}
.login-error-red{margin:50px auto;padding:10px 20px;width:750px;background:#ED213A;background-clip:padding-box;border:1px solid #4d2f17;border-bottom-color:#4d2f17;border-radius:5px;background-image:-webkit-radial-gradient(cover,#ED213A,#93291E);background-image:-moz-radial-gradient(cover,#ED213A,#93291E);background-image:-o-radial-gradient(cover,#ED213A,#93291E);background-image:radial-gradient(cover,#ED213A,#93291E);-webkit-box-shadow:inset 0 1px rgba(255,255,255,.3),inset 0 0 1px 1px rgba(255,255,255,.1),0 2px 10px rgba(0,0,0,.5);box-shadow:inset 0 1px rgba(255,255,255,.3),inset 0 0 1px 1px rgba(255,255,255,.1),0 2px 10px rgba(0,0,0,.5)}
.login-error-red > h1 {font-size: 16px;font-weight: 700;text-align: center;text-shadow: 0 -1px rgba(0,0,0,.4);margin-bottom: 0px;color: #fff;}
.login-success{margin:50px auto;padding:10px 20px;width:750px;background:#56ab2f;background-clip:padding-box;border:1px solid #4d2f17;border-bottom-color:#4d2f17;border-radius:5px;background-image:-webkit-radial-gradient(cover,#56ab2f,#a8e063);background-image:-moz-radial-gradient(cover,#56ab2f,#a8e063);background-image:-o-radial-gradient(cover,#56ab2f,#a8e063);background-image:radial-gradient(cover,#56ab2f,#a8e063);-webkit-box-shadow:inset 0 1px rgba(255,255,255,.3),inset 0 0 1px 1px rgba(255,255,255,.1),0 2px 10px rgba(0,0,0,.5);box-shadow:inset 0 1px rgba(255,255,255,.3),inset 0 0 1px 1px rgba(255,255,255,.1),0 2px 10px rgba(0,0,0,.5)}
.login-success > h1 {font-size: 16px;font-weight: 700;text-align: center;text-shadow: 0 -1px rgba(0,0,0,.4);margin-bottom: 0px;color: #fff;}
</style> </head> <body>';
	if ($title != "")
	{
		if ($result)
		{
			echo '<div class="login-success">
		<h1>' . $title . '</h1>
	    </div>';
		}
		else
		{
			echo '<div class="login-error-red">
		<h1>' . $title . '</h1>
		' . $info . '
	    </div>';
		}
	}
}
// display html form
function writeForm()
{
	echo '<script>
	    function checkForm() {
		if (document.forms.changepassword.elements[\'username\'].value.length == 0) {
		    alert(\'Please enter a value for the "User name" field\');
		        return false;
		    }
		    if (document.forms.changepassword.elements[\'oldpasswd\'].value.length == 0) {
		        alert(\'Please enter a value for the "Old Password" field\');
		        return false;
		    }
		    if (document.forms.changepassword.elements[\'newpasswd\'].value.length == 0) {
		        alert(\'Please enter a value for the "New Password" field\');
		        return false;
		    }
		    return true;
		} 
	</script>
	<div class="contactform">
	    <form action="' . $_SERVER[PHP_SELF] . '" method="post" onSubmit="return checkForm()" name="changepassword" class="login">
		<h1>Example Software<BR/>Internet: Change Password</h1>
		<input type="text" name="username" id="lblusername" maxlength="50" class="login-input" placeholder="Username (required)" autofocus>
		<input type="password" name="oldpasswd" id="lbloldpasswd" maxlength="50" class="login-input" placeholder="Old Password (required)">
		<input type="password" name="newpasswd" id="lblnewpasswd" maxlength="50" class="login-input" placeholder="New Password (required)">
		<input type="submit" id="passwdsubmit" name="Submit" value="Change password" class="login-submit">
		<input type="hidden" name="pwdchange" value="process" />
	    </form>
	</div>';
}
// display footer
function writeFoot()
{
	echo '</body>
</html>
';
}

function removeEleFromArr($arr, $srcneedle)
{
	foreach ($arr as $key => $ll)
	{
		if (strpos($ll, $srcneedle) !== false)
		{
			unset($arr[$key]);
		}
		else if (trim($ll) == "")
		{
			unset($arr[$key]);
		}
	}
	return $arr;
}

function cidrToRange($cidr)
{
	$range = array();
	$cidr = explode('/', $cidr);
	$range[0] = long2ip((ip2long($cidr[0])) & ((-1 << (32 - (int)$cidr[1]))));
	$range[1] = long2ip((ip2long($range[0])) + pow(2, (32 - (int)$cidr[1])) - 1);
	return $range;
}

function changeInPfSenseConfig($username, $newpassword)
{
	$fp = fopen("/cf/conf/config.xml","r+");
	while(! flock($fp, LOCK_EX)) {
		sleep(3);
	}
	$configContents = fread($fp,filesize("/cf/conf/config.xml"));
	$pos_1 = strpos($configContents, "<freeradius>");
	if ($pos_1 === false) {
		flock($fp, LOCK_UN);
		fclose($fp);
		return false;
	}
	$pos_2 = strpos($configContents, "<varusersusername>".$username."</varusersusername>", $pos_1);
	if ($pos_2 === false) {
		flock($fp, LOCK_UN);
		fclose($fp);
		return false;
	}
	$password_value_begin = strpos($configContents, "<varuserspassword>", $pos_2);
	if ($password_value_begin === false) {
		flock($fp, LOCK_UN);
		fclose($fp);
		return false;
	}
	$password_value_begin += 18;
	$password_value_end = strpos($configContents, "</varuserspassword>", $password_value_begin);
	if ($password_value_end === false) {
		flock($fp, LOCK_UN);
		fclose($fp);
		return false;
	}
	$newConfigContents1 = substr($configContents, 0, $password_value_begin);
	$newConfigContents1 .= $newpassword;
	$newConfigContents1 .= substr($configContents, $password_value_end);
	
	ftruncate($fp,0);
	rewind($fp);
	
	fwrite($fp, $newConfigContents1);
	flock($fp, LOCK_UN); // unlock the file
	fclose($fp);
	unlink("/tmp/config.cache");
}
?>