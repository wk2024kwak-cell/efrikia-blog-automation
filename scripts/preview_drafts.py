"""Local preview server for drafts/*.md. Dev tool only -- not part of the shipped pipeline."""
import glob
import html
import os
import re
import socketserver
import sys
from http.server import BaseHTTPRequestHandler
from urllib.parse import unquote

DRAFTS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "drafts")

STYLE = """
body { font-family: -apple-system, "Apple SD Gothic Neo", "Malgun Gothic", sans-serif;
       background: #f6f5f1; color: #222; margin: 0; }
.wrap { max-width: 720px; margin: 0 auto; padding: 32px 24px 80px; }
h1 { font-size: 1.4rem; }
a { color: #a0522d; text-decoration: none; }
a:hover { text-decoration: underline; }
ul { list-style: none; padding: 0; }
li { padding: 12px 0; border-bottom: 1px solid #e3e0d8; display: flex; justify-content: space-between; gap: 12px; }
.date { color: #888; font-size: 0.85rem; white-space: nowrap; }
.meta { color: #666; font-size: 0.85rem; border-bottom: 1px solid #e3e0d8; padding-bottom: 12px; }
article h1 { font-size: 1.3rem; margin-top: 1.6em; }
article h2 { font-size: 1.1rem; margin-top: 1.4em; }
article blockquote { background: #fff3cd; border-left: 4px solid #e0a800; margin: 1em 0; padding: 10px 14px; font-size: 0.9rem; }
article p { line-height: 1.7; }
"""


def parse_draft(path: str):
    text = open(path, encoding="utf-8").read()
    front_matter = {}
    body = text
    if text.startswith("---\n"):
        end = text.find("\n---\n", 4)
        if end != -1:
            fm_text = text[4:end]
            body = text[end + 5:]
            for line in fm_text.splitlines():
                if ":" in line:
                    k, v = line.split(":", 1)
                    front_matter[k.strip()] = v.strip()
    title_match = re.search(r"^#\s+(.+)$", body, re.MULTILINE)
    title = title_match.group(1).strip() if title_match else os.path.basename(path)
    return front_matter, title, body


def inline_md(text: str) -> str:
    escaped = html.escape(text)
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", escaped)


def markdown_to_html(md_text: str) -> str:
    lines = md_text.split("\n")
    out = []
    para: list[str] = []

    def flush_para():
        if para:
            out.append(f"<p>{inline_md(' '.join(para))}</p>")
            para.clear()

    for line in lines:
        stripped = line.strip()
        if not stripped:
            flush_para()
        elif stripped.startswith("## "):
            flush_para()
            out.append(f"<h2>{inline_md(stripped[3:])}</h2>")
        elif stripped.startswith("# "):
            flush_para()
            out.append(f"<h1>{inline_md(stripped[2:])}</h1>")
        elif stripped.startswith("> "):
            flush_para()
            out.append(f"<blockquote>{inline_md(stripped[2:])}</blockquote>")
        else:
            para.append(stripped)
    flush_para()
    return "\n".join(out)


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = unquote(self.path)
        if path in ("/", ""):
            self.serve_index()
        elif path.startswith("/draft/"):
            self.serve_draft(path[len("/draft/"):])
        else:
            self.send_error(404)

    def serve_index(self):
        files = sorted(glob.glob(os.path.join(DRAFTS_DIR, "*.md")))
        rows = []
        for f in files:
            front_matter, title, _ = parse_draft(f)
            name = os.path.basename(f)
            date = front_matter.get("source_date", "")
            rows.append(
                f'<li><a href="/draft/{html.escape(name)}">{html.escape(title)}</a>'
                f'<span class="date">{html.escape(date)}</span></li>'
            )
        list_html = "<ul>" + "".join(rows) + "</ul>" if rows else "<p>아직 초안이 없습니다.</p>"
        self.respond(
            "<!doctype html><html><head><meta charset=\"utf-8\">"
            f"<title>efrikia 블로그 초안 미리보기</title><style>{STYLE}</style></head>"
            f"<body><div class=\"wrap\"><h1>생성된 초안 목록</h1>{list_html}</div></body></html>"
        )

    def serve_draft(self, filename: str):
        path = os.path.join(DRAFTS_DIR, filename)
        if not os.path.isfile(path) or os.path.commonpath([os.path.abspath(path), DRAFTS_DIR]) != DRAFTS_DIR:
            self.send_error(404)
            return
        front_matter, title, body_md = parse_draft(path)
        body_html = markdown_to_html(body_md)
        source_url = front_matter.get("source_url", "")
        meta = (
            f'<p class="meta">원문: <a href="{html.escape(source_url)}">{html.escape(source_url)}</a> '
            f"&middot; {html.escape(front_matter.get('source_date', ''))}</p>"
        )
        self.respond(
            "<!doctype html><html><head><meta charset=\"utf-8\">"
            f"<title>{html.escape(title)}</title><style>{STYLE}</style></head>"
            f'<body><div class="wrap"><p><a href="/">← 목록으로</a></p>{meta}'
            f"<article>{body_html}</article></div></body></html>"
        )

    def respond(self, body: str):
        encoded = body.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def log_message(self, format, *args):
        pass


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    with socketserver.TCPServer(("127.0.0.1", port), Handler) as httpd:
        print(f"Serving drafts preview at http://127.0.0.1:{port}/")
        httpd.serve_forever()
