"""Servidor mínimo para Winter Garden: app estática + datos compartidos + bot de Telegram."""

import copy
import json
import os
import threading
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

APP_DIR = Path(__file__).parent
DATA_FILE = Path(os.environ.get("DATA_FILE", "/data/winter-garden-state.json"))
BACKUP_FILE = DATA_FILE.with_suffix(".anterior.json")
STATE_LOCK = threading.Lock()

MONTHS = ["Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"]
BASE_YEAR = "2026"
# Copia de los datos base de la planilla 2026 (los mismos que trae index.html).
BASE_DATA = {
    "Maternal 1 Y 2": [287100, 315810, 331600, 348179, 348179, None, None, None, None, None],
    "Jardín 3 y 4": [174600, 185900, 192395, 199115, 199115, None, None, None, None, None],
    "Jardín 5": [201900, 214955, 227465, 235410, 235410, None, None, None, None, None],
    "EP 1 y 2": [254300, 270753, 285212, 295172, 295172, None, None, None, None, None],
    "EP 3 a 6": [256400, 273065, 287605, 297649, 297649, None, None, None, None, None],
    "ES 1 a 3": [314100, 334489, 346189, 358295, 358295, None, None, None, None, None],
    "ES 4 a 6": [347200, 369767, 382701, 396083, 396083, None, None, None, None, None],
    "KINDER 4 y 5": [175000, 186440, 192965, 199718, 199718, None, None, None, None, None],
    "Inglés Primaria": [187200, 199380, 206358, 213580, 213580, None, None, None, None, None],
    "Inglés KEY/PRE/FIRST": [206100, 219440, 227120, 235069, 235069, None, None, None, None, None],
    "Advance": [None, 229370, 237398, None, None, None, None, None, None, None],
}
# Niveles que se siguen en cada año (igual que en index.html).
YEAR_LEVELS = {"2027": ["Jardín 3 y 4", "EP 1 y 2"]}


def read_state():
    try:
        return json.loads(DATA_FILE.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return None


def write_state(state, keep_backup=False):
    """Escribe el estado de forma atómica. Llamar con STATE_LOCK tomado."""
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    if keep_backup and DATA_FILE.exists():
        BACKUP_FILE.write_text(DATA_FILE.read_text(encoding="utf-8"), encoding="utf-8")
    temporary = DATA_FILE.with_suffix(".tmp")
    temporary.write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")
    temporary.replace(DATA_FILE)


def blank_year(levels):
    return {level: [None] * len(MONTHS) for level in levels}


def with_years(state):
    """Devuelve el estado con la estructura por año completa (compatible con datos viejos)."""
    state = copy.deepcopy(state) if state else {"year": BASE_YEAR, "selected": "Maternal 1 Y 2", "reference": 30}
    years = state.get("years") if isinstance(state.get("years"), dict) else {}
    if BASE_YEAR not in years and isinstance(state.get("data"), dict):
        years[BASE_YEAR] = state["data"]
    years[BASE_YEAR] = {**copy.deepcopy(BASE_DATA), **(years.get(BASE_YEAR) or {})}
    state["years"] = years
    return state


def ensure_year(state, year):
    years = state["years"]
    if year not in years:
        if year in YEAR_LEVELS:
            levels = YEAR_LEVELS[year]
        else:
            previous = years.get(str(int(year) - 1))
            levels = list(previous.keys()) if previous else list(BASE_DATA.keys())
        years[year] = blank_year(levels)
    return years[year]


def save_with_rev(state, keep_backup=False):
    """Guarda incrementando la revisión. Llamar con STATE_LOCK tomado."""
    current = read_state()
    state["rev"] = int((current or {}).get("rev") or 0) + 1
    state["data"] = state["years"].get(BASE_YEAR, {})
    write_state(state, keep_backup=keep_backup)
    return state["rev"]


class AppHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(APP_DIR), **kwargs)

    def do_GET(self):
        route = self.path.split("?", 1)[0]
        if route == "/api/state":
            self.send_json(read_state())
            return
        if route == "/":
            self.path = "/index.html"
        elif route != "/index.html":
            # Sólo se publica la app; no se exponen el código ni otros archivos.
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        super().do_GET()

    def do_PUT(self):
        if self.path.split("?", 1)[0] != "/api/state":
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > 1_000_000:
                raise ValueError("Tamaño inválido")
            payload = json.loads(self.rfile.read(length))
            if not isinstance(payload, dict) or not isinstance(payload.get("data"), dict):
                raise ValueError("Formato inválido")
            with STATE_LOCK:
                current = read_state()
                current_rev = int((current or {}).get("rev") or 0)
                client_rev = payload.get("rev")
                # Si otro equipo o el bot guardó antes, se devuelve el estado actual para combinar.
                if current is not None and client_rev is not None and int(client_rev) != current_rev:
                    self.send_json(current, HTTPStatus.CONFLICT)
                    return
                payload["rev"] = current_rev + 1
                write_state(payload)
            self.send_json({"ok": True, "rev": payload["rev"]})
        except (ValueError, TypeError, json.JSONDecodeError):
            self.send_json({"error": "Datos inválidos"}, HTTPStatus.BAD_REQUEST)

    def send_json(self, payload, status=HTTPStatus.OK):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):
        print("%s - %s" % (self.address_string(), fmt % args), flush=True)


if __name__ == "__main__":
    import telegram_bot

    telegram_bot.start_in_background()
    ThreadingHTTPServer(("0.0.0.0", 80), AppHandler).serve_forever()
