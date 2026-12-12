# =============================================================================
# BLOXCY TITAN OS - VERSION 11.0 MASTER BUILD
# =============================================================================
import sys
import os
import json
import re
import requests
import datetime
import math
import time
import io
import contextlib
import hashlib
import hmac
import uuid
import tempfile
import wikipedia
from collections import Counter
from urllib.parse import urlparse

# OCR Engine (optional — graceful fallback)
try:
    import pytesseract
    from PIL import Image
    HAS_TESSERACT = True
except ImportError:
    HAS_TESSERACT = False

# Local AI & Titanium Modules
from core.ai_gravity import summarize_text, analyze_intel, check_ollama_status, get_tinyllama_answer
from core.titan.forensics import BloxcyInterceptor, NetworkAuditor
from core.titan.security import FingerprintScrambler, GhostModeHandler

import psutil
import pyttsx3

# Web Scraping
from bs4 import BeautifulSoup

# PySide6 GUI Framework
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QTabWidget, QToolBar, QLineEdit, QTextEdit,
    QTextBrowser, QPushButton, QVBoxLayout, QHBoxLayout, QWidget, QDockWidget,
    QLabel, QListWidget, QMessageBox, QFileDialog, QCheckBox, QMenu,
    QStackedWidget, QToolTip, QColorDialog, QRubberBand, QProgressBar
)
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWebEngineCore import (
    QWebEngineProfile, QWebEnginePage, QWebEngineUrlRequestInterceptor,
    QWebEngineScript
)
from PySide6.QtCore import Qt, QTimer, QEvent, QThread, Signal, QUrl, QRect, QPoint, QSize, QBuffer, QIODevice, QByteArray, QObject
from PySide6.QtGui import (
    QIcon, QFont, QColor, QPalette, QKeySequence, QPixmap, QAction,
    QShortcut, QGuiApplication, QPainter, QCursor, QPen, QBrush
)


# =============================================================================
# 1. SYSTEM DIRECTIVES & CONSTANTS
# =============================================================================
VERSION = "20 PEAK-BLOXCY"
DATA_DIR = os.path.join(os.path.expanduser("~"), "BloxcyData")
USER_DB_PATH = os.path.join(DATA_DIR, "bloxcy_registry.json")
LOG_PATH = os.path.join(DATA_DIR, "system_runtime.log")
HISTORY_PATH = os.path.join(DATA_DIR, "encrypted_history.json")
CONFIG_PATH = os.path.join(DATA_DIR, "titan_config.json")
INTERESTS_PATH = os.path.join(DATA_DIR, "interests.json")
RECOVERY_PATH = os.path.join(DATA_DIR, "session_recovery.json")
BOOKMARKS_PATH = os.path.join(DATA_DIR, "bookmarks.json")

if not os.path.exists(DATA_DIR):
    os.makedirs(DATA_DIR)

SECURITY_BLACKLIST = [
    "violence", "gambling", "drugs", "piracy",
    "hacking", "malware", "phishing", "scam", "extortion"
]

# =============================================================================
# IDENTITY & INTEGRITY CONSTANTS
# =============================================================================
LOCAL_SALT = "BLOXCY_TITAN_SECRET_SALT_83"
SIG_SECRET = "BLOXCY_CONFIG_INTEGRITY_KEY_v11"
# The developer's hardware-bound ID (this machine). Do not share or modify.
MASTER_ID = "072abbb1f32809bcd9edf9b08ccf466b82b95a40b99d9fab17bd8575f486b83b"


def generate_hardware_id() -> str:
    """Generates a deterministic 64-char hex ID bound to this machine's MAC address."""
    mac = uuid.getnode()
    raw = f"{mac}{LOCAL_SALT}"
    return hashlib.sha256(raw.encode()).hexdigest()


def _hash_password(password: str) -> str:
    """Hashes a password with the local salt using SHA-256."""
    return hashlib.sha256(f"{password}{LOCAL_SALT}".encode()).hexdigest()


def _sign_config(data: dict) -> str:
    """Creates an HMAC-SHA256 signature over sorted config keys (excluding __signature__)."""
    payload = json.dumps(
        {k: v for k, v in sorted(data.items()) if k != "__signature__"},
        separators=(",", ":")
    )
    return hmac.new(SIG_SECRET.encode(), payload.encode(), hashlib.sha256).hexdigest()

YOUTUBE_ADBLOCK_JS = """
(function() {
    if (!window.location.hostname.includes('youtube.com')) return;

    let styleInjected = false;

    const killAds = () => {
        if (!styleInjected && document.head) {
            const style = document.createElement('style');
            style.innerHTML = `
                ytd-ad-slot-renderer,
                ytd-promoted-sparkles-web-renderer,
                .ytd-display-ad-renderer,
                #masthead-ad,
                .ytp-ad-overlay-container,
                .ytp-ad-message-container,
                ytd-action-companion-ad-renderer {
                    display: none !important;
                }
            `;
            document.head.appendChild(style);
            styleInjected = true;
        }

        const skipButtons = document.querySelectorAll(
            '.ytp-ad-skip-button, .ytp-ad-skip-button-modern, .ytp-ad-overlay-close-button'
        );
        if (skipButtons) skipButtons.forEach(btn => btn.click());

        const moviePlayer = document.getElementById('movie_player');
        if (moviePlayer && moviePlayer.classList.contains('ad-showing')) {
            document.querySelectorAll('video').forEach(v => {
                if (!isNaN(v.duration) && v.duration > 0) {
                    v.currentTime = v.duration;
                }
            });
        }
    };
    setInterval(killAds, 250);
})();
"""


# =============================================================================
# 2. DATA & CONFIGURATION MANAGER
# =============================================================================
class BloxcyDataManager:
    def __init__(self):
        self.registry = self.load_json(USER_DB_PATH)
        self.history = self.load_json(HISTORY_PATH, is_list=True)
        self.interests = self.load_json(INTERESTS_PATH, is_list=True)
        self.bookmarks = self.load_json(BOOKMARKS_PATH, is_list=True)
        self.settings = self.load_settings()

    def load_json(self, path, is_list=False):
        if os.path.exists(path):
            try:
                with open(path, "r") as f:
                    return json.load(f)
            except Exception:
                return [] if is_list else {}
        return [] if is_list else {}

    def load_settings(self):
        default_config = {
            "theme_hex": "#FF6600",
            "theme_name": "Titan Orange",
            "safe_search": True,
            "stealth_mode": False,
        }
        self.config_verified = False
        if os.path.exists(CONFIG_PATH):
            try:
                with open(CONFIG_PATH, "r") as f:
                    loaded = json.load(f)
                stored_sig = loaded.get("__signature__", "")
                expected_sig = _sign_config(loaded)
                self.config_verified = hmac.compare_digest(stored_sig, expected_sig)
                return {**default_config, **loaded}
            except Exception:
                pass
        # First run — auto-sign and save default config
        default_config["__signature__"] = _sign_config(default_config)
        with open(CONFIG_PATH, "w") as f:
            json.dump(default_config, f, indent=4)
        self.config_verified = True
        return default_config

    def save_settings(self):
        # Attach integrity signature before writing to disk
        self.settings["__signature__"] = _sign_config(self.settings)
        with open(CONFIG_PATH, "w") as f:
            json.dump(self.settings, f, indent=4)
        self.config_verified = True

    def save_registry(self, data):
        with open(USER_DB_PATH, "w") as f:
            json.dump(data, f, indent=4)

    def save_history(self, history_list):
        if self.settings.get("stealth_mode"):
            return
        with open(HISTORY_PATH, "w") as f:
            json.dump(history_list[:1000], f, indent=4)

    def save_interests(self, query):
        if self.settings.get("stealth_mode") or not query:
            return
        self.interests.append(query)
        with open(INTERESTS_PATH, "w") as f:
            json.dump(self.interests[-100:], f, indent=4)

    def save_bookmarks(self):
        with open(BOOKMARKS_PATH, "w") as f:
            json.dump(self.bookmarks, f, indent=4)

    def add_bookmark(self, title, url):
        entry = {"title": title, "url": url}
        if entry not in self.bookmarks:
            self.bookmarks.append(entry)
            self.save_bookmarks()

    def remove_bookmark(self, url):
        self.bookmarks = [b for b in self.bookmarks if b.get("url") != url]
        self.save_bookmarks()

    def save_recovery(self, urls):
        if not self.settings.get("stealth_mode"):
            with open(RECOVERY_PATH, "w") as f:
                json.dump(urls, f)

    def log_event(self, message):
        if self.settings.get("stealth_mode"):
            return
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        try:
            with open(LOG_PATH, "a", encoding="utf-8") as f:
                f.write(f"[{timestamp}] {message}\n")
        except Exception:
            pass


