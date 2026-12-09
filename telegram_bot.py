"""Bot de Telegram para Winter Garden.

Recibe el mensaje del colegio con las cuotas (por ejemplo "CUOTAS DICIEMBRE 2026" seguido
de "Nivel $importe" en cada renglón) y guarda cada importe en el año, mes y nivel que corresponde.

Variables de entorno:
  TELEGRAM_BOT_TOKEN         token que da @BotFather (si está vacío, el bot no arranca)
  TELEGRAM_ALLOWED_CHAT_IDS  ids de chat autorizados, separados por coma
"""

import json
import os
import re
import threading
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

import server

MONTH_ALIASES = {
    "marzo": 0, "abril": 1, "mayo": 2, "junio": 3, "julio": 4, "agosto": 5,
    "septiembre": 6, "setiembre": 6, "octubre": 7, "noviembre": 8, "diciembre": 9,
}
OFF_MONTHS = {"enero", "febrero"}
HEADER_RE = re.compile(
    r"cuotas?\s+(?:del?\s+mes\s+de\s+|de\s+|mes\s+de\s+)?([a-z]+)(?:\s+(?:de\s+|del\s+)?(\d{4}))?"
)
LINE_RE = re.compile(r"^\s*[-•·*>]*\s*(.+?)\s*[:=\-–]?\s*\$\s*([\d][\d.,]*)(?:\s.*)?$")


def normalize(text):
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = re.sub(r"[*_`~]", "", text.lower())
    return re.sub(r"\s+", " ", text).strip()


def parse_amount(raw):
    raw = raw.strip().rstrip(".,")
    if "," in raw and re.search(r",\d{1,2}$", raw):
        raw = raw.replace(".", "").replace(",", ".")
    else:
        raw = raw.replace(".", "").replace(",", "")
    value = float(raw)
    return int(value) if value.is_integer() else value


def parse_message(text, default_year):
    """Devuelve (mes_indice, año, [(nombre, importe)], error)."""
    clean = normalize(text)
    month_index, year = None, None
    for match in HEADER_RE.finditer(clean):
        word = match.group(1)
        if word in OFF_MONTHS:
            return None, None, [], f"El mensaje es de {word}; la app sólo registra de marzo a diciembre."
        if word in MONTH_ALIASES:
            month_index = MONTH_ALIASES[word]
            year = match.group(2) or default_year
            break
    if month_index is None:
        return None, None, [], "No encontré el mes. El mensaje tiene que incluir algo como «CUOTAS DICIEMBRE 2026»."
    items = []
    for line in text.splitlines():
        match = LINE_RE.match(line.replace("\u00a0", " "))
        if match:
            try:
                items.append((match.group(1).strip(" *_"), parse_amount(match.group(2))))
            except ValueError:
                continue
    if not items:
        return month_index, year, [], "No encontré renglones con «Nivel $importe»."
    return month_index, year, items, None


def money(value):
    return "$" + f"{value:,.0f}".replace(",", ".")


def pct(value):
    return f"{value * 100:+.1f}%".replace(".", ",")


def find_level(name, levels):
    def compact(value):
        return normalize(value).replace(" ", "")
    by_key = {compact(level): level for level in levels}
    return by_key.get(compact(name))


def previous_value(years, year, level, month_index):
    series = years.get(year, {}).get(level, [])
    for i in range(month_index - 1, -1, -1):
        if i < len(series) and isinstance(series[i], (int, float)):
            return series[i], server.MONTHS[i].lower()
    prev = years.get(str(int(year) - 1), {}).get(level, [])
    for i in range(len(prev) - 1, -1, -1):
        if isinstance(prev[i], (int, float)):
            return prev[i], f"{server.MONTHS[i].lower()} {int(year) - 1}"
    return None, None


def apply_message(text, default_year):
    month_index, year, items, error = parse_message(text, default_year)
    if error:
        return error
    with server.STATE_LOCK:
        state = server.with_years(server.read_state())
        series_by_level = server.ensure_year(state, year)
        done, ignored = [], []
        for name, amount in items:
            level = find_level(name, series_by_level.keys())
            if not level:
                ignored.append(name)
                continue
            before, label = previous_value(state["years"], year, level, month_index)
            series_by_level[level][month_index] = amount
            change = f" ({pct(amount / before - 1)} vs. {label})" if before else ""
            done.append(f"• {level}: {money(amount)}{change}")
        if done:
            server.save_with_rev(state, keep_backup=True)
    month = server.MONTHS[month_index]
    lines = []
    if done:
        lines.append(f"✅ {month} {year}: actualicé {len(done)} nivel(es).")
        lines += done
    else:
        lines.append(f"No había niveles de {year} para actualizar en {month.lower()}.")
    if ignored:
        lines.append("")
        lines.append(f"No se siguen en {year} (ignorados): " + ", ".join(ignored))
    if done:
        lines.append("")
        lines.append("Si algo quedó mal, mandá /deshacer.")
    return "\n".join(lines)


