#!/usr/bin/env python3
"""The kit's own engine: the Google Maps scraper's HTTP API and web UI, on this machine only.

    python3 engine/serve.py               # port from SCRAPER_PORT (environment, then .env), default 8080
    python3 engine/serve.py --port 8190

Normally started by `python3 scripts/engine.py start`, or by `docker compose up -d` (the Dockerfile). It speaks the API of the engine the kit used
before (POST/GET/DELETE /api/v1/jobs, /api/v1/jobs/{id}/download, the same job body and "Status"
values), so scripts/scrape.py, the skill and the slash commands work unchanged; jobs also carry Error
and Progress, resume after a restart, and download as CSV or JSON. It listens on
127.0.0.1 (and ::1) only, or on 0.0.0.0 inside the Docker image, where Docker publishes the port on
the host's 127.0.0.1 only. Either way it refuses a foreign Host (DNS rebinding, 421) or Origin (cross-site
posts, 403); with SCRAPER_API_KEY set it also wants that X-API-Key (401). No telemetry: it talks to
Google Maps, for email or socials jobs to the businesses' own websites, and for verify_emails jobs
to Google's public DNS (dns.google), nothing else.
Standard library only.

Modificado em 2026-12-03 para o google-maps-leads-br (Liga da I.A): painel em português
(engine/painel.html) com visualizador de leads, nichos em PT, cidades do Brasil primeiro, jobs com
radar e CNPJ (a consulta de CNPJ fala com a BrasilAPI, só quando o job pede), e PUT
/api/v1/jobs/{id}/leads, por onde o scripts/scrape.py entrega a lista enriquecida que o Ver leads mostra.
"""
import argparse, csv, gzip, hmac, html, io, json, os, re, secrets, signal, socket, socketserver, sqlite3, sys, threading, unicodedata, zlib
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import browser, jobs  # noqa: E402

for _stream in (sys.stdout, sys.stderr):  # ✓ and accented names on a Windows cp1252 console
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

VERSION = "2.5.2"  # versão do motor do kit original em que esta adaptação se baseia
MARK = f"gmskit-engine/{VERSION}"  # X-Engine header: tells scripts/engine.py this engine from others
LIGA_VERSION = "1.0.0"  # versão do google-maps-leads-br, a que o painel mostra e compara com as releases
REPO = "https://github.com/Liga-da-I-A/google-maps-leads-br"
UPSTREAM = "https://github.com/Mahanaicoach/google-maps-scraper-kit"
# Aviso de versão nova no painel: o navegador pergunta ao GitHub pela última release uma vez por dia
# (JSON público, nada sobre o usuário vai no pedido) e mostra uma linha quando ela é mais nova.
RELEASES = "https://api.github.com/repos/Liga-da-I-A/google-maps-leads-br/releases/latest"
# O campo "O quê" do painel sugere presets/nichos-br.json (aceita também texto livre) e o "Onde" só aceita
# presets/cities.tsv.gz (GeoNames cities1000, CC BY 4.0: name, region, country code, lat, lon, biggest first).
PRESETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "presets")


def load_types(folder=None, name="nichos-br.json"):
    """The What list; [] with one warning when the file is missing or broken, so the API and the scripts
    still work (only the web UI's What box is empty)."""
    try:
        with open(os.path.join(folder or PRESETS, name), encoding="utf-8") as f:
            types = json.load(f)
        if not isinstance(types, list) or not all(isinstance(t, str) for t in types):
            raise ValueError("not a list of names")
        return types
    except (OSError, ValueError) as e:
        print(f"presets/{name} unusable ({e.__class__.__name__}): the What box will be empty", file=sys.stderr)
        return []


TYPES = load_types()
TYPES_JS = json.dumps(TYPES).replace("</", "<\\/")  # the What list, inlined in the page script
_cities, _cities_lock = None, threading.Lock()
ENV_KEYS = ("SCRAPER_PORT", "SCRAPER_API_KEY", "SCRAPER_HEADLESS")
MAX_BODY = 1 << 20
LOCAL = r"(localhost|127\.0\.0\.1|\[::1\])"
HOST_OK = re.compile(rf"^{LOCAL}(:\d{{1,5}})?$", re.I)
ORIGIN_OK = re.compile(rf"^https?://{LOCAL}(:\d{{1,5}})?$", re.I)
JOB_PATH = re.compile(r"^/api/v1/jobs/([0-9a-f-]{36})(/download)?$")
LEADS_PATH = re.compile(r"^/api/v1/jobs/([0-9a-f-]{36})/leads$")  # a lista enriquecida do scripts/scrape.py
LEADS_MAX_BODY = 16 << 20
JOB_ID = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")
_log_lock = threading.Lock()
_REPLIED = object()  # body() answered the request itself (a bad body)