# =============================================================================
# 3. THREADS: HARDWARE, FEED, & INTELLIGENCE
# =============================================================================
class ResourceMonitor(QThread):
    stats_ready = Signal(str)

    def run(self):
        while True:
            try:
                cpu = psutil.cpu_percent(interval=1)
                ram = psutil.virtual_memory().percent
                self.stats_ready.emit(
                    f" [ TITAN KERNEL ]  CPU: {cpu}%  |  RAM: {ram}%   |  SECURE GATE: ONLINE "
                )
            except Exception:
                pass
            time.sleep(2)


class FeedHunter(QThread):
    feed_ready = Signal(list)

    def __init__(self, interests):
        super().__init__()
        self.interests = interests

    def run(self):
        if not self.interests:
            self.feed_ready.emit([])
            return

        freq = {}
        for i in self.interests[-30:]:
            freq[i] = freq.get(i, 0) + 1

        top_topics = sorted(freq, key=freq.get, reverse=True)[:3]
        all_results = []

        for topic in top_topics:
            try:
                r = requests.get(
                    f"https://news.google.com/rss/search?q={topic}&hl=en-US&gl=US&ceid=US:en",
                    timeout=10,
                )
                soup = BeautifulSoup(r.text, "xml")
                for item in soup.find_all("item")[:3]:
                    all_results.append({
                        "topic": topic.upper(),
                        "title": item.find("title").text,
                        "url": item.find("link").text,
                    })
            except Exception as e:
                print(f"Titan Error: FeedHunter failed on topic '{topic}' - {e}")
                continue

        self.feed_ready.emit(all_results)


class GlobalScraper(QThread):
    results_ready = Signal(list)

    def __init__(self, query):
        super().__init__()
        self.query = query

    def run(self):
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }
        try:
            r = requests.get(
                f"https://www.google.com/search?q={self.query}",
                headers=headers,
                timeout=10,
            )
            soup = BeautifulSoup(r.text, "html.parser")
            intel_list = []
            for g in soup.find_all("div", class_="g")[:5]:
                title = g.find("h3")
                link = g.find("a", href=True)
                snippet = g.find("div", class_="VwiC3b")
                if title and link:
                    intel_list.append({
                        "title": title.text,
                        "url": link["href"],
                        "info": snippet.text if snippet else "No intel.",
                    })
            self.results_ready.emit(intel_list)
        except Exception as e:
            self.results_ready.emit([{"title": "ERROR", "info": str(e), "url": ""}])


class IntelScraper(QThread):
    intel_ready = Signal(str, str, str)

    def __init__(self, query):
        super().__init__()
        self.query = query

    def run(self):
        title = f"INTEL REPORT: {self.query.upper()}"
        try:
            data_body = wikipedia.summary(self.query, sentences=4)
        except Exception:
            data_body = "Intel unavailable for this node. Ensure precise query mapping."
        self.intel_ready.emit(title, data_body, self.query)


class VisionCore(QThread):
    vision_ready = Signal(str)

    def __init__(self, image_path):
        super().__init__()
        self.image_path = image_path

    def run(self):
        try:
            import easyocr
            reader = easyocr.Reader(["en"], gpu=False)
            results = reader.readtext(self.image_path, detail=0)
            self.vision_ready.emit(
                " ".join(results) if results else "VISION_ERR: No textual data detected."
            )
        except Exception as e:
            self.vision_ready.emit(f"VISION_CRITICAL_FAIL: {str(e)}")


class AIHealthMonitor(QThread):
    """Asynchronous background monitor for TinyLLama availability."""
    status_changed = Signal(bool)
    diagnostic_info = Signal(str)

    def run(self):
        while True:
            # Performs a check and captures diagnostic info
            is_online = check_ollama_status()
            self.status_changed.emit(is_online)
            
            # Log the current active model or why it failed
            if is_online:
                from core.ai_gravity import _engine
                self.diagnostic_info.emit(f"AI_DIAG: LLM Node Ready. Active Model: {_engine.ollama.model}")
            else:
                self.diagnostic_info.emit("AI_DIAG: LLM Node Not Found. Search 'Ollama' in browser to install.")
            
            time.sleep(30) # Diagnostics are less frequent than status


class SourceIntelWorker(QThread):
    """Asynchronous worker for source code architectural analysis."""
    intel_ready = Signal(str)
    error_occurred = Signal(str)

    def __init__(self, filepath):
        super().__init__()
        self.filepath = filepath

    def run(self):
        try:
            lines = []
            with open(self.filepath, "r", encoding="utf-8") as f:
                for _ in range(1000):
                    line = f.readline()
                    if not line: break
                    lines.append(line)
            
            # Context compression for local models
            code_digest = "".join(lines)
            if len(code_digest) > 12000:
                code_digest = code_digest[:7000] + "\n\n[...] [TITAN_CORE_TRUNCATED] \n\n" + code_digest[-3000:]
            
            prompt = (
                "ARCHITECTURE_AUDIT: Explain the core logic of this Bloxcy Titan script. "
                "Highlight tab management and security features. Under 600 words.\n\n"
            ) + code_digest
            
            # Send to Ollama (Blocking call, now in background)
            ans = get_tinyllama_answer(prompt)
            self.intel_ready.emit(ans)
        except Exception as e:
            self.error_occurred.emit(str(e))


# =============================================================================
# 4. SECURE NETWORK INTERCEPTOR + DIGITAL FORENSICS
# =============================================================================

# =============================================================================
# 4. SYSTEM ANIMATIONS & MOTION ENGINE
# =============================================================================
from PySide6.QtCore import QPropertyAnimation, QEasingCurve, QSequentialAnimationGroup, QParallelAnimationGroup

class TitanAnimations:
    """Helper for premium UI transitions and micro-animations."""
    
    @staticmethod
    def fade_in(widget, duration=400):
        anim = QPropertyAnimation(widget, b"windowOpacity")
        anim.setDuration(duration)
        anim.setStartValue(0.0)
        anim.setEndValue(1.0)
        anim.setEasingCurve(QEasingCurve.InOutQuad)
        anim.start()
        return anim

    @staticmethod
    def slide_up(widget, start_y, end_y, duration=500):
        anim = QPropertyAnimation(widget, b"pos")
        anim.setDuration(duration)
        pos = widget.pos()
        anim.setStartValue(QPoint(pos.x(), start_y))
        anim.setEndValue(QPoint(pos.x(), end_y))
        anim.setEasingCurve(QEasingCurve.OutCubic)
        anim.start()
        return anim





class SecureGatePage(QWebEnginePage):
    def __init__(self, parent, manager):
        super().__init__(parent)
        self.manager = manager

    def acceptNavigationRequest(self, url, _type, isMainFrame):
        url_str = url.toString().lower()
        # Block dangerous file downloads
        if any(url_str.endswith(ext) for ext in [".exe", ".msi", ".bat", ".scr"]):
            return False
        # Force SafeSearch on Google
        if (
            self.manager.settings.get("safe_search")
            and "google.com" in url_str
            and "/search" in url_str
            and "safe=active" not in url_str
        ):
            joiner = "&" if "?" in url_str else "?"
            new_url_str = url.toString() + joiner + "safe=active&ssui=on"
            QTimer.singleShot(0, lambda u=new_url_str: self.load(QUrl(u)))
            return False
        return True



# =============================================================================
# 5. COMMAND PALETTE — POWER-USER INTERFACE
# =============================================================================
class CommandPalette(QWidget):
    """A spotlight-style overlay for rapid internal command execution."""
    
    def __init__(self, parent):
        super().__init__(parent)
        self.setFixedSize(600, 450)
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.ToolTip)
        self.setAttribute(Qt.WA_TranslucentBackground)
        
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        
        self.container = QWidget()
        self.container.setObjectName("PaletteContainer")
        # Reuse existing stylesheet logic or add specific ones
        self.container.setStyleSheet("""
            #PaletteContainer {
                background-color: #111; border: 2px solid #FF6600;
                border-radius: 12px;
            }
        """)
        
        self.inner_layout = QVBoxLayout(self.container)
        
        self.search_bar = QLineEdit()
        self.search_bar.setPlaceholderText("Engage Titan Command... (e.g., 'ghost on', 'analyze', 'forensics')")
        self.search_bar.setStyleSheet("font-size: 18px; height: 50px; border: none; border-bottom: 1px solid #333;")
        self.search_bar.returnPressed.connect(self.execute_command)
        
        self.results_list = QListWidget()
        self.results_list.setStyleSheet("background: transparent; border: none;")
        
        self.inner_layout.addWidget(self.search_bar)
        self.inner_layout.addWidget(self.results_list)
        self.layout.addWidget(self.container)
        
        self.hide()

    def show_at_center(self):
        parent_rect = self.parent().rect()
        self.move(parent_rect.center() - self.rect().center())
        self.show()
        self.search_bar.setFocus()
        TitanAnimations.fade_in(self)

    def execute_command(self):
        cmd = self.search_bar.text().lower().strip()
        self.parent().process_titan_command(cmd)
        self.hide()


