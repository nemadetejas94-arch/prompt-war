"""Serve pulsetriage/c (SnapFix) over HTTP and open it in the browser."""
import http.server
import pathlib
import socketserver
import threading
import webbrowser

TARGET = pathlib.Path(__file__).with_name("c")


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.split("?")[0] in ("/", "/index.html"):
            body = TARGET.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        else:
            self.send_error(404)

    def log_message(self, *args):
        pass


class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


def main():
    for port in range(8002, 8011):
        try:
            server = Server(("", port), Handler)
            break
        except OSError:
            continue
    else:
        raise SystemExit("Ports 8002-8010 are all busy.")

    url = f"http://localhost:{port}"
    print(f"SnapFix running at {url}  (press Ctrl+C to stop)")
    threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
        server.server_close()


if __name__ == "__main__":
    main()