def file_name(job, jid):
    """"bakery-in-portland-or-c063a815": the job's search, then the start of its id; the web UI names
    its downloads the same way (fileName in PAGE)."""
    s = unicodedata.normalize("NFKD", (job or {}).get("Name") or "")
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    return (re.sub(r"[^a-z0-9]+", "-", s).strip("-")[:60] or "results") + "-" + jid[:8]


FOLD = str.maketrans({"ł": "l", "ø": "o", "đ": "d", "ı": "i", "ß": "ss", "æ": "ae", "œ": "oe", "þ": "th"})


def fold(s):
    """"sao paulo sp br" for "São Paulo, SP, BR": accents dropped (also ł, ø, ı...), lower case, punctuation
    as single spaces."""
    s = "".join(c for c in unicodedata.normalize("NFKD", s.lower().translate(FOLD)) if not unicodedata.combining(c))
    return " ".join(re.sub(r"[\W_]+", " ", s).split())


def cities():
    """Every city as one "folded label<TAB>label<TAB>lat<TAB>lon<TAB>country" line, biggest first. Read on the
    first lookup, then kept (about 35 MB)."""
    global _cities
    with _cities_lock:
        if _cities is None:
            rows = []
            try:
                with gzip.open(os.path.join(PRESETS, "cities.tsv.gz"), "rt", encoding="utf-8") as f:
                    for line in f:
                        name, admin, cc, lat, lon = line.rstrip("\n").split("\t")
                        label = ", ".join([name] + ([admin] if admin and admin != name else []) + [cc])
                        rows.append("\t".join((fold(label), label, lat, lon, cc)))
            except (OSError, EOFError, ValueError, zlib.error) as e:  # missing, truncated, corrupt or odd file: what was read, once
                log(f"presets/cities.tsv.gz unusable after {len(rows)} cities ({e.__class__.__name__})")
            _cities = rows
    return _cities


def find_cities(q, limit=20):
    """As maiores cidades cujo "nome, estado, país" começa com q, as do Brasil primeiro; sem q, as maiores do Brasil."""
    raw, q, br, rest = q.strip(), fold(q), [], []
    if raw and not q:  # punctuation only: nothing can start with it
        return []
    for row in cities():  # ponytail: a linear scan, about 30 ms; a prefix index if lookups ever lag
        if row.startswith(q) if q else row.endswith("\tBR"):
            _, label, lat, lon, cc = row.split("\t")
            (br if cc == "BR" else rest).append({"label": label, "lat": lat, "lon": lon, "country": cc})
            if len(br) == limit:
                break
    return (br + rest)[:limit]


def log(msg):
    """One line on stderr with a UTC timestamp and its offset. Counts only, never scraped values.
    A log that cannot be written (full disk, closed stderr) is dropped, never raised."""
    with _log_lock:
        try:
            print(f"{jobs.utc_now()} {msg}", file=sys.stderr, flush=True)
        except (OSError, ValueError):
            pass


def env_value(v):
    """A .env value: quotes stripped, a trailing " # comment" dropped unless it sits inside the quotes
    (then docker compose keeps it too). Same rule as scripts/scrape.py."""
    v = v.strip()
    if v[:1] in ("\"", "'") and v[0] in v[1:]:
        return v[1:v.index(v[0], 1)]
    return v.split(" #", 1)[0].strip()


def read_env():
    """SCRAPER_PORT, SCRAPER_API_KEY and SCRAPER_HEADLESS: the environment wins, then the kit's .env (last line wins,
    as in docker compose and scripts/scrape.py)."""
    found = {}
    try:
        with open(os.path.join(browser.KIT, ".env"), encoding="utf-8-sig", errors="replace") as f:
            for line in f:
                k, sep, v = line.strip().removeprefix("export ").partition("=")
                if sep and k.strip() in ENV_KEYS:
                    found[k.strip()] = env_value(v)
    except OSError:
        pass
    return {k: os.environ.get(k, found.get(k, "")) for k in ENV_KEYS}