# =============================================================================
# 6. UI STYLESHEETS
# =============================================================================
def generate_css(theme_hex):
    return f"""
        QMainWindow, QWidget {{
            background-color: #080808; color: #E0E0E0;
            font-family: 'Consolas', monospace;
        }}
        QToolBar {{
            background: #111; border-bottom: 2px solid {theme_hex};
            padding: 8px; spacing: 10px;
        }}
        QLineEdit, QTextEdit {{
            background-color: #1a1a1a; border: 1px solid #333;
            border-radius: 8px; padding: 10px; color: {theme_hex};
            font-weight: bold; font-family: 'Consolas';
        }}
        QLineEdit:hover, QTextEdit:hover {{
            border: 1px solid {theme_hex};
            background-color: #1e1e1e;
        }}
        QLineEdit:focus, QTextEdit:focus {{
            border: 1px solid {theme_hex};
            background-color: #222;
        }}
        QTextBrowser, QListWidget {{
            background-color: #0c0c0c; border: 1px solid #222;
            border-radius: 8px; padding: 12px; color: #bbb;
            line-height: 1.6;
        }}
        QPushButton {{
            background-color: {theme_hex}; color: #000;
            font-weight: 900; border: none; border-radius: 6px;
            padding: 10px 18px;
        }}
        QPushButton:hover {{
            background-color: #ffffff; color: #000;
            border-radius: 8px;
        }}
        QPushButton:pressed {{
            background-color: #999; color: #111;
        }}
        QTabBar::tab {{
            background: #151515; color: #666;
            padding: 12px 25px; border: 1px solid #222;
            border-bottom: none;
            border-top-left-radius: 6px;
            border-top-right-radius: 6px;
        }}
        QTabBar::tab:hover {{
            background: #252525; color: #fff;
        }}
        QTabBar::tab:selected {{
            background: {theme_hex}; color: #000; font-weight: bold;
        }}
        QDockWidget::title {{
            background: #111; padding: 10px; color: {theme_hex};
            text-align: center; font-size: 13px; font-weight: bold;
            border-bottom: 1px solid #222;
        }}
        QMenu {{
            background: #111; color: {theme_hex};
            border: 1px solid #333; border-radius: 4px;
        }}
        QMenu::item:selected {{
            background: #333;
        }}
    """


def generate_home_html(theme_hex, inverted=False):
    filter_style = "filter: invert(1) hue-rotate(180deg);" if inverted else ""
    return f"""
    <!DOCTYPE html><html><head><style>
        body {{
            background: #000; color: {theme_hex};
            font-family: 'Consolas', monospace;
            display: flex; flex-direction: column;
            justify-content: center; align-items: center;
            height: 100vh; margin: 0; overflow: hidden;
            {filter_style}
        }}
        h1 {{
            font-size: 160px; margin: 0; font-weight: 900;
            letter-spacing: -10px;
            text-shadow: 0 0 30px {theme_hex};
        }}
        .version {{
            color: #333; font-size: 16px; letter-spacing: 12px;
            margin-bottom: 50px; text-transform: uppercase;
            font-weight: bold;
        }}
        .search-input {{
            padding: 25px 40px; width: 650px;
            background: transparent; border: 3px solid {theme_hex};
            color: #fff; font-size: 26px; border-radius: 50px;
            outline: none; text-align: center;
        }}
    </style></head><body>
        <div><h1>BLOXCY</h1></div>
        <div class="version"> V{VERSION} </div>
        <form action="https://www.google.com/search">
            <input type="text" name="q" class="search-input"
                   placeholder="[ ENGAGE_OMNI_NODE ]" autofocus autocomplete="off">
        </form>
    </body></html>
    """


# =============================================================================
# 6. BLOXCY TITAN - MASTER OS WINDOW
# =============================================================================
@contextlib.contextmanager
def stdoutIO(stdout=None):
    old = sys.stdout
    stdout = stdout or io.StringIO()
    sys.stdout = stdout
    yield stdout
    sys.stdout = old


