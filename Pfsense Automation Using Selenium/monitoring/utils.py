import shutil


def curl_available():
    return shutil.which("curl") is not None


def require_curl():
    curl_path = shutil.which("curl")
    if not curl_path:
        raise RuntimeError("curl executable was not found in PATH")
    return curl_path