JOB_PROPS = {
    "name": {"type": "string", "description": "any label"},
    "keywords": {"type": "array", "items": {"type": "string"}, "description": "searches, run one after another"},
    "lang": {"type": "string", "description": "2-letter interface language, e.g. en (category names, hours text)"},
    "country": {"type": "string", "description": "2-letter country Google ranks and formats results for, e.g. us "
                                                 "(default: the country of this machine's IP)"},
    "lat": {"type": "string", "description": "the map's centre, e.g. \"30.2672\"; send lat and lon both, or neither "
                                             "(then Google places the search by the keyword, e.g. \"cafes in Austin TX\")"},
    "lon": {"type": "string", "description": "e.g. \"-97.7431\""},
    "max_time": {"type": "integer", "description": "seconds"},
    "depth": {"type": "integer", "description": "result batches per keyword, about 20 places each (default 1)"},
    "zoom": {"type": "integer", "description": "map zoom 1-21 (default 15)"},
    "email": {"type": "boolean", "description": "visit each website's homepage for emails"},
    "verify_emails": {"type": "boolean", "description": "with email: check each address's domain over DNS (dns.google), "
                                                       "drop domains that do not exist, add email_host"},
    "browser_sites": {"type": "boolean", "description": "optional Playwright retry when HTTP finds no email or social links; adds website_fetch_status"},
    "socials": {"type": "boolean", "description": "visit each website's homepage for Instagram, Facebook, LinkedIn, "
                                                 "TikTok, YouTube and X links"},
    "reviews_max": {"type": "integer", "description": "0-5 reviews per place from its panel, one page load per place (headless supported)"},
    "proxies": {"type": "array", "items": {"type": "string"},
                "description": "http(s)://[user:pass@]host:port or socks5://host:port; one per keyword in turn, "
                               "and the next one when Google refuses a keyword"},
    "radius": {"type": "integer", "description": "accepted, not used"},
    "fast_mode": {"type": "boolean", "description": "accepted, not used"},
}
OPENAPI = {
    "openapi": "3.0.3",
    "info": {"title": "Google Maps Scraper Kit engine", "version": VERSION,
             "description": "Local only. Create a job, poll its Status until ok or failed (Progress says how far "
                            "it is), download the CSV or JSON. A job the engine was stopped in the middle of "
                            f"resumes from its last finished keyword on the next start. Source and docs: {REPO}"},
    "paths": {
        "/api/v1/jobs": {
            "get": {"summary": "List jobs, newest first (null when there are none)"},
            "post": {"summary": "Create a job; returns 201 {\"id\": \"<uuid>\"}, or 422 {\"code\", \"message\"}",
                     "requestBody": {"content": {"application/json": {"schema": {
                         "type": "object", "required": ["name", "keywords", "lang", "max_time"],
                         "properties": JOB_PROPS}}}}}},
        "/api/v1/jobs/{id}": {
            "get": {"summary": "One job: ID, Name, Date, Status (pending, working, ok, failed), Data (proxy "
                               "passwords masked), Error, Progress (keywords_done, keywords_total, places, percent, "
                               "stage: queued, search, reviews, websites or done)"},
            "delete": {"summary": "Delete a job and its results (stops it if it is running)"}},
        "/api/v1/jobs/{id}/download": {"get": {"summary": "The job's CSV, the rows so far while it works; "
                                                          "?format=leads for the 8 lead fields and socials with junk "
                                                          "emails dropped, as scripts/scrape.py writes them; "
                                                          "?format=json for a JSON array of the same rows"}},
        "/api/v1/jobs/{id}/leads": {"put": {"summary": "Stores the enriched lead list scripts/scrape.py wrote "
                                                     "({colunas, linhas}); the panel's Ver leads shows it instead of "
                                                     "the raw rows"}},
        "/api/v1/cities": {"get": {"summary": "Up to 20 cities for the web UI's Where box, each {label, lat, lon, "
                                              "country}: ?q=aus gives the biggest whose \"name, region, country\" "
                                              "starts with it, Brazil first, no q the biggest Brazilian cities (GeoNames, CC BY 4.0)"}},
        "/api/openapi.json": {"get": {"summary": "This description as OpenAPI JSON (the page at /api/docs shows it)"}},
    },
}


