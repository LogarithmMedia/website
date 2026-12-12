"""Probe the website from inside its application container."""
from urllib.request import urlopen


if __name__ == "__main__":
    with urlopen("http://127.0.0.1:8080/healthz", timeout=3) as response:
        if response.status != 200 or response.read() != b"ok\n":
            raise SystemExit("Website health check failed")