class BloxcyTitan(QMainWindow):
    def __init__(self, user_id="OPERATOR", user_data=None):
        super().__init__()
        self.user_id = user_id
        self.user_data = user_data or {}
        self.is_verified_user = self.user_data.get("verified", False)
        self.manager = BloxcyDataManager()
        self.theme_hex = self.manager.settings.get("theme_hex", "#FF6600")
        self.inverted = False

        verified_tag = " \u2713" if self.is_verified_user else ""
        self.setWindowTitle(f"BLOXCY TITAN | OPERATOR: {self.user_id}{verified_tag} | BUILD: {VERSION}")
        self.resize(1800, 1000)
        self.setStyleSheet(generate_css(self.theme_hex))

        # Titan Architecture Handlers
        self.scrambler = FingerprintScrambler()
        self.ghost_handler = GhostModeHandler(QWebEngineProfile.defaultProfile())
        self.palette = CommandPalette(self)
        
        # Install handlers
        self.interceptor = BloxcyInterceptor(self.manager)
        self.interceptor.signals.forensics_updated.connect(self._on_forensics_event)
        QWebEngineProfile.defaultProfile().setUrlRequestInterceptor(self.interceptor)
        self.apply_privacy_profile(self.manager.settings.get("stealth_mode", False))

        # Inject YouTube Adblocker
        yt_script = QWebEngineScript()
        yt_script.setName("BloxcyYTAdblock")
        yt_script.setInjectionPoint(QWebEngineScript.DocumentCreation)
        yt_script.setRunsOnSubFrames(True)
        yt_script.setWorldId(QWebEngineScript.MainWorld)
        yt_script.setSourceCode(YOUTUBE_ADBLOCK_JS)
        QWebEngineProfile.defaultProfile().scripts().insert(yt_script)

        # Audio & Logic Core Init
        self.speech_engine = pyttsx3.init()
        self.narrator_on = False
        self.tab_previews = {}
        self.closed_tab_stack = []

        # UI Setup
        self.tabs = QTabWidget(documentMode=True, tabsClosable=True)
        self.tabs.setMovable(True)
        self.tabs.currentChanged.connect(self.update_tab_preview)
        self.tabs.currentChanged.connect(self.update_tab_activity)
        self.tabs.tabBar().setMouseTracking(True)
        self.tabs.tabBar().installEventFilter(self)
        self.tabs.tabCloseRequested.connect(self.close_session_tab)
        self.setCentralWidget(self.tabs)

        self.statusBar().setStyleSheet(
            f"background: #000; color: {self.theme_hex}; "
            f"font-family: Consolas; font-weight: bold; padding: 5px;"
        )
        self.res_mon = ResourceMonitor()
        self.res_mon.stats_ready.connect(lambda s: self.statusBar().showMessage(s))
        self.res_mon.start()

        self.build_terminal_dock()
        self.build_ai_dock()
        self.build_overview_dock()
        self.build_settings_dock()
        self.build_operator_hub()
        self.build_master_toolbar()

        # Global Shortcuts
        self.setup_global_shortcuts()

        # Blackbox Recovery Check
        self.check_session_recovery()

        # Blackbox Timer (Saves state every 30s)
        self.recovery_timer = QTimer(self)
        self.recovery_timer.timeout.connect(self.save_current_session)
        self.recovery_timer.start(30000)

        # TinyLLama (Ollama) Monitor — Non-blocking background thread
        self.ai_health_thread = AIHealthMonitor()
        self.ai_health_thread.status_changed.connect(self.update_ai_status_ui)
        self.ai_health_thread.diagnostic_info.connect(lambda s: self.log_to_terminal(s))
        self.ai_health_thread.start()

        # Performance & Anti-Bloat: Tab Hibernation (5m threshold)
        self.tab_last_seen = {} # map index -> timestamp
        self.hibernated_urls = {} # map index -> original_url
        self.perf_timer = QTimer(self)
        self.perf_timer.timeout.connect(self.hibernate_inactive_tabs)
        self.perf_timer.start(60000) # Check every minute

        # Owner Handshake & Verified Status
        self._verify_owner()
        self._update_verified_badge()

    def _verify_owner(self):
        """Secret Owner Handshake: matches this machine's hardware ID against MASTER_ID."""
        current_id = generate_hardware_id()
        self.is_owner = (current_id == MASTER_ID)
        if self.is_owner:
            print("[TITAN] OWNER HANDSHAKE: AUTHENTICATED — TITAN SUITE UNLOCKED")
        else:
            print(f"[TITAN] OPERATOR MODE — ID: {current_id[:16]}...")

    def _update_verified_badge(self):
        """Updates the status bar with the config integrity verified badge."""
        verified = self.manager.config_verified
        badge = "  ✓ VERIFIED" if verified else "  ✗ CONFIG TAMPERED"
        badge_color = "#00FF41" if verified else "#FF0000"
        self.statusBar().setStyleSheet(
            f"background: #000; color: {self.theme_hex}; "
            f"font-family: Consolas; font-weight: bold; padding: 5px;"
        )
        # Show badge as a permanent widget in the status bar
        if not hasattr(self, "_verified_label"):
            from PySide6.QtWidgets import QLabel
            self._verified_label = QLabel()
            self._verified_label.setStyleSheet("font-family: Consolas; font-weight: bold; padding: 0 10px;")
            self.statusBar().addPermanentWidget(self._verified_label)
        self._verified_label.setText(badge)
        self._verified_label.setStyleSheet(
            f"font-family: Consolas; font-weight: bold; padding: 0 10px; color: {badge_color};"
        )

    def _track_thread(self, thread):
        """Monitors and cleans up terminated background threads."""
        if not hasattr(self, "_active_threads"):
            self._active_threads = []
        
        # Remove stopped threads to prevent memory buildup
        self._active_threads = [t for t in self._active_threads if t.isRunning()]
        self._active_threads.append(thread)

    # --- ARCHITECTURE MODULES ---
    def setup_global_shortcuts(self):
        sc_new = QShortcut(QKeySequence("Ctrl+T"), self)
        sc_new.setContext(Qt.ApplicationShortcut)
        sc_new.activated.connect(lambda: self.create_new_tab())

        sc_close = QShortcut(QKeySequence("Ctrl+W"), self)
        sc_close.setContext(Qt.ApplicationShortcut)
        sc_close.activated.connect(
            lambda: self.close_session_tab(self.tabs.currentIndex())
        )

        sc_restore = QShortcut(QKeySequence("Ctrl+Shift+T"), self)
        sc_restore.setContext(Qt.ApplicationShortcut)
        sc_restore.activated.connect(self.restore_last_tab)

        sc_hub = QShortcut(QKeySequence("Ctrl+H"), self)
        sc_hub.setContext(Qt.ApplicationShortcut)
        sc_hub.activated.connect(
            lambda: self.hub_dock.setVisible(not self.hub_dock.isVisible())
        )

        sc_palette = QShortcut(QKeySequence("Ctrl+Shift+P"), self)
        sc_palette.setContext(Qt.ApplicationShortcut)
        sc_palette.activated.connect(self.palette.show_at_center)

        sc_bookmark = QShortcut(QKeySequence("Ctrl+D"), self)
        sc_bookmark.setContext(Qt.ApplicationShortcut)
        sc_bookmark.activated.connect(self.bookmark_current_page)

    def process_titan_command(self, cmd):
        """Logic for the Command Palette (Ctrl+Shift+P)."""
        if "ghost on" in cmd:
            self.ghost_handler.toggle(True)
            self.statusBar().showMessage("[TITAN] GHOST_MODE ACTIVATED")
        elif "ghost off" in cmd:
            self.ghost_handler.toggle(False)
            self.statusBar().showMessage("[TITAN] GHOST_MODE DEACTIVATED")
        elif "identity" in cmd or "rotate" in cmd:
            ua = self.scrambler.rotate_identity()
            # Note: UA rotation often requires a reload to apply effectively
            self.statusBar().showMessage(f"[TITAN] IDENTITY ROTATED: {ua[:30]}...")
        elif "forensics" in cmd or "audit" in cmd:
            self.show_forensics_report()
        elif "analyze" in cmd:
            self.trigger_ai_intelligence()
        else:
            self.statusBar().showMessage(f"[TITAN] UNKNOWN COMMAND: {cmd}")

    def trigger_ai_intelligence(self):
        """Analyze the current page with Advanced Gravity AI."""
        tab = self.tabs.currentWidget()
        if not tab: return
        
        tab.page().runJavaScript("document.body.innerText", self._on_ai_text_extracted)

    def _on_ai_text_extracted(self, text):
        if not text: return
        report = analyze_intel(text)
        self.ai_out.setHtml(f"""
            <div style="color: #FF6600; font-family: Consolas;">
                <h2 style="text-align: center;">GRAVITY INTEL REPORT</h2>
                <hr style="border-color: #333;">
                <p><b>POLARITY:</b> {report['metrics ']['polarity']}</p>
                <p><b>SUBJECTIVITY:</b> {report['metrics']['subjectivity']}</p>
                <p><b>EST. READ TIME:</b> {report['metrics']['reading_time_min']} min</p>
                <hr style="border-color: #333;">
                <h3 style="color: #fff;">RECON SUMMARY</h3>
                <p style="color: #bbb; line-height: 1.6;">{report['summary']}</p>
                <hr style="border-color: #333;">
                <h3 style="color: #fff;">ENTITIES DETECTED</h3>
                <ul style="color: #bbb;">
                    {''.join(f'<li>{o}</li>' for o in report['entities']['organizations'])}
                </ul>
                <p style="font-size: 10px; color: #444; margin-top: 20px;">TIMESTAMP: {report['timestamp']}</p>
            </div>
        """)
        self.ai_dock.show()

    def build_master_toolbar(self):
        self.deck = QToolBar("Master Control")
        self.deck.setMovable(False)
        self.addToolBar(self.deck)

        self.deck.addAction(" ◄ ", self._nav_back)
        self.deck.addAction(" ► ", self._nav_forward)
        self.deck.addAction(" ↻ ", self._nav_reload)

        self.omni_bar = QLineEdit()
        self.omni_bar.setPlaceholderText(
            "w/ Wiki | y/ YouTube | g/ GitHub | p/ Python | Or URL..."
        )
        self.omni_bar.returnPressed.connect(self.process_omni_request)
        self.deck.addWidget(self.omni_bar)

        self.deck.addAction("  🔊 VOICE  ", self.toggle_narrator)
        self.deck.addAction(
            "  🕹️ HUB  ",
            lambda: self.hub_dock.setVisible(not self.hub_dock.isVisible()),
        )
        self.deck.addAction(
            "  🧠 AI  ",
            lambda: self.ai_dock.setVisible(not self.ai_dock.isVisible()),
        )
        self.deck.addAction(
            " [ ⚙️ CFG ] ",
            lambda: self.settings_dock.setVisible(not self.settings_dock.isVisible()),
        )
        self.deck.addAction(
            " [ 📟 TERM ] ",
            lambda: self.terminal_dock.setVisible(not self.terminal_dock.isVisible()),
        )
        self.deck.addAction(
            " [ 📟 OVRW ] ",
            self.trigger_source_overview
        )
        self.deck.addAction(" [ + ] ", lambda: self.create_new_tab())

    def _nav_back(self):
        w = self.tabs.currentWidget()
        if w:
            w.back()

    def _nav_forward(self):
        w = self.tabs.currentWidget()
        if w:
            w.forward()

    def _nav_reload(self):
        w = self.tabs.currentWidget()
        if w:
            w.reload()

    def build_operator_hub(self):
        self.hub_dock = QDockWidget("🕹️ TITAN_OPERATOR_HUB", self)
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)

        self.hub_tabs = QTabWidget()
        self.hub_tabs.setTabPosition(QTabWidget.North)
        self.hub_stack = QStackedWidget()
        self.hub_tabs.currentChanged.connect(self.switch_hub_mode)

        # 🩺 AUDIT is the new Forensics view
        hub_names = ["🐍 CODE", "🧮 MATH", "🩺 AUDIT", "👁️ VIS", "📡 FEED", "🔖 BM", "📜 LOGS", "🔥 PULSE"]
        for name in hub_names:
            self.hub_tabs.addTab(QWidget(), name)  # Dummy tabs for switching

        # 0. CODE
        pg_code = QWidget()
        l1 = QVBoxLayout(pg_code) 
        self.cr_in = QTextEdit()
        self.cr_in.setPlaceholderText("# Write Python scripts here...\nprint('Titan Online')")
        btn_run = QPushButton("EXECUTE KERNEL")
        btn_run.clicked.connect(self.execute_code)
        l1.addWidget(self.cr_in)
        l1.addWidget(btn_run)
        self.hub_stack.addWidget(pg_code)

        # 1. MATH
        pg_math = QWidget()
        l2 = QVBoxLayout(pg_math)
        self.m_in = QLineEdit()
        self.m_in.setPlaceholderText("Equation...")
        self.m_in.returnPressed.connect(self.solve_algebra)
        self.m_out = QLabel("AWAITING...")
        self.m_out.setAlignment(Qt.AlignCenter)
        l2.addWidget(self.m_in)
        l2.addWidget(self.m_out)
        l2.addStretch()
        self.hub_stack.addWidget(pg_math)
        
        # 2. AUDIT (FORENSICS)
        pg_audit = QWidget()
        l_audit = QVBoxLayout(pg_audit)
        self.audit_log = QListWidget()
        self.audit_log.setStyleSheet("font-size: 11px; color: #00FF41;")
        self.bloat_label = QLabel("BLOAT_SCORE: --")
        self.bloat_label.setStyleSheet("font-size: 16px; font-weight: bold; color: #FF6600;")
        l_audit.addWidget(self.bloat_label)
        l_audit.addWidget(self.audit_log)
        self.hub_stack.addWidget(pg_audit)

        # 2. VISION
        pg_vis = QWidget()
        l3 = QVBoxLayout(pg_vis)
        btn_vis = QPushButton("LOAD_IMAGE_SCAN")
        btn_vis.clicked.connect(self.run_vision_scan)
        self.v_out = QTextBrowser()
        l3.addWidget(btn_vis)
        l3.addWidget(self.v_out)
        self.hub_stack.addWidget(pg_vis)

        # 3. FEED
        pg_feed = QWidget()
        l4 = QVBoxLayout(pg_feed)
        self.feed_out = QTextBrowser()
        self.feed_out.setOpenExternalLinks(False)
        self.feed_out.anchorClicked.connect(
            lambda url: self.create_new_tab(url.toString())
        )
        btn_rf = QPushButton("REFRESH INTEL")
        btn_rf.clicked.connect(self.refresh_feed)
        l4.addWidget(btn_rf)
        l4.addWidget(self.feed_out)
        self.hub_stack.addWidget(pg_feed)

        # 4. BOOKMARKS
        pg_bm = QWidget()
        l5 = QVBoxLayout(pg_bm)
        btn_add_bm = QPushButton("🔖 BOOKMARK THIS PAGE")
        btn_add_bm.clicked.connect(self.bookmark_current_page)
        self.bm_list = QListWidget()
        self.bm_list.itemDoubleClicked.connect(self._open_bookmark)
        l5.addWidget(btn_add_bm)
        l5.addWidget(self.bm_list)
        self.hub_stack.addWidget(pg_bm)

        # 5. LOGS
        pg_logs = QWidget()
        l6 = QVBoxLayout(pg_logs)
        self.log_list = QListWidget()
        self.log_list.itemDoubleClicked.connect(
            lambda i: self.create_new_tab(i.text())
        )
        l6.addWidget(self.log_list)
        self.hub_stack.addWidget(pg_logs)

        # 6. PULSE
        pg_pulse = QWidget()
        l7 = QVBoxLayout(pg_pulse)
        pl = QLabel("TOP 5 NODES FREQUENCY")
        pl.setStyleSheet(f"font-weight: bold; color: {self.theme_hex};")
        self.pulse_list = QListWidget()
        self.pulse_list.itemDoubleClicked.connect(
            lambda i: self.create_new_tab(i.text().split(" (")[0])
        )
        l7.addWidget(pl)
        l7.addWidget(self.pulse_list)
        self.hub_stack.addWidget(pg_pulse)

        layout.addWidget(self.hub_tabs)
        layout.addWidget(self.hub_stack)
        self.hub_dock.setWidget(container)
        self.addDockWidget(Qt.RightDockWidgetArea, self.hub_dock)
        self.hub_dock.hide()

        # Render bookmarks on startup
        self.render_bookmarks()

    def build_terminal_dock(self):
        self.terminal_dock = QDockWidget("📟 AUDIT_TERMINAL", self)
        self.terminal_out = QTextBrowser()
        self.terminal_out.setStyleSheet(
            "background: #050505; color: #00FF41; font-family: Consolas; font-size: 14px;"
        )
        self.terminal_dock.setWidget(self.terminal_out)
        self.addDockWidget(Qt.BottomDockWidgetArea, self.terminal_dock)
        self.terminal_dock.hide()
        # Hide terminal toggle button if not Owner
        if not getattr(self, "is_owner", False):
            # The toolbar action is added after this call — handled in build_master_toolbar
            pass

    def build_ai_dock(self):
        self.ai_dock = QDockWidget("🧠 BLOXCY_AI CORE", self)
        container = QWidget()
        ai_layout = QVBoxLayout(container)

        # AI Input
        self.ai_in = QLineEdit()
        self.ai_in.setPlaceholderText("Query Bloxcy_ai...")
        self.ai_in.returnPressed.connect(self.manual_ai_query)

        # AI Output
        self.ai_out = QTextBrowser()
        self.ai_out.setOpenExternalLinks(False)
        self.ai_out.anchorClicked.connect(
            lambda url: self.create_new_tab(url.toString())
        )

        # TinyLLama Status & Download Extension
        status_layout = QHBoxLayout()
        self.ai_status_label = QLabel("LLM_NODE: OFFLINE")
        self.ai_status_label.setStyleSheet("color: #555; font-size: 11px; font-weight: bold;")
        
        self.download_tiny_btn = QPushButton("DOWNLOAD TINYLLAMA")
        self.download_tiny_btn.setStyleSheet(f"background: transparent; color: {self.theme_hex}; border: 1px solid {self.theme_hex}; font-size: 10px; padding: 5px;")
        self.download_tiny_btn.setToolTip("Ollama or TinyLLama model missing. In this browser only: click to download.")
        self.download_tiny_btn.clicked.connect(lambda: self.create_new_tab("https://ollama.com/library/tinyllama"))
        self.download_tiny_btn.hide() # Hidden by default
        
        status_layout.addWidget(self.ai_status_label)
        status_layout.addStretch()
        status_layout.addWidget(self.download_tiny_btn)

        ai_layout.addWidget(self.ai_in)
        ai_layout.addLayout(status_layout)
        ai_layout.addWidget(self.ai_out)
        self.ai_dock.setWidget(container)
        self.addDockWidget(Qt.LeftDockWidgetArea, self.ai_dock)
        self.ai_dock.hide()

    def build_settings_dock(self):
        self.settings_dock = QDockWidget("⚙️ TITAN_REGISTRY", self)
        container = QWidget()
        settings_layout = QVBoxLayout(container)

        self.safe_cb = QCheckBox("Force SafeSearch")
        self.safe_cb.setChecked(self.manager.settings.get("safe_search", True))
        self.safe_cb.toggled.connect(lambda v: self.update_setting("safe_search", v))

        self.stealth_cb = QCheckBox("Ghost Mode (No Logs)")
        self.stealth_cb.setChecked(self.manager.settings.get("stealth_mode", False))
        self.stealth_cb.toggled.connect(self.ghost_handler.toggle)
        self.stealth_cb.toggled.connect(lambda v: self.update_setting("stealth_mode", v))

        self.theme_btn = QPushButton(
            f"THEME (CUSTOM): {self.manager.settings.get('theme_hex', '#FF6600')}"
        )
        self.theme_btn.clicked.connect(self.choose_theme_color)

        save_btn = QPushButton("COMMIT REGISTRY")
        save_btn.clicked.connect(self.manager.save_settings)
        save_btn.setStyleSheet(
            f"background: {self.theme_hex}; color: #000; margin-top: 5px;"
        )

        settings_layout.addWidget(self.safe_cb)
        settings_layout.addWidget(self.stealth_cb)
        settings_layout.addWidget(self.theme_btn)
        settings_layout.addWidget(save_btn)
        settings_layout.addStretch()
        self.settings_dock.setWidget(container)
        self.addDockWidget(Qt.LeftDockWidgetArea, self.settings_dock)
        self.settings_dock.hide()

    def build_overview_dock(self):
        """A specialized intelligence dock for source code analysis."""
        self.overview_dock = QDockWidget("📟 TITAN_SOURCE_OVERVIEW", self)
        self.overview_out = QTextBrowser()
        self.overview_out.setStyleSheet(
            "background: #050505; color: #E0E0E0; font-family: 'Consolas', monospace; font-size: 13px;"
        )
        self.overview_dock.setWidget(self.overview_out)
        self.addDockWidget(Qt.RightDockWidgetArea, self.overview_dock)
        self.overview_dock.hide()

    def trigger_source_overview(self):
        """Dispatches an asynchronous worker to analyze the browser OS kernel."""
        self.overview_dock.show()
        self.overview_out.setHtml(
            "<b style='color:#FF6600;'>[✦] Curious about what you are doing..</b><br>"
            "<span style='color:#555;'>I'll summarise the page for you!</span>"
        )
        
        self.ov_worker = SourceIntelWorker(os.path.abspath(__file__))
        self.ov_worker.intel_ready.connect(self.display_source_overview)
        self.ov_worker.error_occurred.connect(
            lambda err: self.overview_out.setHtml(f"<b style='color:red;'>OLLAMA_TIMEOUT: {err}</b>")
        )
        self._track_thread(self.ov_worker)
        self.ov_worker.start()

    def display_source_overview(self, ans):
        """Renders the AI-generated architectural report."""
        self.overview_out.setHtml(
            f"<h3 style='color:#FF6600;'>TITAN_KERNEL_INTELLIGENCE</h3>"
            f"<hr style='border-color:#333;'>"
            f"<div style='color:#ccc; line-height:1.6;'>{ans}</div>"
        )

    # --- TITAN EYES & EVENT FILTERS ---
    def eventFilter(self, source, event):
        if source == self.tabs.tabBar() and event.type() == QEvent.MouseMove:
            tab_index = self.tabs.tabBar().tabAt(event.pos())
            if tab_index in self.tab_previews:
                QToolTip.showText(event.globalPos(), "", self.tabs)
                self.show_titan_eye(tab_index)
        return super().eventFilter(source, event)

    def update_tab_preview(self, index):
        if index != -1 and self.tabs.count() > 0:
            for i in range(self.tabs.count()):
                if i != index:
                    try:
                        if w and not w.isWidgetType(): # Basic sanity check
                            continue
                        px = w.grab().scaled(
                            250, 180, Qt.KeepAspectRatio, Qt.SmoothTransformation
                        )
                        self.tab_previews[i] = px
                    except (RuntimeError, Exception):
                        pass

    def show_titan_eye(self, index):
        if hasattr(self, "preview_popup") and self.preview_popup.isVisible():
            self.preview_popup.hide()
        if index in self.tab_previews:
            self.preview_popup = QLabel(
                self, flags=Qt.ToolTip | Qt.FramelessWindowHint
            )
            self.preview_popup.setPixmap(self.tab_previews[index])
            pos = self.tabs.tabBar().tabRect(index).topLeft()
            g_pos = self.tabs.tabBar().mapToGlobal(pos)
            self.preview_popup.move(g_pos.x() + 10, g_pos.y() + 30)
            self.preview_popup.show()
            QTimer.singleShot(2000, self.preview_popup.hide)

    # --- LOGIC & SYSTEM METHODS ---
    def log_to_terminal(self, msg, is_html=False):
        time_str = datetime.datetime.now().strftime("%H:%M:%S")
        self.terminal_out.append(f"[{time_str}] {msg}")
        if not is_html:
            # Only write plain-text messages to the log file
            self.manager.log_event(msg)

    def _on_forensics_event(self, entry):
        """Callback for live network interception events."""
        status = "[BLOCKED]" if entry['blocked'] else "[CLEAR]"
        line = f"[{entry['timestamp']}] {status} {entry['category']} -> {entry['url'][:80]}..."
        self.audit_log.addItem(line)
        self.audit_log.scrollToBottom()
        
        # Update bloat score display
        score = self.interceptor.get_bloat_score()
        self.bloat_label.setText(f"BLOAT_SCORE: {score}%")

    def show_forensics_report(self):
        """Forces the Hub to show the Audit tab."""
        self.hub_tabs.setCurrentIndex(2)
        self.hub_dock.show()

    def toggle_narrator(self):
        self.narrator_on = not self.narrator_on
        self.log_to_terminal(
            f"NARRATOR: {'ONLINE' if self.narrator_on else 'OFFLINE'}"
        )

        if self.narrator_on:
            current_view = self.tabs.currentWidget()
            if current_view and current_view.page().hasSelection():
                selected_text = current_view.page().selectedText()
                self.read_aloud(selected_text)
            else:
                self.read_aloud(
                    "Titan Narrator activated. Please highlight text to read."
                )

    def read_aloud(self, text):
        if self.narrator_on:
            QTimer.singleShot(1, lambda: self.speech_engine.say(text))
            QTimer.singleShot(2, lambda: self.speech_engine.runAndWait())

    def execute_code(self, code_str=None):
        if not self.is_owner:
            self.log_to_terminal("[ ACCESS DENIED ] TITAN SUITE: Python Executor requires Owner authentication.")
            if not self.terminal_dock.isVisible():
                self.terminal_dock.show()
            return
        code = code_str or self.cr_in.toPlainText()
        self.log_to_terminal("--- EXECUTING SCRIPT ---")
        if not self.terminal_dock.isVisible():
            self.terminal_dock.show()

        # Sandboxed globals — only expose safe builtins
        safe_globals = {
            "__builtins__": {
                "print": print, "range": range, "len": len, "int": int,
                "float": float, "str": str, "list": list, "dict": dict,
                "tuple": tuple, "set": set, "bool": bool, "abs": abs,
                "max": max, "min": min, "sum": sum, "sorted": sorted,
                "enumerate": enumerate, "zip": zip, "map": map,
                "filter": filter, "type": type, "isinstance": isinstance,
                "round": round, "pow": pow, "hex": hex, "bin": bin,
            },
            "math": math,
            "requests": requests,
        }
        with stdoutIO() as s:
            try:
                exec(code, safe_globals)
            except Exception as e:
                print(f"CRITICAL ERROR: {e}")
        for line in s.getvalue().splitlines():
            if line.strip():
                self.log_to_terminal(f"> {line}")

    def solve_algebra(self):
        if not self.is_owner:
            self.m_out.setText("[ ACCESS DENIED ]")
            return
        expr = self.m_in.text().strip().replace("x", "*")
        # Only allow safe math characters
        if re.match(r'^[\d\s\+\-\*/\.\(\)%]+$', expr):
            try:
                result = eval(expr, {"__builtins__": {}}, {})
                self.m_out.setText(f"RES: {result}")
            except Exception:
                self.m_out.setText("SYNTAX_ERR")
        else:
            self.m_out.setText("INVALID_INPUT")

    def run_vision_scan(self):
        file, _ = QFileDialog.getOpenFileName(
            self, "Select Image", "", "Images (*.png *.jpg *.jpeg)"
        )
        if file:
            self.v_out.setText("SCANNING...")
            self.v_thread = VisionCore(file)
            self._track_thread(self.v_thread)
            self.v_thread.vision_ready.connect(lambda txt: self.v_out.setText(txt))
            self.v_thread.start()

    def manual_ai_query(self):
        q = self.ai_in.text().strip()
        if not q:
            return
        
        self.ai_out.setHtml(
            f"<b style='color:{self.theme_hex};'>CONNECTING_TO_TITAN_NODE: {q}</b>"
        )
        
        if check_ollama_status():
            # Use TinyLLama for the answer
            ans = get_tinyllama_answer(q)
            self.ai_out.setHtml(
                f"<h3 style='color:{self.theme_hex};'>TINYLLAMA INTEL: {q.upper()}</h3>"
                f"<p style='color:#ccc; line-height: 1.5;'>{ans}</p>"
            )
            self.read_aloud(ans[:200] + "...")
        else:
            # Fallback to Wikipedia logic
            try:
                s = wikipedia.summary(q, sentences=4)
                self.ai_out.setHtml(
                    f"<h3 style='color:{self.theme_hex};'>{q.upper()} (WIKI_FALLBACK)</h3>"
                    f"<p style='color:#ccc;'>{s}</p>"
                )
                self.read_aloud(s)
            except Exception:
                self.ai_out.setHtml("<b style='color:red;'>NODE_MISSING (Ollama Offline)</b>")

    def update_ai_status_ui(self, is_online):
        """Updates the AI dock status based on the background monitor result."""
        if is_online:
            self.ai_status_label.setText("LLM_NODE: ONLINE")
            self.ai_status_label.setStyleSheet("color: #00FF41; font-size: 11px; font-weight: bold;")
            self.download_tiny_btn.hide()
        else:
            self.ai_status_label.setText("LLM_NODE: OFFLINE")
            self.ai_status_label.setStyleSheet("color: #FF0000; font-size: 11px; font-weight: bold;")
            self.download_tiny_btn.show()

    # --- BOOKMARKS ---
    def bookmark_current_page(self):
        w = self.tabs.currentWidget()
        if not w:
            return
        url = w.url().toString()
        title = w.page().title() or url
        if url and url.startswith("http"):
            self.manager.add_bookmark(title, url)
            self.log_to_terminal(f"BOOKMARKED: {title[:30]}")
            self.render_bookmarks()

    def render_bookmarks(self):
        if not hasattr(self, "bm_list"):
            return
        self.bm_list.clear()
        for bm in self.manager.bookmarks:
            self.bm_list.addItem(f"{bm.get('title', 'Untitled')}  —  {bm.get('url', '')}")

    def _open_bookmark(self, item):
        text = item.text()
        # Extract URL after the " — " separator
        parts = text.split("  —  ", 1)
        if len(parts) == 2:
            self.create_new_tab(parts[1].strip())

    # --- SESSION RECOVERY & DOM HANDLING ---
    def save_current_session(self):
        urls = []
        for i in range(self.tabs.count()):
            w = self.tabs.widget(i)
            if w:
                u = w.url().toString()
                if u:
                    urls.append(u)
        self.manager.save_recovery(urls)

    def check_session_recovery(self):
        if os.path.exists(RECOVERY_PATH) and not self.manager.settings.get("stealth_mode"):
            try:
                with open(RECOVERY_PATH, "r") as f:
                    urls = json.load(f)
                if urls:
                    reply = QMessageBox.question(
                        self,
                        "Titan Blackbox",
                        "Previous session detected. Restore nodes?",
                        QMessageBox.Yes | QMessageBox.No,
                        QMessageBox.Yes,
                    )
                    if reply == QMessageBox.Yes:
                        for u in urls:
                            if u and not u.startswith("data:"):
                                self.create_new_tab(u)
                        return
            except Exception:
                pass
        self.create_new_tab()  # Load default if no recovery

    def create_new_tab(self, qurl=None):
        browser = QWebEngineView()
        browser.setPage(SecureGatePage(browser, self.manager))
        browser.setContextMenuPolicy(Qt.CustomContextMenu)
        browser.customContextMenuRequested.connect(
            lambda pos, b=browser: self.show_context_menu(pos, b)
        )

        if qurl:
            browser.load(QUrl(qurl))
        else:
            browser.setHtml(generate_home_html(self.theme_hex))

        browser.urlChanged.connect(
            lambda q, b=browser: self.audit_navigation(q, b)
        )
        browser.titleChanged.connect(
            lambda t, b=browser: self.update_tab_title(b, t)
        )
        browser.loadFinished.connect(
            lambda _, b=browser: self.inject_wikipedia_dom(b)
        )
        browser.page().fullScreenRequested.connect(self.handle_fullscreen_request)

        idx = self.tabs.addTab(browser, "NODE_INIT")
        self.tab_last_seen[idx] = time.time()
        self.tabs.setCurrentIndex(idx)

    def close_session_tab(self, i):
        if self.tabs.count() > 1:
            w = self.tabs.widget(i)
            if w:
                url = w.url().toString()
                if url and not url.startswith("data:"):
                    self.closed_tab_stack.append(url)
            self.tabs.removeTab(i)

    def restore_last_tab(self):
        if self.closed_tab_stack:
            last = self.closed_tab_stack.pop()
            self.create_new_tab(last)
            self.log_to_terminal(f"RESTORED: {last[:40]}")

    def handle_fullscreen_request(self, request):
        """Displays a manual permission dialog for any full-screen attempts."""
        from PySide6.QtWidgets import QMessageBox
        
        reply = QMessageBox.question(
            self, "TITAN_SECURITY: Full Screen Request",
            "This browser tried to full screen the browser, do you want it?",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            request.accept()
            self.log_to_terminal(f"FULL_SCREEN_GRANTED: {request.origin().toString()}")
        else:
            request.reject()
            self.log_to_terminal(f"FULL_SCREEN_DENIED: {request.origin().toString()}")

    def update_tab_activity(self, index):
        """Timestamp the access to manage hibernation threshold."""
        if index != -1:
            self.tab_last_seen[index] = time.time()
            # If the node was hibernated, wake it up immediately
            if index in self.hibernated_urls:
                self.restore_hibernated_tab(index)

    def hibernate_inactive_tabs(self):
        """Unloads background tabs after 5 minutes of silence to reclaim RAM."""
        now = time.time()
        threshold = 300 # 5 minutes
        
        current_idx = self.tabs.currentIndex()
        for i in range(self.tabs.count()):
            if i == current_idx: continue
            
            last_seen = self.tab_last_seen.get(i, 0)
            if (now - last_seen) > threshold and i not in self.hibernated_urls:
                browser = self.tabs.widget(i)
                if isinstance(browser, QWebEngineView):
                    url = browser.url().toString()
                    if url and not url.startswith("data:"):
                        self.hibernated_urls[i] = url
                        # Replace the heavy process with a static sleep screen
                        sleep_html = f"""
                        <body style="background:#050505; color:{self.theme_hex}; font-family:sans-serif; text-align:center; padding-top:20%;">
                            <h2>[TITAN_NODE_HIBERNATED]</h2>
                            <p style="color:#555;">This node has been suspended to optimize system performance.</p>
                            <p style="color:#222; font-size:10px;">URL: {url}</p>
                        </body>"""
                        browser.setHtml(sleep_html)
                        self.log_to_terminal(f"HIBERNATED_NODE: {i} (RAM_RECLAIMED)")

    def restore_hibernated_tab(self, index):
        """Re-activates a suspended background node."""
        if index in self.hibernated_urls:
            url = self.hibernated_urls.pop(index)
            browser = self.tabs.widget(index)
            if isinstance(browser, QWebEngineView):
                browser.load(QUrl(url))
                self.log_to_terminal(f"WAKING_NODE: {index}")

    def show_context_menu(self, pos, browser):
        menu = QMenu(self)
        menu.setStyleSheet(
            f"QMenu {{ background: #111; color: {self.theme_hex}; font-family: Consolas; }}"
        )
        sel = browser.page().selectedText()
        if sel:
            menu.addAction(f"AI Inspect: '{sel[:15]}...'").triggered.connect(
                lambda: self.search_omni_text(sel)
            )
            menu.addAction("Execute Python Snippet").triggered.connect(
                lambda: self.execute_code(sel)
            )
        menu.addAction("Copy").triggered.connect(
            lambda: browser.page().triggerAction(QWebEnginePage.Copy)
        )
        menu.addAction("🔖 Bookmark This Page").triggered.connect(
            self.bookmark_current_page
        )
        menu.exec_(browser.mapToGlobal(pos))

    def search_omni_text(self, text):
        self.ai_dock.show()
        self.ai_in.setText(text)
        self.manual_ai_query()

    def update_tab_title(self, browser, title):
        idx = self.tabs.indexOf(browser)
        if idx != -1:
            display = (title[:15] + "..") if len(title) > 15 else title
            self.tabs.setTabText(idx, display)

        if browser and not browser.parent(): # Object might be in destruction
            return
            
        target = qurl.toString()
        if any(w in target.lower() for w in SECURITY_BLACKLIST):
            try:
                browser.setHtml(
                    "<body style='background:#000;color:red;'><h1>SHIELD_ACTIVATED</h1></body>"
                )
            except Exception:
                pass
                
        if browser == self.tabs.currentWidget() and hasattr(self, "omni_bar"):
            self.omni_bar.setText(target)
        if target.startswith("http") and not self.manager.settings.get("stealth_mode"):
            if target in self.manager.history:
                self.manager.history.remove(target)
            self.manager.history.insert(0, target)
            self.manager.save_history(self.manager.history)
            if self.hub_stack.currentIndex() == 5:
                self.render_history_logs()
            if self.hub_stack.currentIndex() == 6:
                self.render_pulse()

    def inject_wikipedia_dom(self, browser):
        url = browser.url().toString()
        if "google.com/search" in url:
            match = re.search(r'[?&]q=([^&]+)', url)
            if match:
                q = match.group(1).replace("+", " ").replace("%20", " ")
                self.intel_thread = IntelScraper(q)
                self._track_thread(self.intel_thread)
                self.intel_thread.intel_ready.connect(
                    lambda t, b, _q: self.inject_html(browser, t, b)
                )
                self.intel_thread.start()

    def inject_html(self, browser, title, body):
        escaped_body = body.replace("`", "\\`").replace("$", "\\$")
        escaped_title = title.replace("`", "\\`").replace("$", "\\$")
        html = (
            f"<div style='background:#0a0a0a; border:2px solid {self.theme_hex}; "
            f"padding:25px; font-family:Consolas;'>"
            f"<b style='color:{self.theme_hex};'>[✦] {escaped_title}</b><br>"
            f"<span style='color:#ccc;'>{escaped_body}</span></div>"
        )
        js = (
            f"if(!document.getElementById('bx-in'))"
            f"{{var b=document.createElement('div');b.id='bx-in';"
            f"b.innerHTML=`{html}`;"
            f"var t=document.getElementById('search')||document.body;"
            f"t.insertBefore(b,t.firstChild);}}"
        )
        browser.page().runJavaScript(js)

    # --- OMNI-SWITCH & FEED PIPELINE ---
    def process_omni_request(self):
        raw_cmd = self.omni_bar.text().strip()
        if not raw_cmd:
            return
        self.log_to_terminal(f"OMNI_RECEIVE: {raw_cmd}")

        url = None
        if raw_cmd.startswith("w/ "):
            url = f"https://en.wikipedia.org/wiki/{raw_cmd[3:].strip().replace(' ', '_')}"
        elif raw_cmd.startswith("y/ "):
            url = f"https://www.youtube.com/results?search_query={raw_cmd[3:].strip().replace(' ', '+')}"
        elif raw_cmd.startswith("g/ "):
            url = f"https://github.com/search?q={raw_cmd[3:].strip()}"
        elif raw_cmd.startswith("p/ "):
            url = f"https://docs.python.org/3/search.html?q={raw_cmd[3:].strip()}"
        elif raw_cmd.lower() == "bloxcy invert":
            self.inverted = not self.inverted
            self.log_to_terminal(f"VISUAL_CORE: INVERSION_STATE = {self.inverted}")
            # Refresh current tab if it's the home page
            w = self.tabs.currentWidget()
            if w and w.url().toString().startswith("data:text/html"):
                w.setHtml(generate_home_html(self.theme_hex, self.inverted))
            return
        else:
            if "." in raw_cmd and " " not in raw_cmd:
                url = raw_cmd if raw_cmd.startswith("http") else f"https://{raw_cmd}"
            else:
                self.manager.save_interests(raw_cmd)
                self.refresh_feed()
                if not self.terminal_dock.isVisible():
                    self.terminal_dock.show()
                self.g_scraper = GlobalScraper(raw_cmd)
                self._track_thread(self.g_scraper)
                self.g_scraper.results_ready.connect(self.display_scraped_results)
                self.g_scraper.start()
                url = f"https://www.google.com/search?q={raw_cmd}"

        if url:
            w = self.tabs.currentWidget()
            if w:
                w.load(QUrl(url))

    def display_scraped_results(self, results):
        self.log_to_terminal(
            f"<b><span style='color: {self.theme_hex};'>===== [ GLOBAL INTEL ] =====</span></b>",
            True,
        )
        for idx, res in enumerate(results, 1):
            if res.get("title") == "ERROR":
                break
            self.log_to_terminal(
                f"<span style='color: #fff;'><b>[{idx}] {res['title']}</b></span><br>"
                f"<span style='color: #aaa;'>{res['info'][:100]}...</span>",
                True,
            )

    # --- HUD & DATA RENDERING ---
    def switch_hub_mode(self, index):
        self.hub_stack.setCurrentIndex(index)
        if index == 4:
            self.render_bookmarks()
        elif index == 5:
            self.render_history_logs()
        elif index == 6:
            self.render_pulse()

    def refresh_feed(self):
        self.log_to_terminal("PINGING GLOBAL RSS NODES...")
        self.feed_thread = FeedHunter(self.manager.interests)
        self._track_thread(self.feed_thread)
        self.feed_thread.feed_ready.connect(self.populate_feed_ui)
        self.feed_thread.start()

    def populate_feed_ui(self, results):
        html = ""
        for res in results:
            html += (
                f"<div style='margin-bottom:15px; background:#111; padding:10px;'>"
                f"<b style='color:#00FF41;'>[{res['topic']}]</b><br>"
                f"<span style='color:#fff;'>{res['title']}</span><br>"
                f"<a href='{res['url']}' style='color:{self.theme_hex};'>[ENGAGE]</a></div>"
            )
        self.feed_out.setHtml(html)

    def render_history_logs(self):
        self.log_list.clear()
        for entry in self.manager.history:
            self.log_list.addItem(entry)

    def render_pulse(self):
        self.pulse_list.clear()
        for url, count in Counter(self.manager.history).most_common(5):
            self.pulse_list.addItem(f"{url} ({count}x)")

    def apply_privacy_profile(self, is_stealth):
        prof = QWebEngineProfile.defaultProfile()
        if is_stealth:
            prof.setPersistentCookiesPolicy(QWebEngineProfile.NoPersistentCookies)
            prof.setHttpCacheType(QWebEngineProfile.NoCache)
        else:
            prof.setPersistentCookiesPolicy(QWebEngineProfile.AllowPersistentCookies)
            prof.setHttpCacheType(QWebEngineProfile.DiskHttpCache)

    def update_setting(self, key, value):
        self.manager.settings[key] = value
        if key == "stealth_mode":
            self.apply_privacy_profile(value)

    def choose_theme_color(self):
        current_color = QColor(self.theme_hex)
        color = QColorDialog.getColor(current_color, self, "Select Theme Color", QColorDialog.ShowAlphaChannel)
        if color.isValid():
            hex_val = color.name().upper()
            self.manager.settings["theme_name"] = "Custom"
            self.manager.settings["theme_hex"] = hex_val
            self.theme_hex = hex_val
            self.theme_btn.setText(f"THEME (CUSTOM): {hex_val}")
            self.setStyleSheet(generate_css(self.theme_hex))
            self.statusBar().setStyleSheet(
                f"background: #000; color: {self.theme_hex}; "
                f"font-family: Consolas; font-weight: bold; padding: 5px;"
            )


# =============================================================================
# 7. SECURE ACCESS GATEWAY
# =============================================================================
class BloxcyGate(QWidget):
    def __init__(self):
        super().__init__()
        self.manager = BloxcyDataManager()
        self.setWindowTitle("TITAN ACCESS GATEWAY")
        self.setFixedSize(500, 600)
        self.setStyleSheet(generate_css("#FF6600"))

        layout = QVBoxLayout(self)
        title = QLabel("BLOXCY")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet(
            "font-size: 80px; font-weight: 900; color: #FF6600; margin-bottom: 20px;"
        )
        self.id_f = QLineEdit()
        self.id_f.setPlaceholderText("OPERATOR_ID")
        self.key_f = QLineEdit()
        self.key_f.setPlaceholderText("SECURITY_KEY")
        self.key_f.setEchoMode(QLineEdit.Password)

        auth = QPushButton("AUTHORIZE TITAN OS")
        auth.clicked.connect(self.authenticate)
        enrl = QPushButton("ENROLL_NEW_OPERATOR")
        enrl.clicked.connect(self.enroll)

        layout.addWidget(title)
        layout.addWidget(self.id_f)
        layout.addWidget(self.key_f)
        layout.addWidget(auth)
        layout.addWidget(enrl)

        # Set initial focus for accessibility
        self.id_f.setFocus()

    def authenticate(self):
        uid = self.id_f.text()
        psw = self.key_f.text()
        if uid in self.manager.registry and self.manager.registry[uid]["key"] == psw:
            self.boot(uid)
        else:
            QMessageBox.critical(self, "DENIED", "AUTHENTICATION BREACH DETECTED.")

    def enroll(self):
        uid = self.id_f.text()
        psw = self.key_f.text()
        if uid and psw:
            self.manager.registry[uid] = {"key": psw, "role": "operator"}
            self.manager.save_registry(self.manager.registry)
            self.boot(uid)

    def boot(self, user):
        # Create a persistent reference to prevent garbage collection
        global titan_instance
        self.core = BloxcyTitan(user)
        titan_instance = self.core
        self.core.showMaximized()
        self.close()


# =============================================================================
# 8. ENTRY POINT
# =============================================================================
if __name__ == "__main__":
    # Aggressive Hardware Optimization for non-GPU systems
    os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = (
        "--disable-gpu --disable-software-rasterizer "
        "--disable-gpu-compositing --num-raster-threads=4 "
        "--enable-zero-copy --ignore-gpu-blocklist"
    )
    app = QApplication(sys.argv)
    app.setStyle("Fusion")

    # Launch the login gate (or go straight to Titan for dev)
    gate = BloxcyGate()
    gate.show()

    sys.exit(app.exec())