"""Ein lokaler Ollama-Aufruf pro Zug, ohne Internetzugriff im Spiel."""
from http.client import HTTPConnection
import json
import os
from pathlib import Path
import queue
import socket
import subprocess
import threading
import time
import dorfberatung


MODEL = "ministral-3:3b"
ROOT = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "Inselwelt"
PROGRAM = ROOT / "ollama-0.40.25" / "ollama.exe"
MODELS = ROOT / "modelle"
LOOPBACK = "127.0.0.1"


class LocalModel:
    """Nur den eigenen Dienst starten und beenden. Vorhandenes Ollama bleibt unberührt."""
    def __init__(self):
        self.port = 11434
        self.process = None
        self.lock = threading.Lock()
        self.stopped = threading.Event()

    def request(self, path, body=None, timeout=2):
        # Keine System-Proxys, Umleitungen oder fremden Server für Spieldaten.
        conn = HTTPConnection(LOOPBACK, self.port, timeout=timeout)
        try:
            data = json.dumps(body, ensure_ascii=False).encode() if body is not None else None
            conn.request("POST" if data else "GET", path, data, {"Content-Type":"application/json"})
            response = conn.getresponse()
            raw = response.read(1024*1024)
            if response.status != 200:
                raise RuntimeError(f"Ollama {response.status}: {raw[:160]!r}")
            return json.loads(raw)
        finally:
            conn.close()

    def start(self):
        with self.lock:
            if self.stopped.is_set():
                raise InterruptedError()
            if PROGRAM.is_file() and (self.process is None or self.process.poll() is not None):
                with socket.socket() as sock:
                    sock.bind((LOOPBACK,0))
                    self.port = sock.getsockname()[1]
                env = dict(os.environ, OLLAMA_HOST=f"{LOOPBACK}:{self.port}",
                           OLLAMA_MODELS=str(MODELS), OLLAMA_NO_CLOUD="1",
                           OLLAMA_NUM_PARALLEL="1", OLLAMA_MAX_LOADED_MODELS="1",
                           OLLAMA_VULKAN="1")
                self.process = subprocess.Popen([str(PROGRAM),"serve"], cwd=PROGRAM.parent,
                    env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL, creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        end = time.monotonic()+25
        while not self.stopped.is_set():
            if self.process is not None and self.process.poll() is not None:
                raise RuntimeError("Lokaler Dienst beendet")
            try:
                return self.request("/api/tags")["models"]
            except OSError:
                if self.process is None or time.monotonic() >= end:
                    raise
                self.stopped.wait(.25)
        raise InterruptedError()

    def ask(self, messages, choices):
        rat = messages and messages[0].get("content")==dorfberatung.SYSTEM
        limit = dorfberatung.TEXTLIMIT if rat else 110
        schema = {"type":"object","properties":{
            "aktion":{"type":"string","enum":list(choices)},
            "satz":{"type":"string","maxLength":limit}},
            "required":["aktion","satz"],"additionalProperties":False}
        data = self.request("/api/chat", {
            "model":MODEL, "messages":messages, "stream":False, "format":schema,
            "keep_alive":"5m",
            "options":{"num_ctx":2048,"num_predict":120 if rat else 90,"temperature":.35}
        }, timeout=90)
        result = json.loads(data["message"]["content"])
        if (not isinstance(result,dict) or result.get("aktion") not in choices
                or not isinstance(result.get("satz"),str)):
            raise ValueError("Keine zulässige Antwort")
        # Antwort ist nur Spieltext. Keine Befehle, Dateinamen oder Programmteile ausführen.
        line = " ".join(result["satz"].split())
        line = "".join(c for c in line if c.isprintable() and ord(c)<65536)[:limit].strip()
        if not line:
            raise ValueError("Leere Nachricht")
        return result["aktion"],line

    def close(self):
        self.stopped.set()
        with self.lock:
            if self.process and self.process.poll() is None:
                self.process.terminate()
                try:
                    self.process.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    self.process.kill()


class Worker:
    """Genau eine laufende Anfrage für alle Figuren. Kein Warten in der Spielschleife."""
    def __init__(self, model=None):
        self.model = model or LocalModel()
        self.jobs = queue.Queue(maxsize=1)
        self.results = queue.SimpleQueue()
        self.ready = False
        self.closed = False
        self.thread = threading.Thread(target=self.run, name="Inselwelt-Ministral", daemon=True)
        self.thread.start()

    def run(self):
        while not self.closed:
            job = self.jobs.get()
            if job is None:
                return
            token, messages, choices = job
            start = time.monotonic()
            try:
                if not self.ready:
                    if not any(row["name"]==MODEL for row in self.model.start()):
                        raise FileNotFoundError(MODEL)
                    self.ready = True
                action, line = self.model.ask(messages,choices)
                error = ""
            except Exception as exc:
                action, line = None, ""
                self.ready = False
                if isinstance(exc,FileNotFoundError):
                    error = "Ministral fehlt"
                elif isinstance(exc,(ValueError, KeyError)):
                    error = "Ungültige Antwort"
                else:
                    error = "Ollama antwortet nicht"
            self.results.put((token,action,line,time.monotonic()-start,error))

    def close(self):
        self.closed = True
        try:
            self.jobs.put_nowait(None)
        except queue.Full:
            pass
        self.model.close()
