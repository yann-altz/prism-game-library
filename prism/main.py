"""PRISM — bibliothèque et lanceur de jeux pour Windows."""
from __future__ import annotations

import json
import os
import re
import sys
import time
import uuid
import subprocess
from datetime import datetime
from pathlib import Path

from PyQt6.QtCore import Qt, QTimer, QSize, QUrl
from PyQt6.QtGui import QPixmap, QPainter, QColor, QFont, QDesktopServices, QLinearGradient
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QFrame, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QLineEdit, QComboBox, QStackedWidget, QScrollArea,
    QGridLayout, QListWidget, QListWidgetItem, QFileDialog, QDialog, QFormLayout,
    QDialogButtonBox, QMessageBox, QCheckBox, QSlider, QAbstractItemView,
)

APP_DIR = Path(__file__).resolve().parent
DATA_FILE = APP_DIR / "library.json"
SETTINGS_FILE = APP_DIR / "settings.json"
PLATFORMS = ["Steam", "Epic Games", "GOG", "Local", "Émulateur", "Autre"]
DEFAULT_SETTINGS = {
    "blur": 24, "panel_opacity": 55, "borders": True, "border_opacity": 12,
    "radius": 14, "accent_mode": "Dynamique", "accent_color": "#00F0FF",
    "theme": "Nuit Profonde", "background_blur": 24, "background_darkening": 55,
    "dynamic_background": True, "cover_size": "Moyen", "grid_spacing": "Normal",
    "show_title": True, "show_platform": True, "show_playtime": True,
    "show_favorite": True, "animations": True,
}


def load_settings() -> dict:
    try:
        value = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
        return {**DEFAULT_SETTINGS, **value} if isinstance(value, dict) else DEFAULT_SETTINGS.copy()
    except (OSError, json.JSONDecodeError):
        return DEFAULT_SETTINGS.copy()


def save_settings(settings: dict) -> None:
    temporary = SETTINGS_FILE.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(settings, ensure_ascii=False, indent=2), encoding="utf-8")
    temporary.replace(SETTINGS_FILE)

def build_stylesheet(settings: dict) -> str:
    themes = {"Nuit Profonde": "#0B0D14", "Noir OLED": "#000000", "Ardoise": "#181A20"}
    accent = settings.get("accent_color", "#00F0FF") if settings.get("accent_mode") == "Couleur fixe" else "#00F0FF"
    opacity = max(10, min(90, int(settings.get("panel_opacity", 55)))) / 100
    border = max(0, min(30, int(settings.get("border_opacity", 12)))) / 100
    radius = int(settings.get("radius", 14))
    bg = themes.get(settings.get("theme"), themes["Nuit Profonde"])
    edge = border if settings.get("borders", True) else 0
    return f"""
* {{ color:#f3f5fa;font-family:'Inter','Segoe UI'; }} QMainWindow {{ background:{bg}; }}
QWidget#root {{ background:transparent; }}
QFrame#sidebar {{ background:rgba(20,24,38,{int(opacity*255)});border:1px solid rgba(255,255,255,{edge});border-radius:{radius}px; }}
QFrame#panel {{ background:rgba(25,29,41,{int(opacity*255)});border:1px solid rgba(255,255,255,{edge});border-radius:{radius}px; }}
QLabel#muted {{ color:#9da5b7; }} QLabel#title {{ font-size:30px;font-weight:700; }} QLabel#brand {{ font-size:19px;font-weight:700;color:{accent}; }}
QPushButton {{ background:rgba(255,255,255,13);border:1px solid rgba(255,255,255,22);border-radius:9px;padding:9px 13px; }}
QPushButton:hover {{ background:rgba(0,240,255,40);border-color:{accent}; }}
QPushButton#nav {{ text-align:left;background:transparent;border:0;padding:10px 12px;color:#b7bdca; }}
QPushButton#nav:hover,QPushButton#nav[active="true"] {{ background:rgba(0,240,255,35);color:white; }}
QPushButton#play {{ background:{accent};color:#061116;border:0;border-radius:22px;font-size:15px;font-weight:700;padding:13px 28px; }}
QPushButton#play:hover {{ background:#7af7ff; }} QLineEdit,QComboBox {{ background:rgba(10,12,18,185);border:1px solid rgba(255,255,255,28);border-radius:9px;padding:9px 11px; }}
QListWidget {{ background:transparent;border:0; }} QScrollArea {{ border:0;background:transparent; }} QCheckBox {{ spacing:8px; }} QDialog {{ background:#1b1f2b; }}
"""