def undo():
    with server.STATE_LOCK:
        if not server.BACKUP_FILE.exists():
            return "No hay ningún cambio para deshacer."
        previous = json.loads(server.BACKUP_FILE.read_text(encoding="utf-8"))
        server.BACKUP_FILE.unlink()
        previous["rev"] = int((server.read_state() or {}).get("rev") or 0) + 1
        server.write_state(previous)
    return "↩️ Listo, volví los precios a como estaban antes del último mensaje."


def status(year):
    state = server.with_years(server.read_state())
    levels = state["years"].get(year)
    if not levels:
        return f"Todavía no hay datos de {year}."
    lines = [f"📋 Últimas cuotas cargadas de {year}:"]
    for level, series in levels.items():
        last = next(((i, v) for i, v in reversed(list(enumerate(series))) if isinstance(v, (int, float))), None)
        lines.append(f"• {level}: " + (f"{money(last[1])} ({server.MONTHS[last[0]].lower()})" if last else "sin datos"))
    return "\n".join(lines)


HELP = (
    "Reenviame el mensaje del colegio con las cuotas y las cargo solo.\n"
    "Tiene que decir el mes y el año, por ejemplo «CUOTAS DICIEMBRE 2026», y un renglón por nivel "
    "como «EP 1 y 2 $338.545».\n\n"
    "Comandos:\n/estado — últimas cuotas del año actual\n/estado 2026 — de otro año\n/deshacer — revierte el último mensaje"
)


class Bot:
    def __init__(self, token, allowed):
        self.base = f"https://api.telegram.org/bot{token}/"
        self.allowed = allowed
        self.offset = 0

    def call(self, method, **params):
        data = urllib.parse.urlencode(params).encode()
        with urllib.request.urlopen(self.base + method, data=data, timeout=70) as response:
            return json.loads(response.read().decode())

    def reply(self, chat_id, text):
        self.call("sendMessage", chat_id=chat_id, text=text[:4000])

    def handle(self, message):
        chat_id = message["chat"]["id"]
        text = message.get("text") or message.get("caption") or ""
        if str(chat_id) not in self.allowed:
            if text.startswith("/start"):
                self.reply(chat_id, f"Hola. Tu id de chat es {chat_id}. Agregalo en TELEGRAM_ALLOWED_CHAT_IDS "
                                    "y reiniciá la app para que pueda cargar precios.")
            return
        current_year = time.strftime("%Y")
        command = text.strip().split()
        if not command:
            self.reply(chat_id, "Por ahora sólo leo texto. " + HELP)
        elif command[0].startswith("/start") or command[0].startswith("/ayuda") or command[0].startswith("/help"):
            self.reply(chat_id, HELP)
        elif command[0].startswith("/estado"):
            self.reply(chat_id, status(command[1] if len(command) > 1 and command[1].isdigit() else current_year))
        elif command[0].startswith("/deshacer"):
            self.reply(chat_id, undo())
        else:
            self.reply(chat_id, apply_message(text, current_year))

    def run(self):
        print("Bot de Telegram iniciado", flush=True)
        while True:
            try:
                result = self.call("getUpdates", offset=self.offset, timeout=50,
                                   allowed_updates=json.dumps(["message"]))
                for update in result.get("result", []):
                    self.offset = update["update_id"] + 1
                    if "message" in update:
                        try:
                            self.handle(update["message"])
                        except Exception as error:  # un mensaje con problemas no frena al bot
                            print("Error procesando mensaje:", error, flush=True)
            except (urllib.error.URLError, TimeoutError, OSError, ValueError) as error:
                print("Telegram sin conexión, reintento en 10 s:", error, flush=True)
                time.sleep(10)


def start_in_background():
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    if not token:
        print("TELEGRAM_BOT_TOKEN vacío: el bot de Telegram no se inicia.", flush=True)
        return
    allowed = {c.strip() for c in os.environ.get("TELEGRAM_ALLOWED_CHAT_IDS", "").split(",") if c.strip()}
    threading.Thread(target=Bot(token, allowed).run, daemon=True).start()
