"""Keep the local documentation preview running across Zensical reloads."""

import subprocess
import sys


def main() -> int:
    args = sys.argv[1:]
    while True:
        # Zensical 0.1.6 can rebind before its previous listener closes on a
        # theme or config change. Only retry if this process first served.
        started = False
        retry = False
        with subprocess.Popen(
            [sys.executable, "-m", "zensical", "serve", *args],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        ) as server:
            assert server.stdout is not None
            try:
                for line in server.stdout:
                    if line.startswith("Serving "):
                        started = True
                    if started and line.startswith("Error: Address already in use"):
                        retry = True
                    else:
                        print(line, end="", flush=True)
            except KeyboardInterrupt:
                server.terminate()
                return 130

        if not retry or server.returncode != 1:
            return server.returncode

        print("Port still bound during reload; restarting Zensical.", flush=True)
        # The browser reconnects to the same URL; don't open another tab.
        args = [arg for arg in args if arg not in ("-o", "--open")]