class SettingsDialog(QDialog):
    """Complete personalization panel. Values persist to settings.json."""
    def __init__(self, parent, settings: dict):
        super().__init__(parent); self.setWindowTitle("PRISM · Apparence / Personnalisation"); self.setMinimumWidth(620)
        self.settings = settings.copy(); root = QVBoxLayout(self); form = QFormLayout(); form.setSpacing(10)
        self.blur = self.slider(0, 40, "blur", " px"); self.opacity = self.slider(10, 90, "panel_opacity", "%")
        self.borders = QCheckBox("Afficher les bordures lumineuses"); self.borders.setChecked(self.settings["borders"])
        self.border_opacity = self.slider(0, 30, "border_opacity", "%")
        self.radius = QComboBox(); self.radius.addItems(["Carré · 4 px", "Moderne · 14 px", "Très arrondi · 24 px"])
        self.radius.setCurrentIndex({4:0,14:1,24:2}.get(self.settings["radius"],1))
        self.accent_mode = QComboBox(); self.accent_mode.addItems(["Dynamique", "Couleur fixe"]); self.accent_mode.setCurrentText(self.settings["accent_mode"])
        self.accent_color = QLineEdit(self.settings["accent_color"]); self.accent_color.setPlaceholderText("#00F0FF")
        self.theme = QComboBox(); self.theme.addItems(["Nuit Profonde", "Noir OLED", "Ardoise"]); self.theme.setCurrentText(self.settings["theme"])
        self.bg_blur = self.slider(0,50,"background_blur"," px"); self.bg_dark = self.slider(20,80,"background_darkening","%")
        self.dynamic_bg = QCheckBox("Arrière-plan dynamique du jeu sélectionné"); self.dynamic_bg.setChecked(self.settings["dynamic_background"])
        self.cover_size = QComboBox(); self.cover_size.addItems(["Petit", "Moyen", "Grand", "XL"]); self.cover_size.setCurrentText(self.settings["cover_size"])
        self.spacing = QComboBox(); self.spacing.addItems(["Compact", "Normal", "Aéré"]); self.spacing.setCurrentText(self.settings["grid_spacing"])
        self.show_title = QCheckBox("Titre du jeu"); self.show_title.setChecked(self.settings["show_title"])
        self.show_platform = QCheckBox("Badge de plateforme"); self.show_platform.setChecked(self.settings["show_platform"])
        self.show_playtime = QCheckBox("Temps de jeu"); self.show_playtime.setChecked(self.settings["show_playtime"])
        self.show_favorite = QCheckBox("Étoile de favori"); self.show_favorite.setChecked(self.settings["show_favorite"])
        self.animations = QCheckBox("Animations, zoom et reflets"); self.animations.setChecked(self.settings["animations"])
        for label, widget in [("Flou des panneaux",self.blur),("Opacité des panneaux",self.opacity),("Bordures",self.borders),("Opacité du contour",self.border_opacity),("Arrondi",self.radius),
            ("Mode d’accentuation",self.accent_mode),("Couleur hexadécimale",self.accent_color),("Thème de base",self.theme),("Flou d’arrière-plan",self.bg_blur),
            ("Assombrissement du fond",self.bg_dark),("Fond d’écran",self.dynamic_bg),("Taille des jaquettes",self.cover_size),("Espacement grille",self.spacing),
            ("Carte · éléments visibles",self.show_title),("",self.show_platform),("",self.show_playtime),("",self.show_favorite),("Animations",self.animations)]: form.addRow(label,widget)
        root.addLayout(form); buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Save|QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept); buttons.rejected.connect(self.reject); root.addWidget(buttons)
    def slider(self, low, high, key, suffix):
        row=QWidget(); lay=QHBoxLayout(row); lay.setContentsMargins(0,0,0,0); control=QSlider(Qt.Orientation.Horizontal); control.setRange(low,high); control.setValue(int(self.settings[key]))
        value=QLabel(f"{control.value()}{suffix}"); control.valueChanged.connect(lambda n,v=value,s=suffix:v.setText(f"{n}{s}")); lay.addWidget(control,1); lay.addWidget(value); return row
    def accept(self):
        def slider_value(row): return row.findChild(QSlider).value()
        self.settings.update(blur=slider_value(self.blur),panel_opacity=slider_value(self.opacity),borders=self.borders.isChecked(),border_opacity=slider_value(self.border_opacity),
            radius=[4,14,24][self.radius.currentIndex()],accent_mode=self.accent_mode.currentText(),accent_color=self.accent_color.text().strip() or "#00F0FF",theme=self.theme.currentText(),
            background_blur=slider_value(self.bg_blur),background_darkening=slider_value(self.bg_dark),dynamic_background=self.dynamic_bg.isChecked(),cover_size=self.cover_size.currentText(),grid_spacing=self.spacing.currentText(),
            show_title=self.show_title.isChecked(),show_platform=self.show_platform.isChecked(),show_playtime=self.show_playtime.isChecked(),show_favorite=self.show_favorite.isChecked(),animations=self.animations.isChecked())
        if not re.fullmatch(r"#[0-9a-fA-F]{6}",self.settings["accent_color"]): QMessageBox.warning(self,"Couleur invalide","Utilisez le format hexadécimal #RRGGBB."); return
        super().accept()


