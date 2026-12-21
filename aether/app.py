"""Aether desktop game library. Windows-first Python backend for pywebview."""
from __future__ import annotations

import json
import base64
import mimetypes
import os
import shlex
import subprocess
import sys
import threading
import time
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any

import webview
from webview.dom import DOMEventHandler

APP_NAME = "Aether"
ROOT = Path(__file__).resolve().parent
WEB = ROOT / "web"
DEFAULT_SETTINGS: dict[str, Any] = {
    "blur": 24, "panel_opacity": 55, "borders": True, "border_opacity": 12,
    "radius": 14, "accent_mode": "dynamic", "accent_color": "#00F0FF",
    "theme": "night", "background_blur": 18, "background_darkening": 60,
    "dynamic_background": True, "cover_size": "M", "grid_spacing": "normal",
    "show_title": True, "show_platform": True, "show_playtime": True,
    "show_favorite": True, "animations": True, "launch_behavior": "minimize",
    "startup": False,
}
PLATFORMS = ["Steam", "Epic Games", "GOG", "Local", "Émulateur", "Autre"]


def user_data_dir() -> Path:
    if os.name == "nt":
        base = Path(os.environ.get("APPDATA", Path.home() / "AppData/Roaming"))
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    path = base / APP_NAME
    path.mkdir(parents=True, exist_ok=True)
    return path


def iso_now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


