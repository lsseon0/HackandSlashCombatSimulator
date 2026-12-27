"""
Run the browser version of BattleSimulator V3.

Serves this project folder on http://127.0.0.1:8765 and opens simulator.html.
The page loads the real Python engine (core/, ai/, simulation/, data/) into
Pyodide, so the browser runs exactly the same code as the desktop version.
An internet connection is needed the first time to download Pyodide.

    python run_web.py            # default port 8765
    python run_web.py 9000       # another port

If the port is taken, the next free one is used automatically.
"""

import functools
import http.server
import os
import socket
import sys
import webbrowser


HOST = "127.0.0.1"
DEFAULT_PORT = 8765
PORT_TRIES = 20


class Server(http.server.ThreadingHTTPServer):
    # On Windows, address reuse lets two servers share one port silently, so
    # a taken port would never raise an error. Claim the port exclusively.
    allow_reuse_address = os.name != "nt"

    def server_bind(self):
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


def port_answers(port):
    """True if something already accepts connections (e.g. bound to 0.0.0.0)"""
    with socket.socket() as s:
        s.settimeout(0.3)
        return s.connect_ex((HOST, port)) == 0


def start_server(port, handler):
    """Listen on `port`, or the next free one, or any port the OS offers"""
    for candidate in range(port, min(port + PORT_TRIES, 65536)):
        if port_answers(candidate):
            continue
        try:
            return Server((HOST, candidate), handler)
        except OSError:
            continue  # taken or reserved by the system
    return Server((HOST, 0), handler)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    wanted = int(args[0]) if args else DEFAULT_PORT
    root = os.path.dirname(os.path.abspath(__file__))
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=root)
    server = start_server(wanted, handler)
    port = server.server_address[1]
    url = f"http://{HOST}:{port}/simulator.html"
    if port != wanted:
        print(f"Port {wanted} is in use, using {port} instead.")
    print(f"Serving {root}\nOpen {url}  (Ctrl+C to stop)", flush=True)
    if "--no-browser" not in sys.argv:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