def now_iso() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def display_date(value: str | None) -> str:
    if not value:
        return "Jamais"
    try:
        return datetime.fromisoformat(value).astimezone().strftime("%d %b %Y, %H:%M")
    except (ValueError, TypeError):
        return "Jamais"


def format_hours(seconds: int) -> str:
    hours, remainder = divmod(max(0, int(seconds)), 3600)
    return f"{hours} h {remainder // 60:02d} min"


def load_library() -> list[dict]:
    if not DATA_FILE.exists():
        return []
    try:
        raw = json.loads(DATA_FILE.read_text(encoding="utf-8"))
        if not isinstance(raw, list):
            return []
        games = []
        for item in raw:
            if isinstance(item, dict) and item.get("title"):
                item.setdefault("id", str(uuid.uuid4()))
                item.setdefault("platform", "Local")
                item.setdefault("executable", "")
                item.setdefault("cover", "")
                item.setdefault("background", "")
                item.setdefault("favorite", False)
                item.setdefault("play_seconds", 0)
                item.setdefault("last_played", None)
                games.append(item)
        return games
    except (OSError, json.JSONDecodeError):
        return []


def save_library(games: list[dict]) -> None:
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    temporary = DATA_FILE.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(games, ensure_ascii=False, indent=2), encoding="utf-8")
    temporary.replace(DATA_FILE)


def enable_windows_blur(hwnd: int) -> None:
    """Request Windows 11 Mica/Windows 10 acrylic; harmlessly ignored elsewhere."""
    if sys.platform != "win32":
        return
    try:
        import ctypes
        from ctypes import wintypes
        class ACCENTPOLICY(ctypes.Structure):
            _fields_ = [("AccentState", ctypes.c_int), ("AccentFlags", ctypes.c_int),
                        ("GradientColor", ctypes.c_uint), ("AnimationId", ctypes.c_int)]
        class WINDOWCOMPOSITIONATTRIBDATA(ctypes.Structure):
            _fields_ = [("Attribute", ctypes.c_int), ("Data", ctypes.c_void_p), ("SizeOfData", ctypes.c_size_t)]
        policy = ACCENTPOLICY(4, 2, 0xCC151923, 0)
        data = WINDOWCOMPOSITIONATTRIBDATA(19, ctypes.addressof(policy), ctypes.sizeof(policy))
        ctypes.windll.user32.SetWindowCompositionAttribute(wintypes.HWND(hwnd), ctypes.byref(data))
        # Windows 11 system backdrop (Mica), with acrylic as fallback above.
        preference = wintypes.INT(2)
        ctypes.windll.user32.DwmSetWindowAttribute(wintypes.HWND(hwnd), 38,
                                                   ctypes.byref(preference), ctypes.sizeof(preference))
    except Exception:
        pass