class AetherAPI:
    """Methods exposed to the local UI through pywebview's JS bridge."""
    def __init__(self) -> None:
        self.data_dir = user_data_dir()
        self.library_path = self.data_dir / "library.json"
        self.settings_path = self.data_dir / "settings.json"
        self.window = None
        self._maximized = False
        self.lock = threading.RLock()
        self.processes: dict[str, tuple[subprocess.Popen, float]] = {}
        self.games = self._read_json(self.library_path, [])
        if not isinstance(self.games, list): self.games = []
        self.settings = {**DEFAULT_SETTINGS, **self._read_json(self.settings_path, {})}
        for game in self.games: self._normalize_game(game)
        self._save_games()
        self._save_settings()
        self.watch_thread = threading.Thread(target=self._watch_processes, daemon=True)
        self.watch_thread.start()

    @staticmethod
    def _read_json(path: Path, default: Any) -> Any:
        try: return json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError): return default

    @staticmethod
    def _atomic_json(path: Path, value: Any) -> None:
        temporary = path.with_suffix(path.suffix + ".tmp")
        temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
        temporary.replace(path)

    def _normalize_game(self, game: dict) -> None:
        game.setdefault("id", str(uuid.uuid4())); game.setdefault("title", "Jeu sans titre")
        game.setdefault("executable", ""); game.setdefault("arguments", ""); game.setdefault("platform", "Local")
        game.setdefault("cover", ""); game.setdefault("background", ""); game.setdefault("favorite", False)
        game.setdefault("play_seconds", 0); game.setdefault("last_played", None)

    def _save_games(self) -> None: self._atomic_json(self.library_path, self.games)
    def _save_settings(self) -> None: self._atomic_json(self.settings_path, self.settings)

    def get_state(self) -> dict:
        with self.lock:
            games = []
            for source in self.games:
                game = dict(source); active = self.processes.get(game["id"])
                game["running"] = bool(active)
                game["session_seconds"] = int(time.monotonic() - active[1]) if active else 0
                games.append(game)
            return {"games": games, "settings": dict(self.settings)}

    def save_game(self, payload: dict) -> dict:
        if not isinstance(payload, dict) or not str(payload.get("title", "")).strip():
            raise ValueError("Le titre du jeu est obligatoire.")
        with self.lock:
            game_id = str(payload.get("id") or uuid.uuid4())
            current = next((item for item in self.games if item["id"] == game_id), None)
            game = current or {"id": game_id, "play_seconds": 0, "last_played": None, "favorite": False}
            for key in ("title", "executable", "arguments", "platform", "cover", "background"):
                game[key] = str(payload.get(key, "")).strip()
            game["title"] = game["title"] or "Jeu sans titre"
            game["platform"] = game["platform"] if game["platform"] in PLATFORMS else "Local"
            game["favorite"] = bool(payload.get("favorite", game.get("favorite", False)))
            if not current: self.games.append(game)
            self._save_games(); return {"ok": True, "game": dict(game)}

    def delete_game(self, game_id: str) -> dict:
        with self.lock:
            if game_id in self.processes: return {"ok": False, "error": "Ce jeu est en cours d’exécution."}
            self.games = [g for g in self.games if g["id"] != game_id]; self._save_games(); return {"ok": True}

    def toggle_favorite(self, game_id: str) -> dict:
        with self.lock:
            game = self._find(game_id)
            if not game: return {"ok": False, "error": "Jeu introuvable."}
            game["favorite"] = not game.get("favorite", False); self._save_games(); return {"ok": True}

    def _find(self, game_id: str) -> dict | None:
        return next((g for g in self.games if g["id"] == game_id), None)

    @staticmethod
    def _parse_arguments(value: str) -> list[str]:
        if os.name != "nt": return shlex.split(value)
        import ctypes
        argc=ctypes.c_int()
        command=ctypes.c_wchar_p("Aether.exe "+value)
        argv=ctypes.windll.shell32.CommandLineToArgvW(command,ctypes.byref(argc))
        if not argv: return []
        try: return [argv[index] for index in range(1,argc.value)]
        finally: ctypes.windll.kernel32.LocalFree(argv)

    def launch_game(self, game_id: str) -> dict:
        with self.lock:
            game = self._find(game_id)
            if not game: return {"ok": False, "error": "Jeu introuvable."}
            if game_id in self.processes: return {"ok": False, "error": "Le jeu tourne déjà."}
            target = game.get("executable", "")
            if not target or not Path(target).exists(): return {"ok": False, "error": "Choisissez un exécutable ou raccourci existant."}
            args = self._parse_arguments(game.get("arguments", ""))
            try:
                if Path(target).suffix.lower() == ".lnk":
                    os.startfile(target)  # type: ignore[attr-defined]
                    process = None
                else:
                    process = subprocess.Popen([target, *args], cwd=str(Path(target).parent or Path.cwd()), shell=False)
                game["last_played"] = iso_now(); self._save_games()
                if process: self.processes[game_id] = (process, time.monotonic())
                behavior = self.settings.get("launch_behavior", "minimize")
                if behavior == "minimize" and self.window: self.window.minimize()
                elif behavior == "close" and self.window: self.window.destroy()
                return {"ok": True}
            except (OSError, ValueError) as exc: return {"ok": False, "error": str(exc)}

    def _watch_processes(self) -> None:
        while True:
            time.sleep(1)
            with self.lock:
                changed = False
                for game_id, (process, started) in list(self.processes.items()):
                    if process.poll() is not None:
                        game = self._find(game_id)
                        if game: game["play_seconds"] = int(game.get("play_seconds", 0) + max(0, time.monotonic()-started)); changed = True
                        del self.processes[game_id]
                if changed: self._save_games()
            if self.window:
                try: self.window.evaluate_js("window.refreshRuntime && window.refreshRuntime()")
                except Exception: pass

    def scan_games(self) -> dict:
        found = []; known = {str(Path(g.get("executable", "")).resolve()).casefold() for g in self.games if g.get("executable")}
        roots = []
        for env in ("ProgramFiles(x86)", "ProgramFiles"):
            if os.environ.get(env): roots.append(Path(os.environ[env]) / "Steam" / "steamapps")
        roots += [Path.home()/".steam/steam/steamapps", Path.home()/".local/share/Steam/steamapps"]
        for root in roots:
            if not root.is_dir(): continue
            for manifest in root.glob("appmanifest_*.acf"):
                try:
                    text = manifest.read_text(encoding="utf-8", errors="ignore")
                    name = __import__("re").search(r'"name"\s+"([^"]+)"', text)
                    directory = __import__("re").search(r'"installdir"\s+"([^"]+)"', text)
                    if name:
                        game_dir = root/"common"/(directory.group(1) if directory else name.group(1))
                        if str(game_dir).casefold() not in known:
                            found.append({"title":name.group(1),"platform":"Steam","executable":"","install_dir":str(game_dir)})
                except OSError: continue
        epic_roots = [Path(os.environ.get("ProgramData", r"C:\ProgramData"))/"Epic"/"EpicGamesLauncher"/"Data"/"Manifests"]
        for root in epic_roots:
            if not root.is_dir(): continue
            for file in root.glob("*.item"):
                try:
                    data=json.loads(file.read_text(encoding="utf-8")); title=data.get("DisplayName"); exe=data.get("LaunchExecutable",""); install=data.get("InstallLocation","")
                    if title: found.append({"title":title,"platform":"Epic Games","executable":str(Path(install)/exe) if install and exe else ""})
                except (OSError,json.JSONDecodeError): continue
        with self.lock:
            existing={g["title"].casefold() for g in self.games}
            added=0
            for item in found:
                if item["title"].casefold() in existing: continue
                game={**item,"id":str(uuid.uuid4()),"arguments":"","cover":"","background":"","favorite":False,"play_seconds":0,"last_played":None}
                self._normalize_game(game); self.games.append(game); existing.add(item["title"].casefold()); added+=1
            self._save_games()
        return {"ok":True,"added":added}

    def pick_file(self, kind: str) -> dict:
        if not self.window: return {"ok":False,"error":"Fenêtre indisponible."}
        if kind == "image": filters=("Images (*.png;*.jpg;*.jpeg;*.webp;*.bmp)",)
        else: filters=("Applications et raccourcis (*.exe;*.lnk)", "Tous les fichiers (*.*)")
        result=self.window.create_file_dialog(webview.OPEN_DIALOG, allow_multiple=False, file_types=filters)
        return {"ok":True,"path":result[0]} if result else {"ok":False}

    def minimize(self):
        if self.window: self.window.minimize()
    def toggle_maximize(self):
        if self.window:
            self._maximized = not self._maximized
            (self.window.maximize if self._maximized else self.window.restore)()
    def close_window(self):
        if self.window: self.window.destroy()

    def local_image(self, path: str) -> str:
        """Return local artwork as a data URI so the WebView can display it safely."""
        try:
            image=Path(path)
            if not image.is_file() or image.stat().st_size > 18*1024*1024: return ""
            mime=mimetypes.guess_type(image.name)[0] or "image/jpeg"
            return f"data:{mime};base64,"+base64.b64encode(image.read_bytes()).decode("ascii")
        except OSError: return ""

    def save_settings(self, settings: dict) -> dict:
        if not isinstance(settings, dict): return {"ok":False,"error":"Réglages invalides."}
        merged={**DEFAULT_SETTINGS, **settings}
        if merged["accent_mode"] == "fixed" and not __import__("re").fullmatch(r"#[0-9a-fA-F]{6}",str(merged["accent_color"])):
            return {"ok":False,"error":"La couleur doit être au format #RRGGBB."}
        merged["blur"]=max(0,min(40,int(merged["blur"]))); merged["panel_opacity"]=max(10,min(90,int(merged["panel_opacity"])))
        merged["border_opacity"]=max(0,min(30,int(merged["border_opacity"])))
        with self.lock: self.settings=merged; self._save_settings()
        self._set_startup(bool(merged.get("startup")))
        return {"ok":True}

    def _set_startup(self, enabled: bool) -> None:
        if os.name != "nt": return
        try:
            import winreg
            key=winreg.OpenKey(winreg.HKEY_CURRENT_USER,r"Software\Microsoft\Windows\CurrentVersion\Run",0,winreg.KEY_SET_VALUE)
            if enabled:
                command=f'"{sys.executable}" "{Path(__file__).resolve()}"' if not getattr(sys,"frozen",False) else f'"{sys.executable}"'
                winreg.SetValueEx(key,APP_NAME,0,winreg.REG_SZ,command)
            else:
                try: winreg.DeleteValue(key,APP_NAME)
                except FileNotFoundError: pass
            winreg.CloseKey(key)
        except OSError: pass

    def export_library(self) -> dict:
        if not self.window: return {"ok":False}
        result=self.window.create_file_dialog(webview.SAVE_DIALOG,save_filename="aether-library.json",file_types=("Fichiers JSON (*.json)",))
        if not result: return {"ok":False}
        try: Path(result[0]).write_text(json.dumps(self.games,ensure_ascii=False,indent=2),encoding="utf-8"); return {"ok":True}
        except OSError as exc: return {"ok":False,"error":str(exc)}

    def import_library(self) -> dict:
        if not self.window: return {"ok":False}
        result=self.window.create_file_dialog(webview.OPEN_DIALOG,allow_multiple=False,file_types=("Fichiers JSON (*.json)",))
        if not result: return {"ok":False}
        try:
            imported=json.loads(Path(result[0]).read_text(encoding="utf-8"))
            if not isinstance(imported,list): raise ValueError("Le fichier ne contient pas une bibliothèque JSON.")
            with self.lock:
                imported=[item for item in imported if isinstance(item,dict) and item.get("title")]
                for item in imported: self._normalize_game(item)
                self.games=imported; self._save_games()
            return {"ok":True,"count":len(imported)}
        except (OSError,json.JSONDecodeError,ValueError) as exc: return {"ok":False,"error":str(exc)}

    def dropped_file(self, path: str) -> dict:
        suffix=Path(path).suffix.lower()
        if suffix not in (".exe",".lnk"): return {"ok":False,"error":"Déposez un fichier .exe ou .lnk."}
        return {"ok":True,"game":{"title":Path(path).stem,"executable":path,"arguments":"","platform":"Local","cover":"","background":""}}


def bind_drop(window) -> None:
    def handle_drop(event: dict) -> None:
        files=event.get("dataTransfer",{}).get("files",[])
        if not files: files=event.get("domTransfer",{}).get("files",[])
        paths=[file.get("pywebviewFullPath") for file in files if file.get("pywebviewFullPath")]
        if paths:
            payload=json.dumps(paths[0])
            window.evaluate_js(f"window.handleNativeDrop && window.handleNativeDrop({payload})")
    window.dom.document.events.dragover += DOMEventHandler(lambda _e: None, True, True, debounce=200)
    window.dom.document.events.drop += DOMEventHandler(handle_drop, True, True)


def main() -> None:
    api=AetherAPI()
    window=webview.create_window(APP_NAME, str(WEB/"index.html"), js_api=api, width=1440, height=920,
        min_size=(1120,700), frameless=True, easy_drag=False, shadow=True, background_color="#0B0D14")
    api.window=window
    webview.start(bind_drop, window, debug=False)


if __name__ == "__main__": main()

