"""Single-user loopback review desk. Actions are serialized by HTTPServer."""

import html
import secrets
import tempfile
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs
from factory import workflow as w
from factory.common import PROJECTS, read


def serve(p, port):
    token = secrets.token_urlsafe(32)

    class Handler(BaseHTTPRequestHandler):
        def reply(self, body, status=200, kind="text/html; charset=utf-8"):
            data = body.encode() if isinstance(body, str) else body
            self.send_response(status)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if self.path == "/export.zip":
                try:
                    data = w.export(p).read_bytes()
                except (ValueError, OSError, KeyError):
                    return self.reply("Approve a reviewed package first", 409)
                return self.reply(data, kind="application/zip")
            if self.path.startswith("/media/"):
                name = self.path.removeprefix("/media/")
                if name not in {
                    "s1.jpg",
                    "s2.jpg",
                    "s3.jpg",
                    "s4.jpg",
                    "thumbnail-1.jpg",
                    "thumbnail-2.jpg",
                }:
                    return self.reply("Missing", 404)
                file = w.review_dir(p) / name
                if not file.exists():
                    return self.reply("Missing", 404)
                return self.reply(file.read_bytes(), kind="image/jpeg")
            if self.path != "/":
                return self.reply("Missing", 404)
            e = html.escape
            m = (
                read(p / "package.json")
                if (p / "package.json").exists()
                else {"stage": "new"}
            )
            stage = m["stage"]
            body = (
                "<h1>What If production desk</h1><p>"
                + e(stage)
                + " · Manual provider · $0</p>"
            )
            body += "<p>Model-assisted: manual story answers. Deterministic: picture selection, packaging and validation.</p>"
            if stage == "new":
                series = sorted(
                    {
                        x.parent.name.rsplit("-s", 1)[0]
                        for x in PROJECTS.glob("naruto-*/handover.json")
                    }
                )
                body += (
                    '<label>Series <input form="action" name="series" list="series" required></label><datalist id="series">'
                    + "".join("<option>" + e(x) + "</option>" for x in series)
                    + "</datalist>"
                )
            labels = {
                "new": "Save premise",
                "premise": "Approve direction",
                "direction": "Generate draft",
                "draft": "Approve review",
            }
            for name in (
                "premise.md",
                "direction.json",
                "packaging/titles.json",
                "reports/counter_proof.json",
                "reports/validators.json",
                "handover/series_state.json",
            ):
                if (p / name).is_file():
                    body += (
                        "<details open><summary>"
                        + e(name)
                        + "</summary><pre>"
                        + e((p / name).read_text())
                        + "</pre></details>"
                    )
            if stage in ("draft", "approved"):
                for f in sorted((p / "segments").glob("*/shorts.json")):
                    body += (
                        "<details><summary>"
                        + e(f.parent.name)
                        + " Shorts</summary><pre>"
                        + e(f.read_text())
                        + "</pre></details>"
                    )
                for name in [
                    "s1.jpg",
                    "s2.jpg",
                    "s3.jpg",
                    "s4.jpg",
                    "thumbnail-1.jpg",
                    "thumbnail-2.jpg",
                ]:
                    body += f'<img width="350" alt="{name}" src="/media/{name}">'
            if stage == "approved":
                body += '<p><a href="/export.zip" download>Export approved ZIP</a></p>'
            if stage in ("premise", "draft"):
                body += f'<form method="post" action="/reject"><input type="hidden" name="token" value="{token}"><label>Requested changes <input required name="reason"></label><button>Request revision</button></form>'
            if stage in labels:
                body += f'<form id="action" method="post" action="/{stage}"><input type="hidden" name="token" value="{token}">'
                if stage != "draft":
                    field = (
                        "Premise" if stage == "new" else "Manual provider answer (JSON)"
                    )
                    body += f'<label>{field}<textarea required name="answer"></textarea></label>'
                body += "<button>" + labels[stage] + "</button></form>"
            self.reply(
                "<!doctype html><meta charset=utf-8><title>What If production desk</title><style>body{font:17px system-ui;max-width:920px;margin:3em auto;background:#faf8f1;color:#202936}textarea,button{display:block;padding:12px;margin:12px 0}textarea{width:95%;min-height:10em}pre{white-space:pre-wrap}summary{cursor:pointer}button{background:#283f48;color:white;border:0}</style>"
                + body
            )

        def do_POST(self):
            try:
                size = int(self.headers.get("Content-Length", 0))
                if not 0 < size <= 2_000_000:
                    return self.reply("Invalid length", 413)
                fields = parse_qs(self.rfile.read(size).decode())
                if fields.get("token") != [token]:
                    return self.reply("Invalid form", 403)
                if self.path == "/new":
                    w.new(p, fields["answer"][0], fields["series"][0])
                elif self.path in ("/premise", "/direction"):
                    with tempfile.NamedTemporaryFile(mode="w", suffix=".json") as file:
                        file.write(fields["answer"][0])
                        file.flush()
                        if self.path == "/premise":
                            w.direction(p, file.name)
                        else:
                            w.generate(p, file.name)
                            from factory.common import write

                            write(p / "reports/validators.json", w.check(p))
                elif self.path == "/reject":
                    from factory.common import write

                    m = read(p / "package.json")
                    if m["stage"] not in ("premise", "draft"):
                        raise ValueError("Revision unavailable at this stage")
                    m.setdefault("revision_requests", []).append(
                        {"reason": fields["reason"][0], "at": w.timestamp()}
                    )
                    if m["stage"] == "draft":
                        m["stage"] = "direction"
                    write(p / "package.json", m)
                elif self.path == "/draft":
                    w.review(p, actor="local review operator")
                else:
                    return self.reply("Missing", 404)
                self.send_response(303)
                self.send_header("Location", "/")
                self.end_headers()
            except (ValueError, KeyError, OSError, TypeError) as err:
                self.reply(html.escape(str(err)), 400)

    HTTPServer(("127.0.0.1", port), Handler).serve_forever()