class GameDialog(QDialog):
    def __init__(self, parent: QWidget, game: dict | None = None):
        super().__init__(parent)
        self.setWindowTitle("Modifier le jeu" if game else "Ajouter un jeu")
        self.setMinimumWidth(560)
        self.game = game or {}
        layout = QVBoxLayout(self)
        form = QFormLayout(); form.setSpacing(12)
        self.title = QLineEdit(self.game.get("title", ""))
        self.exe = QLineEdit(self.game.get("executable", ""))
        self.platform = QComboBox(); self.platform.addItems(PLATFORMS)
        if self.game.get("platform") in PLATFORMS:
            self.platform.setCurrentText(self.game["platform"])
        self.cover = QLineEdit(self.game.get("cover", ""))
        self.background = QLineEdit(self.game.get("background", ""))
        self.favorite = QCheckBox("Ajouter aux favoris")
        self.favorite.setChecked(bool(self.game.get("favorite", False)))
        form.addRow("Titre", self.title)
        form.addRow("Exécutable", self.path_row(self.exe, "Choisir…", self.pick_exe))
        form.addRow("Plateforme", self.platform)
        form.addRow("Jaquette", self.path_row(self.cover, "Image…", self.pick_image))
        form.addRow("Fond d’écran", self.path_row(self.background, "Image…", self.pick_background))
        form.addRow("", self.favorite)
        layout.addLayout(form)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept); buttons.rejected.connect(self.reject); layout.addWidget(buttons)

    def path_row(self, field: QLineEdit, caption: str, callback) -> QWidget:
        row = QWidget(); box = QHBoxLayout(row); box.setContentsMargins(0, 0, 0, 0)
        box.addWidget(field, 1); button = QPushButton(caption); button.clicked.connect(callback); box.addWidget(button)
        return row

    def pick_exe(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Choisir l’exécutable", "", "Applications (*.exe);;Tous les fichiers (*)")
        if path: self.exe.setText(path)

    def pick_image(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Choisir une image", "", "Images (*.png *.jpg *.jpeg *.webp *.bmp)")
        if path: self.cover.setText(path)

    def pick_background(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Choisir une image de fond", "", "Images (*.png *.jpg *.jpeg *.webp *.bmp)")
        if path: self.background.setText(path)

    def values(self) -> dict:
        return {"title": self.title.text().strip(), "executable": self.exe.text().strip(),
                "platform": self.platform.currentText(), "cover": self.cover.text().strip(),
                "background": self.background.text().strip(), "favorite": self.favorite.isChecked()}

    def accept(self) -> None:
        if not self.title.text().strip():
            QMessageBox.warning(self, "Titre requis", "Saisissez le titre du jeu."); return
        super().accept()


class GameCard(QFrame):
    def __init__(self, game: dict, selected: bool, callback, settings: dict, running: bool = False):
        super().__init__(); self.game = game; self.callback = callback
        self.setObjectName("panel"); self.setCursor(Qt.CursorShape.PointingHandCursor)
        scale = {"Petit": .82, "Moyen": 1.0, "Grand": 1.16, "XL": 1.32}.get(settings.get("cover_size", "Moyen"), 1.0)
        cover_w, cover_h = int(146*scale), int(174*scale)
        self.setMinimumSize(cover_w+20, cover_h+65); self.setMaximumWidth(cover_w+24)
        outer = QVBoxLayout(self); outer.setContentsMargins(9, 9, 9, 9); outer.setSpacing(7)
        cover = QLabel(); cover.setFixedSize(cover_w, cover_h); cover.setAlignment(Qt.AlignmentFlag.AlignCenter)
        cover.setStyleSheet("background:rgba(255,255,255,12);border-radius:10px;font-size:32px;color:#777")
        pix = QPixmap(game.get("cover", "")) if game.get("cover") else QPixmap()
        if not pix.isNull(): cover.setPixmap(pix.scaled(cover_w, cover_h, Qt.AspectRatioMode.KeepAspectRatioByExpanding, Qt.TransformationMode.SmoothTransformation))
        else: cover.setText("🎮")
        outer.addWidget(cover, 0, Qt.AlignmentFlag.AlignHCenter)
        if settings.get("show_title", True):
            name = QLabel(game["title"]); name.setStyleSheet("font-weight:600"); name.setWordWrap(True); outer.addWidget(name)
        if settings.get("show_platform", True):
            platform = QLabel(("◉  " if running else "")+game.get("platform", "Local")); platform.setObjectName("muted"); outer.addWidget(platform)
        if settings.get("show_playtime", True):
            hours = QLabel(format_hours(game.get("play_seconds", 0))); hours.setObjectName("muted"); hours.setStyleSheet("font-family:'JetBrains Mono';font-size:10px"); outer.addWidget(hours)
        if settings.get("show_favorite", True) and game.get("favorite"):
            star = QLabel("★ FAVORI"); star.setStyleSheet("color:#00F0FF;font-size:10px;font-weight:700"); outer.addWidget(star)
        if selected: self.setStyleSheet(self.styleSheet() + "QFrame#panel{border:1px solid #a99aff;background:rgba(104,88,190,75)}")
    def mousePressEvent(self, event):
        self.callback(self.game["id"]); super().mousePressEvent(event)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__(); self.settings = load_settings(); self.setWindowTitle("PRISM · Bibliothèque de jeux"); self.resize(1320, 820)
        self.setMinimumSize(980, 650); self.games = load_library(); self.filter_name = "Tous les jeux"
        self.selected_id = self.games[0]["id"] if self.games else None
        self.processes: dict[str, tuple[subprocess.Popen, float]] = {}
        root = QWidget(); root.setObjectName("root"); self.setCentralWidget(root)
        shell = QHBoxLayout(root); shell.setContentsMargins(12, 12, 12, 12); shell.setSpacing(12)
        sidebar = QFrame(); sidebar.setObjectName("sidebar"); sidebar.setFixedWidth(235)
        side = QVBoxLayout(sidebar); side.setContentsMargins(16, 22, 16, 18); side.setSpacing(5)
        brand = QLabel("◇  PRISM"); brand.setObjectName("brand"); side.addWidget(brand); side.addSpacing(22)
        side.addWidget(self.section_label("BIBLIOTHÈQUE"))
        self.nav_buttons = {}
        for name, icon in [("Tous les jeux", "▦"), ("Favoris", "☆"), ("Récents", "◷")]: self.add_nav(side, name, icon)
        side.addSpacing(12); side.addWidget(self.section_label("PLATEFORMES"))
        for name, icon in [("Steam", "●"), ("Epic Games", "◆"), ("GOG", "◉"), ("Local", "▣"), ("Émulateur", "◌")]: self.add_nav(side, name, icon)
        side.addStretch(1)
        add_btn = QPushButton("＋  Ajouter un jeu"); add_btn.clicked.connect(self.add_game); side.addWidget(add_btn)
        scan_btn = QPushButton("⌕  Scanner Steam / Epic"); scan_btn.clicked.connect(self.scan_games); side.addWidget(scan_btn)
        settings_btn = QPushButton("⚙  Apparence / Personnalisation"); settings_btn.clicked.connect(self.open_settings); side.addWidget(settings_btn)
        shell.addWidget(side)
        self.content = QWidget(); self.content.setStyleSheet("background:transparent")
        body = QVBoxLayout(self.content); body.setContentsMargins(28, 22, 28, 24); body.setSpacing(17)
        bar = QHBoxLayout(); self.search = QLineEdit(); self.search.setPlaceholderText("⌕  Rechercher dans la bibliothèque…"); self.search.textChanged.connect(self.render_games); bar.addWidget(self.search, 1)
        self.sort = QComboBox(); self.sort.addItems(["Titre A → Z", "Temps de jeu", "Dernière session"]); self.sort.currentIndexChanged.connect(self.render_games); bar.addWidget(self.sort)
        self.view_mode = QComboBox(); self.view_mode.addItems(["Grille", "Liste"]); self.view_mode.currentIndexChanged.connect(self.render_games); bar.addWidget(self.view_mode)
        body.addLayout(bar)
        self.hero = QFrame(); self.hero.setObjectName("panel"); self.hero.setMinimumHeight(265)
        hero_layout = QHBoxLayout(self.hero); hero_layout.setContentsMargins(28, 22, 24, 20)
        self.hero_info = QVBoxLayout(); self.hero_layout = hero_layout; hero_layout.addLayout(self.hero_info, 1)
        hero_layout.addStretch(1); body.addWidget(self.hero)
        head = QHBoxLayout(); self.heading = QLabel("Tous les jeux"); self.heading.setObjectName("title"); head.addWidget(self.heading); head.addStretch(1)
        self.count_label = QLabel(""); self.count_label.setObjectName("muted"); head.addWidget(self.count_label); body.addLayout(head)
        self.scroller = QScrollArea(); self.scroller.setWidgetResizable(True); self.scroller.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.library_canvas = QWidget(); self.library_layout = QGridLayout(self.library_canvas); self.library_layout.setContentsMargins(0, 0, 0, 0); self.library_layout.setSpacing({"Compact":8,"Normal":14,"Aéré":22}.get(self.settings.get("grid_spacing"),14))
        self.scroller.setWidget(self.library_canvas); body.addWidget(self.scroller, 1); shell.addWidget(self.content, 1)
        self.timer = QTimer(self); self.timer.timeout.connect(self.update_processes); self.timer.start(1000)
        self.setStyleSheet(build_stylesheet(self.settings)); self.render_all(); QTimer.singleShot(100, lambda: enable_windows_blur(int(self.winId())))

    def open_settings(self) -> None:
        dialog = SettingsDialog(self, self.settings)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.settings = dialog.settings; save_settings(self.settings); self.setStyleSheet(build_stylesheet(self.settings)); self.render_all()

    def section_label(self, text: str) -> QLabel:
        label = QLabel(text); label.setObjectName("muted"); label.setStyleSheet("font-size:10px;font-weight:700;letter-spacing:1px;padding:4px 10px"); return label

    def add_nav(self, layout, name: str, icon: str) -> None:
        button = QPushButton(f"{icon}   {name}"); button.setObjectName("nav"); button.clicked.connect(lambda checked=False, n=name: self.set_filter(n)); layout.addWidget(button); self.nav_buttons[name] = button

    def set_filter(self, name: str) -> None:
        self.filter_name = name
        for key, button in self.nav_buttons.items(): button.setProperty("active", key == name); button.style().unpolish(button); button.style().polish(button)
        self.render_all()

    def current_game(self) -> dict | None:
        return next((g for g in self.games if g["id"] == self.selected_id), None)

    def render_all(self) -> None:
        self.heading.setText(self.filter_name); self.render_hero(); self.render_games()

    def render_hero(self) -> None:
        while self.hero_info.count():
            item = self.hero_info.takeAt(0); widget = item.widget()
            if widget: widget.deleteLater()
        game = self.current_game()
        if not game:
            label = QLabel("Votre bibliothèque commence ici"); label.setStyleSheet("font-size:25px;font-weight:700"); self.hero_info.addWidget(label)
            desc = QLabel("Ajoutez vos jeux PC pour les retrouver et les lancer depuis un seul endroit."); desc.setObjectName("muted"); self.hero_info.addWidget(desc)
            button = QPushButton("＋  Ajouter un jeu"); button.setObjectName("play"); button.clicked.connect(self.add_game); self.hero_info.addWidget(button, 0, Qt.AlignmentFlag.AlignLeft); self.hero_info.addStretch(1); return
        bg = QPixmap(game.get("background", "")) if game.get("background") else QPixmap()
        if bg.isNull() and game.get("cover"): bg = QPixmap(game["cover"])
        if not bg.isNull() and self.settings.get("dynamic_background", True):
            self.hero.setStyleSheet("QFrame#panel{border-radius:16px;border:1px solid rgba(255,255,255,35);background-image:linear-gradient(90deg,rgba(18,20,30,245),rgba(18,20,30,155));}")
            # Use image as a soft visual beneath a dark translucent overlay.
            self.hero.setStyleSheet(self.hero.styleSheet() + f" QFrame#panel{{background-image:url('{game.get('background') or game.get('cover')}');background-position:center;background-repeat:no-repeat;}}")
        else: self.hero.setStyleSheet("")
        title = QLabel(game["title"]); title.setStyleSheet("font-size:34px;font-weight:700;background:transparent"); self.hero_info.addWidget(title)
        desc = QLabel(f"{game.get('platform','Local')}   ·   {format_hours(game.get('play_seconds',0))} joués"); desc.setObjectName("muted"); desc.setStyleSheet(desc.styleSheet() + "background:transparent"); self.hero_info.addWidget(desc)
        recent = QLabel("Dernière session : " + display_date(game.get("last_played"))); recent.setObjectName("muted"); recent.setStyleSheet("background:transparent"); self.hero_info.addWidget(recent); self.hero_info.addSpacing(11)
        row = QHBoxLayout(); play = QPushButton("▶  JOUER"); play.setObjectName("play"); play.clicked.connect(self.launch_game); row.addWidget(play)
        fav = QPushButton("★ Favori" if game.get("favorite") else "☆ Favori"); fav.clicked.connect(self.toggle_favorite); row.addWidget(fav)
        edit = QPushButton("Modifier"); edit.clicked.connect(self.edit_game); row.addWidget(edit)
        remove = QPushButton("Supprimer"); remove.clicked.connect(self.delete_game); row.addWidget(remove); row.addStretch(1)
        self.hero_info.addLayout(row); self.hero_info.addStretch(1)

    def visible_games(self) -> list[dict]:
        query = self.search.text().casefold().strip(); games = self.games[:]
        if self.filter_name == "Favoris": games = [g for g in games if g.get("favorite")]
        elif self.filter_name == "Récents": games = sorted(games, key=lambda g: g.get("last_played") or "", reverse=True)
        elif self.filter_name in PLATFORMS: games = [g for g in games if g.get("platform") == self.filter_name]
        if query: games = [g for g in games if query in g["title"].casefold() or query in g.get("platform", "").casefold()]
        if self.sort.currentIndex() == 0: games.sort(key=lambda g: g["title"].casefold())
        elif self.sort.currentIndex() == 1: games.sort(key=lambda g: g.get("play_seconds", 0), reverse=True)
        else: games.sort(key=lambda g: g.get("last_played") or "", reverse=True)
        return games

    def render_games(self) -> None:
        while self.library_layout.count():
            item = self.library_layout.takeAt(0)
            if item.widget(): item.widget().deleteLater()
        games = self.visible_games(); self.count_label.setText(f"{len(games)} jeu{'x' if len(games) != 1 else ''}")
        if self.view_mode.currentIndex() == 1:
            listing = QListWidget(); listing.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
            for game in games:
                item = QListWidgetItem(f"🎮   {game['title']}      ·  {game.get('platform','Local')}      ·  {format_hours(game.get('play_seconds',0))}")
                item.setData(Qt.ItemDataRole.UserRole, game["id"]); listing.addItem(item)
                if game["id"] == self.selected_id: listing.setCurrentItem(item)
            listing.itemClicked.connect(lambda item: self.select_game(item.data(Qt.ItemDataRole.UserRole))); self.library_layout.addWidget(listing, 0, 0)
        else:
            cols = max(1, min(6, self.width() // 190))
            for i, game in enumerate(games): self.library_layout.addWidget(GameCard(game, game["id"] == self.selected_id, self.select_game, self.settings, game["id"] in self.processes), i // cols, i % cols)
            self.library_layout.setRowStretch((len(games) + cols - 1) // cols, 1)
        if not games:
            empty = QLabel("Aucun jeu ici. Utilisez « Ajouter un jeu » pour commencer."); empty.setObjectName("muted"); self.library_layout.addWidget(empty, 0, 0)

    def select_game(self, game_id: str) -> None:
        self.selected_id = game_id; self.render_hero(); self.render_games()

    def add_game(self) -> None:
        dialog = GameDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            game = {"id": str(uuid.uuid4()), **dialog.values(), "play_seconds": 0, "last_played": None}
            self.games.append(game); self.selected_id = game["id"]; save_library(self.games); self.render_all()

    def edit_game(self) -> None:
        game = self.current_game()
        if not game: return
        dialog = GameDialog(self, game)
        if dialog.exec() == QDialog.DialogCode.Accepted: game.update(dialog.values()); save_library(self.games); self.render_all()

    def delete_game(self) -> None:
        game = self.current_game()
        if not game: return
        answer = QMessageBox.question(self, "Supprimer le jeu", f"Supprimer « {game['title']} » de la bibliothèque ?")
        if answer == QMessageBox.StandardButton.Yes:
            self.games.remove(game); self.selected_id = self.games[0]["id"] if self.games else None; save_library(self.games); self.render_all()

    def toggle_favorite(self) -> None:
        game = self.current_game()
        if game: game["favorite"] = not game.get("favorite", False); save_library(self.games); self.render_all()

    def launch_game(self) -> None:
        game = self.current_game()
        if not game: return
        executable = game.get("executable", "")
        if not executable or not Path(executable).is_file():
            QMessageBox.warning(self, "Exécutable introuvable", "Choisissez un fichier .exe valide avec le bouton Modifier."); return
        try:
            process = subprocess.Popen([executable], cwd=str(Path(executable).parent))
            self.processes[game["id"]] = (process, time.monotonic())
            game["last_played"] = now_iso(); save_library(self.games); self.render_all()
        except OSError as exc: QMessageBox.critical(self, "Échec du lancement", str(exc))

    def update_processes(self) -> None:
        changed = False
        for game_id, (process, started) in list(self.processes.items()):
            if process.poll() is not None:
                game = next((g for g in self.games if g["id"] == game_id), None)
                if game:
                    game["play_seconds"] = int(game.get("play_seconds", 0) + max(0, time.monotonic() - started)); changed = True
                del self.processes[game_id]
        if changed: save_library(self.games); self.render_all()

    def scan_games(self) -> None:
        found: list[dict] = []; known = {str(Path(g.get("executable", "")).resolve()).casefold() for g in self.games if g.get("executable")}
        steam_dirs = [Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / "Steam" / "steamapps",
                      Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Steam" / "steamapps"]
        for steam in steam_dirs:
            if not steam.is_dir(): continue
            for manifest in steam.glob("appmanifest_*.acf"):
                try:
                    text = manifest.read_text(encoding="utf-8", errors="ignore")
                    name = re.search(r'"name"\s+"([^"]+)"', text); installdir = re.search(r'"installdir"\s+"([^"]+)"', text)
                    if name:
                        exe = str(steam / "common" / (installdir.group(1) if installdir else name.group(1)))
                        if exe.casefold() not in known:
                            found.append({"id": str(uuid.uuid4()), "title": name.group(1), "platform": "Steam", "executable": "", "install_dir": exe,
                                          "cover": "", "background": "", "favorite": False, "play_seconds": 0, "last_played": None})
                            known.add(exe.casefold())
                except OSError: continue
        epic_roots = [Path(os.environ.get("ProgramData", r"C:\ProgramData")) / "Epic" / "EpicGamesLauncher" / "Data" / "Manifests"]
        for root in epic_roots:
            if not root.is_dir(): continue
            for manifest in root.glob("*.item"):
                try:
                    data = json.loads(manifest.read_text(encoding="utf-8")); title = data.get("DisplayName"); exe = data.get("LaunchExecutable", "")
                    install = data.get("InstallLocation", ""); path = str(Path(install) / exe) if install and exe else ""
                    if title and (not path or path.casefold() not in known):
                        found.append({"id": str(uuid.uuid4()), "title": title, "platform": "Epic Games", "executable": path, "cover": "", "background": "",
                                      "favorite": False, "play_seconds": 0, "last_played": None});
                        if path: known.add(path.casefold())
                except (OSError, json.JSONDecodeError): continue
        if found:
            self.games.extend(found); self.selected_id = found[0]["id"]; save_library(self.games); self.render_all()
        QMessageBox.information(self, "Analyse terminée", f"{len(found)} jeu(x) ajouté(s).\n\nLes jeux Steam sont détectés depuis leurs manifestes. Steam peut être sélectionné comme exécutable dans Modifier. Les manifestes Epic fournissent souvent le chemin de lancement directement.")

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        if hasattr(self, "games"): self.render_games()


def main() -> None:
    app = QApplication(sys.argv); app.setApplicationName("PRISM"); app.setStyle("Fusion")
    window = MainWindow(); window.show(); sys.exit(app.exec())


if __name__ == "__main__": main()