def docs_page(nonce):
    """/api/docs: OPENAPI as a plain HTML page (no scripts, nothing loaded from elsewhere)."""
    e = html.escape
    out = [f"<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\">"
           "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"><title>Engine API</title>"
           f"<style nonce=\"{nonce}\">:root {{ color-scheme: light dark; }} body {{ margin: 0 auto; max-width: 960px; "
           "padding: 16px; font: 15px/1.45 system-ui, -apple-system, Segoe UI, sans-serif; }} code {{ font-size: .95em; }} "
           "table {{ width: 100%; border-collapse: collapse; }} th, td {{ text-align: left; vertical-align: top; "
           "padding: 4px 6px; border-bottom: 1px solid #8884; }} .m {{ font-weight: 600; }}</style></head><body>",
           f"<h1>{e(OPENAPI['info']['title'])} {e(VERSION)}</h1><p>{e(OPENAPI['info']['description'])}</p>",
           "<p><a href=\"/\">Web UI</a> · <a href=\"/api/openapi.json\">OpenAPI JSON</a> · "
           "With SCRAPER_API_KEY set, send it as an <code>X-API-Key</code> header.</p>"]
    for path, ops in OPENAPI["paths"].items():
        for method, op in ops.items():
            out.append(f"<h2><span class=\"m\">{e(method.upper())}</span> <code>{e(path)}</code></h2><p>{e(op['summary'])}</p>")
            schema = op.get("requestBody", {}).get("content", {}).get("application/json", {}).get("schema")
            if schema:
                out.append("<table><tr><th>Field</th><th>Type</th><th>Required</th><th>Meaning</th></tr>")
                for name, prop in schema["properties"].items():
                    out.append(f"<tr><td><code>{e(name)}</code></td><td>{e(prop['type'])}</td>"
                               f"<td>{'yes' if name in schema['required'] else ''}</td>"
                               f"<td>{e(prop.get('description', ''))}</td></tr>")
                out.append("</table>")
    out.append("</body></html>")
    return "".join(out)


def load_page():
    """O painel (engine/painel.html), com marcadores {{NOME}} que a rota "/" preenche."""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "painel.html"), encoding="utf-8") as f:
        return f.read()


