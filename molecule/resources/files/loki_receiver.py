"""Loopback mTLS receiver recording the Loki requests used by Molecule."""

import json
import ssl
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path


class LokiReceiver(BaseHTTPRequestHandler):
    """Record the request and response for each probe, including transient failures."""

    def log_request(self, code: int | str = "-", size: int | str = "-") -> None:
        """Keep HTTP access logs out of the journal being forwarded to this receiver."""

    def receive_entry(self) -> None:
        """Accept exactly one stream and one entry per request."""
        content_type = self.headers.get_content_type()
        if self.path != "/loki/api/v1/push" or content_type != "application/json":
            self.send_error(400)
            return
        (stream,) = json.loads(self.rfile.read(int(self.headers["Content-Length"])))["streams"]
        (entry,) = stream["values"]
        status = 204
        if entry[1].startswith("molecule-loki-journal"):
            output = Path("/run/molecule-loki-journal.jsonl")
            prior = output.read_text(encoding="utf-8") if output.exists() else ""
            attempts = len(prior.splitlines())
            status = (429, 503, 204)[min(attempts, 2)]
        elif stream["stream"]["app"] in {"molecule-pressure-journal", "molecule-pressure-file"}:
            output = Path("/run") / (stream["stream"]["app"] + ".jsonl")
        elif stream["stream"]["app"] == "molecule-replay-loki":
            output = Path("/run/molecule-loki-replay.jsonl")
        elif stream["stream"]["app"].startswith("molecule-loki-file"):
            output = Path("/run/molecule-loki-file.jsonl")
        else:
            self.send_response(204)
            self.end_headers()
            return
        with output.open("a", encoding="utf-8") as log:
            print(json.dumps({"stream": stream, "status": status}), file=log)
        self.send_response(status)
        self.send_header("Content-Length", "0")
        self.end_headers()

    do_POST = receive_entry


def main() -> None:
    """Serve the existing collector identity and require the test client certificate."""
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain("/run/rsyslog-collector.crt", "/run/rsyslog-collector.key")
    context.load_verify_locations("/run/rsyslog-client.crt")
    context.verify_mode = ssl.CERT_REQUIRED
    with HTTPServer(("127.0.0.1", 3100), LokiReceiver) as server:
        server.socket = context.wrap_socket(server.socket, server_side=True)
        server.serve_forever()


if __name__ == "__main__":
    main()
