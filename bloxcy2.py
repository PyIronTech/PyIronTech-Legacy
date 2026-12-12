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
import wikipedia
from collections import Counter

import psutil
import pyttsx3

# Web Scraping
from bs4 import BeautifulSoup

# PySide6 GUI Framework
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QTabWidget, QToolBar, QLineEdit, QTextEdit,
    QTextBrowser, QPushButton, QVBoxLayout, QHBoxLayout, QWidget, QDockWidget,
    QLabel, QListWidget, QMessageBox, QFileDialog, QCheckBox, QMenu,
    QStackedWidget, QToolTip, QColorDialog
)
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWebEngineCore import (
    QWebEngineProfile, QWebEnginePage, QWebEngineUrlRequestInterceptor,
    QWebEngineScript
)
from PySide6.QtCore import Qt, QTimer, QEvent, QThread, Signal, QUrl
from PySide6.QtGui import (
    QIcon, QFont, QColor, QPalette, QKeySequence, QPixmap, QAction,
    QShortcut, QGuiApplication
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
        if os.path.exists(CONFIG_PATH):
            try:
                with open(CONFIG_PATH, "r") as f:
                    return {**default_config, **json.load(f)}
            except Exception:
                pass
        return default_config

    def save_settings(self):
        with open(CONFIG_PATH, "w") as f:
            json.dump(self.settings, f, indent=4)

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


# =============================================================================
# 4. SECURE NETWORK INTERCEPTOR
# =============================================================================
class BloxcyInterceptor(QWebEngineUrlRequestInterceptor):
    """Ad and tracker blocker — blocks known ad-serving domains."""

    def __init__(self, manager):
        super().__init__()
        self.manager = manager

    AD_DOMAINS = [
        "doubleclick.net",
        "googleadservices.com",
        "adnxs.com",
        "pagead2.googlesyndication.com",
        "facebook.com/tr",
        "connect.facebook.net",
        "analytics.google.com",
        "google-analytics.com",
        "scorecardresearch.com",
        "quantserve.com",
        "outbrain.com",
        "taboola.com",
        "criteo.com",
        "adsrvr.org",
        "hotjar.com",
        "googletagmanager.com",
        "segment.com"
    ]

    def interceptRequest(self, info):
        url = info.requestUrl().toString()
        
        # Inject DNT Header
        if self.manager.settings.get("stealth_mode"):
            info.setHttpHeader(b"DNT", b"1")
            info.setHttpHeader(b"Sec-GPC", b"1")

        for ad in self.AD_DOMAINS:
            if ad in url:
                print(f"🚫 BLOCKED: {url}")
                info.block(True)
                return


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
# 5. UI STYLESHEETS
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
            border-radius: 6px; padding: 10px; color: {theme_hex};
            font-weight: bold; font-family: 'Consolas';
        }}
        QTextBrowser, QListWidget {{
            background-color: #0c0c0c; border: 1px solid #222;
            border-radius: 4px; padding: 12px; color: #bbb;
            line-height: 1.6;
        }}
        QPushButton {{
            background-color: {theme_hex}; color: #000;
            font-weight: 900; border: none; border-radius: 4px;
            padding: 8px 15px;
        }}
        QPushButton:hover {{
            background-color: #ffffff; color: #000;
        }}
        QTabBar::tab {{
            background: #151515; color: #666;
            padding: 10px 20px; border: 1px solid #222;
            border-bottom: none;
        }}
        QTabBar::tab:selected {{
            background: {theme_hex}; color: #000; font-weight: bold;
        }}
        QDockWidget::title {{
            background: #111; padding: 8px; color: {theme_hex};
            text-align: center; font-size: 12px; font-weight: bold;
        }}
    """


def generate_home_html(theme_hex):
    return f"""
    <!DOCTYPE html><html><head><style>
        body {{
            background: #000; color: {theme_hex};
            font-family: 'Consolas', monospace;
            display: flex; flex-direction: column;
            justify-content: center; align-items: center;
            height: 100vh; margin: 0; overflow: hidden;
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
    def __init__(self, user_id="OPERATOR"):
        super().__init__()
        self.user_id = user_id
        self.manager = BloxcyDataManager()
        self.theme_hex = self.manager.settings.get("theme_hex", "#FF6600")

        self.setWindowTitle(f"BLOXCY TITAN | OPERATOR: {self.user_id} | BUILD: {VERSION}")
        self.resize(1800, 1000)
        self.setStyleSheet(generate_css(self.theme_hex))

        # Install the ad/tracker interceptor on the default profile
        self.interceptor = BloxcyInterceptor(self.manager)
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

    def _track_thread(self, thread):
        if not hasattr(self, "_active_threads"):
            self._active_threads = []
        self._active_threads.append(thread)
        self._active_threads = [t for t in self._active_threads if t.isRunning()]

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

        sc_bookmark = QShortcut(QKeySequence("Ctrl+D"), self)
        sc_bookmark.setContext(Qt.ApplicationShortcut)
        sc_bookmark.activated.connect(self.bookmark_current_page)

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

        hub_names = ["🐍 CODE", "🧮 MATH", "👁️ VIS", "📡 FEED", "🔖 BM", "📜 LOGS", "🔥 PULSE"]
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

    def build_ai_dock(self):
        self.ai_dock = QDockWidget("🧠 BLOXCY_AI CORE", self)
        container = QWidget()
        ai_layout = QVBoxLayout(container)
        self.ai_in = QLineEdit()
        self.ai_in.setPlaceholderText("Query Bloxcy_ai...")
        self.ai_in.returnPressed.connect(self.manual_ai_query)
        self.ai_out = QTextBrowser()
        self.ai_out.setOpenExternalLinks(False)
        self.ai_out.anchorClicked.connect(
            lambda url: self.create_new_tab(url.toString())
        )
        ai_layout.addWidget(self.ai_in)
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
                        w = self.tabs.widget(i)
                        px = w.grab().scaled(
                            250, 180, Qt.KeepAspectRatio, Qt.SmoothTransformation
                        )
                        self.tab_previews[i] = px
                    except Exception:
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
            f"<b style='color:{self.theme_hex};'>SCANNING: {q}</b>"
        )
        try:
            s = wikipedia.summary(q, sentences=4)
            self.ai_out.setHtml(
                f"<h3 style='color:{self.theme_hex};'>{q.upper()}</h3>"
                f"<p style='color:#ccc;'>{s}</p>"
            )
            self.read_aloud(s)
        except Exception:
            self.ai_out.setHtml("<b style='color:red;'>NODE_MISSING</b>")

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

        idx = self.tabs.addTab(browser, "NODE_INIT")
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

    def audit_navigation(self, qurl, browser):
        target = qurl.toString()
        if any(w in target.lower() for w in SECURITY_BLACKLIST):
            browser.setHtml(
                "<body style='background:#000;color:red;'><h1>SHIELD_ACTIVATED</h1></body>"
            )
        if browser == self.tabs.currentWidget():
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
        self.core = BloxcyTitan(user)
        self.core.showMaximized()
        self.close()


# =============================================================================
# 8. ENTRY POINT
# =============================================================================
if __name__ == "__main__":
    os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = "--disable-gpu"
    app = QApplication(sys.argv)
    app.setStyle("Fusion")

    # Launch the login gate (or go straight to Titan for dev)
    gate = BloxcyGate()
    gate.show()

    sys.exit(app.exec())