PAGE = load_page()


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "gmskit-engine"
    sys_version = ""
    timeout = 30  # a client that stalls mid-body or idles on keep-alive would otherwise pin a thread for good

    def log_message(self, fmt, *args):  # errors are logged by reply(); polls would flood the log
        pass

    def reply(self, code, body=b"", ctype="application/json", headers=()):
        if ctype == "application/json":
            body = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Engine", MARK)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cache-Control", "no-store")
        for k, v in headers:
            self.send_header(k, v)
        if self.close_connection:  # tell the client too, so it never reuses the socket
            self.send_header("Connection", "close")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)
        if code >= 400:
            log(f"{self.command} {self.path.split('?')[0]!r} -> {code}")  # repr: no control characters in the log

    def fail(self, code, message):
        if self.command != "GET":  # a refused POST or DELETE may leave its body unread on the socket
            self.close_connection = True
        self.reply(code, {"code": code, "message": message})

    def guard(self):
        """Host (DNS rebinding) and Origin (cross-site posts) checks, plus the optional key."""
        host = self.headers.get("Host", "")
        if not HOST_OK.match(host):
            self.close_connection = True
            self.fail(421, "this engine answers to localhost only")
            return False
        origin = self.headers.get("Origin")  # only this page: a dev server on another local port is another site
        if origin is not None and not (ORIGIN_OK.match(origin) and origin.split("://", 1)[1].lower() == host.lower()):
            self.close_connection = True
            self.fail(403, "requests from other websites are refused")
            return False
        key, path = self.server.api_key, self.path.split("?")[0]
        if key and path not in ("/", "/api/docs", "/api/openapi.json") and not hmac.compare_digest(
                self.headers.get("X-API-Key", "").encode("latin-1", "replace"), key.encode()):  # headers arrive as latin-1
            self.fail(401, "missing or wrong X-API-Key")
            return False
        return True

    def body(self, limit=MAX_BODY):
        if "chunked" in (self.headers.get("Transfer-Encoding") or "").lower():
            self.close_connection = True
            self.fail(411, "send a Content-Length")
            return _REPLIED
        try:
            n = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            n = -1
        if not 0 <= n <= limit:
            self.close_connection = True
            self.fail(413 if n > limit else 400, f"the body must be {limit >> 20} MB or less")
            return _REPLIED
        try:
            return json.loads(self.rfile.read(n) or b"null")
        except (ValueError, RecursionError):  # bad JSON, bad UTF-8, or nested too deep to parse
            self.fail(400, "the body is not valid JSON")
            return _REPLIED

    def download(self, jid, query=""):
        data = self.server.store.read_csv(jid) if JOB_ID.match(jid or "") else None
        name = file_name(self.server.store.get(jid) if data is not None else None, jid or "")
        if data is None:
            return self.fail(404, "no results for this job (yet)")
        fmt = urllib.parse.parse_qs(query).get("format", ["csv"])[0]
        if fmt == "json":  # the same rows, every value a string, as in the CSV
            rows = list(csv.DictReader(io.StringIO(data.decode("utf-8", "replace"))))
            return self.reply(200, json.dumps(rows, ensure_ascii=False).encode(), "application/json; charset=utf-8",
                              [("Content-Disposition", f'attachment; filename="{name}.json"')])
        if fmt == "leads":
            return self.reply(200, jobs.leads_csv(data), "text/csv; charset=utf-8",
                              [("Content-Disposition", f'attachment; filename="{name}-leads.csv"')])
        if fmt == "painel":  # o visualizador de leads do painel: as colunas da lista de leads e o link do Maps
            rows, cols = jobs.lead_rows(data)
            linhas = [dict({c: r.get(c, "") for c in cols}, link=r.get("link", "")) for r in rows]
            enriched = self.server.store.read_leads(jid)
            if enriched:  # o scrape.py entregou a lista com radar, CNPJ e e-mails: ela vale mais que a crua
                cols, rows = enriched
                links = {(r.get("title", ""), r.get("address", "")): r.get("link", "") for r in linhas}
                linhas = [dict(r, link=r.get("link") or links.get((r.get("title", ""), r.get("address", "")), ""))
                          for r in rows]
            return self.reply(200, json.dumps({"colunas": cols, "linhas": linhas}, ensure_ascii=False).encode(),
                              "application/json; charset=utf-8")
        if fmt != "csv":
            return self.fail(400, "format must be csv, leads, painel or json")
        self.reply(200, jobs.guard_csv(data), "text/csv; charset=utf-8",  # a spreadsheet opens it: no formulas
                   [("Content-Disposition", f'attachment; filename="{name}.csv"')])

    def do_GET(self):
        if not self.guard():
            return
        path, _, query = self.path.partition("?")
        store = self.server.store
        if path == "/api/v1/jobs":  # null when empty, as before: the docs' health check
            return self.reply(200, [jobs.public(j) for j in store.all()] or None)
        m = JOB_PATH.match(path)
        if m:
            if m.group(2):
                return self.download(m.group(1), query)
            job = store.get(m.group(1))
            return self.reply(200, jobs.public(job)) if job else self.fail(404, "job not found")
        if path == "/download":  # the old web UI's download link
            return self.download(urllib.parse.parse_qs(query).get("id", [""])[0], query)
        if path == "/api/docs":
            nonce = secrets.token_urlsafe(16)
            csp = f"default-src 'none'; style-src 'nonce-{nonce}'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
            return self.reply(200, docs_page(nonce).encode(), "text/html; charset=utf-8",
                              [("Content-Security-Policy", csp)])
        if path == "/api/v1/cities":
            return self.reply(200, find_cities(urllib.parse.parse_qs(query).get("q", [""])[0][:100]))
        if path == "/api/openapi.json":
            return self.reply(200, OPENAPI)
        if path == "/":
            nonce = secrets.token_urlsafe(16)
            csp = (f"default-src 'none'; script-src 'nonce-{nonce}'; style-src 'nonce-{nonce}'; "
                   "connect-src 'self' https://api.github.com; img-src 'self' data:; "
                   "form-action 'self'; base-uri 'none'; "
                   "frame-ancestors 'none'")
            page = PAGE
            for k, v in (("NONCE", nonce), ("VERSION", LIGA_VERSION), ("REPO", REPO), ("UPSTREAM", UPSTREAM),
                         ("RELEASES", RELEASES), ("TYPES", TYPES_JS)):
                page = page.replace("{{" + k + "}}", v)
            page = page.encode()
            return self.reply(200, page, "text/html; charset=utf-8", [("Content-Security-Policy", csp)])
        self.fail(404, "not found")

    do_HEAD = do_GET  # the same headers (X-Engine included), no body

    def do_PUT(self):
        """PUT /api/v1/jobs/{id}/leads: o scripts/scrape.py entrega a lista enriquecida, que o painel mostra."""
        if not self.guard():
            return
        m = LEADS_PATH.match(self.path.split("?")[0])
        if not m:
            return self.fail(404, "not found")
        body = self.body(LEADS_MAX_BODY)
        if body is _REPLIED:
            return
        try:
            cols, rows = jobs.valid_leads(body)
        except ValueError as e:
            return self.fail(422, str(e))
        try:
            saved = self.server.store.save_leads(m.group(1), cols, rows)
        except OSError as e:
            return self.fail(500, f"could not store the leads: {e}")
        if not saved:
            return self.fail(404, "job not found")
        log(f"job {m.group(1)}: {len(rows)} enriched lead(s) stored for the panel")
        self.reply(200, {"linhas": len(rows)})

    def do_POST(self):
        if not self.guard():
            return
        if self.path.split("?")[0] != "/api/v1/jobs":
            return self.fail(404, "not found")
        body = self.body()
        if body is _REPLIED:
            return
        try:
            name, data = jobs.validate(body)
        except ValueError as e:
            return self.fail(422, str(e))
        try:
            jid = self.server.store.create(name, data)
        except (UnicodeEncodeError, ValueError) as e:  # validate() keeps these out; a belt for the braces
            return self.fail(422, f"invalid body: {e}")
        except sqlite3.Error as e:  # a full disk or a locked database: answer, do not drop the connection
            return self.fail(500, f"could not store the job: {e}")
        self.server.worker.wake.set()
        log(f"job {jid} created: {len(data['keywords'])} keyword(s)")
        self.reply(201, {"id": jid})

    def do_DELETE(self):
        if not self.guard():
            return
        m = JOB_PATH.match(self.path.split("?")[0])
        if not m or m.group(2):
            return self.fail(404, "not found")
        if not self.server.store.delete(m.group(1)):  # delete first: a job claimed after the cancel sees it is gone
            return self.fail(404, "job not found")
        self.server.worker.cancel(m.group(1))
        log(f"job {m.group(1)} deleted")
        self.reply(200, {"message": "deleted"})


class Server(ThreadingHTTPServer):
    allow_reuse_address = os.name != "nt"  # on Windows SO_REUSEADDR would let a second server share the port
    daemon_threads = True

    def server_bind(self):
        # HTTPServer.server_bind also calls socket.getfqdn(), a reverse DNS lookup that took over
        # 30 s on a macOS runner before the engine could answer. The name is never used here.
        socketserver.TCPServer.server_bind(self)
        self.server_name, self.server_port = "localhost", self.server_address[1]


def port_taken(port):
    """True if something answers on 127.0.0.1:port. With SO_REUSEADDR, macOS lets a new server bind
    127.0.0.1:port while another listens on *:port (the Docker engine), and takes its traffic."""
    try:
        socket.create_connection(("127.0.0.1", port), timeout=1).close()
        return True
    except OSError:
        return False


class Server6(Server):
    address_family = socket.AF_INET6


def lock_data(folder):
    """An exclusive lock on <folder>/engine.lock, held for the engine's life: a second engine on the same
    data (serve.py --port N by hand) would flip the first one's job to pending and cut its CSV."""
    os.makedirs(folder, exist_ok=True)
    f = open(os.path.join(folder, "engine.lock"), "a+")
    try:
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        f.close()
        raise OSError("its engine.lock is held")
    return f


def in_container():
    """True inside a Docker or Podman container (each leaves its marker file at the root)."""
    return os.path.exists("/.dockerenv") or os.path.exists("/run/.containerenv")


def make_servers(port, store, worker, api_key="", host="127.0.0.1"):
    """The server on host:port. On 127.0.0.1 also one on [::1]:port when this machine has IPv6
    loopback (Windows tries ::1 first for "localhost" and waits ~2 s before falling back)."""
    if port and port_taken(port):
        raise OSError(f"something already listens on port {port}")
    servers = [Server((host, port), Handler)]
    if host == "127.0.0.1":
        try:
            servers.append(Server6(("::1", servers[0].server_address[1]), Handler))
        except OSError:
            pass
    for s in servers:
        s.store, s.worker, s.api_key = store, worker, api_key
    return servers


def main():
    ap = argparse.ArgumentParser(description="The kit's Google Maps engine (local HTTP API and web UI).")
    ap.add_argument("--port", type=int, help="default: SCRAPER_PORT from the environment or .env, else 8080")
    ap.add_argument("--data", default=os.path.join(browser.HOME, "data"), help="jobs and results folder")
    ap.add_argument("--host", default="127.0.0.1", choices=("127.0.0.1", "0.0.0.0"),
                    help="0.0.0.0 is for the Docker image only, where Docker publishes the port on the "
                         "host's 127.0.0.1 (default: 127.0.0.1)")
    a = ap.parse_args()
    if a.host != "127.0.0.1" and not in_container():
        # On a laptop or server 0.0.0.0 opens the engine to the network: the Host check stops DNS
        # rebinding from a browser, not a machine that sends "Host: localhost" itself.
        sys.exit("✗ --host 0.0.0.0 is for the Docker image only. On this machine the engine listens on "
                 "127.0.0.1, which keeps other machines out.")
    env = read_env()
    try:
        port = a.port or int(env["SCRAPER_PORT"] or 8080)
    except ValueError:
        sys.exit(f"✗ SCRAPER_PORT is not a number: {env['SCRAPER_PORT']!r}")
    browser.make_home()
    browser.sweep_profiles()
    try:
        hold = lock_data(a.data)  # noqa: F841 - held for the engine's life
    except OSError as e:
        sys.exit(f"✗ Another engine already uses {a.data}: {e}. Stop it first (python3 scripts/engine.py stop, "
                 "or docker compose stop).")
    store = jobs.Store(a.data)
    headless = env["SCRAPER_HEADLESS"].strip().lower() not in ("0", "false", "no", "off")
    worker = jobs.Worker(store, log, headless=headless)
    try:
        servers = make_servers(port, store, worker, env["SCRAPER_API_KEY"], a.host)
    except OSError as e:
        sys.exit(f"✗ Cannot listen on {a.host}:{port}: {e}")
    # Only now: an engine that cannot bind (another one runs on this data) must not touch its jobs.
    resumed, failed = store.recover()
    if resumed:
        log(f"{resumed} job(s) were still working when the engine last stopped: they resume from their last "
            "finished keyword")
    if failed:
        log(f"{failed} job(s) stopped mid-run {jobs.MAX_RESUMES + 1} times: marked failed, rows kept")
    try:
        imported = store.import_kit1(os.path.join(browser.HOME, "kit1"), log)
    except Exception as e:  # the old jobs never stop the engine from starting
        imported = 0
        log(f"kit 1.x jobs not imported, tried again on the next start: {type(e).__name__}: {e}")
    if imported:
        log(f"{imported} job(s) from kit 1.x imported with their results")
    worker.start()
    chrome = browser.find_chrome()
    where = f"http://localhost:{port}" if a.host == "127.0.0.1" else \
        f"{a.host}:{port} in this container, published on the host's 127.0.0.1"
    log(f"engine {VERSION} on {where} (browser: {chrome or 'none found'}{'' if headless else ', as a window'}"
        f"{', API key required' if env['SCRAPER_API_KEY'] else ''})")
    if not headless and browser.always_headless(chrome):
        log("SCRAPER_HEADLESS=0 is set, but the only browser is the downloaded headless shell, which cannot "
            "open a window: install Google Chrome (or Chromium, Edge, Brave) for window mode")
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    if hasattr(signal, "SIGBREAK"):  # Windows: scripts/engine.py stop sends Ctrl-Break to the engine's group
        signal.signal(signal.SIGBREAK, lambda *_: sys.exit(0))
    for s in servers[1:]:
        threading.Thread(target=s.serve_forever, daemon=True).start()
    code = 0
    try:
        servers[0].serve_forever()
    except KeyboardInterrupt:
        pass
    except Exception as e:  # noqa: BLE001
        log(f"engine crashed: {type(e).__name__}: {e}")
        code = 1
    finally:
        worker.shutdown(wait=8)  # the job in progress saves its place and resumes on the next start
        log("engine stopped")
        # Website-pass threads may still be inside a fetch (up to SITE_HARD s each); the interpreter
        # would wait for them before closing the socket. The job is already saved: leave now.
        os._exit(code)


if __name__ == "__main__":
    main()
