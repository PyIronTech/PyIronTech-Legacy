#--------Rebuilt bloxcy--------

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

#Hardware, Vision & Speech
import cv2
import numpy as np
import speech_recognition as sr
import pyttsx3
import easyocr
import psutil

#scrapers
from bs4 import BeautifulSoup
from googlesearch import search

# PySide6 GUI Framework
from PySide6.QtWidgets import *
from PySide6.QtWebEngineWidgets import *
from PySide6.QtWebEngineCore import * # Added for better page control
from PySide6.QtCore import *
from PySide6.QtGui import QIcon, QFont, QColor, QPalette, QKeySequence, QPixmap, QAction
from PySide6.QtGui import QShortcut, QKeySequence
from PySide6.QtWebEngineCore import QWebEngineUrlRequestInterceptor
from PySide6.QtWidgets import QApplication, QMainWindow, QTabWidget, QToolBar, QLineEdit, QTextEdit, QTextBrowser, QPushButton, QVBoxLayout, QWidget, QDockWidget, QLabel, QListWidget, QMessageBox, QFileDialog, QCheckBox

from bloxcy2 import BloxcyDataManager
from bloxcy2 import default_config, default_registry, default_history, default_interests

#----System Data----
VERSION = "21.1 The New Generation"
DATA_DIR = os.path.join(os.path.expanduser("~"), "BloxcyData")
USER_DB_PATH = os.path.join(DATA_DIR, "bloxcy_registry.json")
LOG_PATH = os.path.join(DATA_DIR, "system_runtime.log")
HISTORY_PATH = os.path.join(DATA_DIR, "encrypted_history.json")
CONFIG_PATH = os.path.join(DATA_DIR, "titan_config.json")
INTERESTS_PATH = os.path.join(DATA_DIR, "interests.json")
RECOVERY_PATH = os.path.join(DATA_DIR, "session_recovery.json")

if not os.path.exists(DATA_DIR):
    os.makedirs(DATA_DIR)

SECURITY_BLACKLIST = [ "violence", "Porn", "gambling", "drugs", "piracy", "hacking", "malware", "phishing", "scam", "extortion" ]


#----Main System----
class Gravity(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Gravity - AI-Powered Web Browser")
        self.setGeometry(100, 100, 1200, 800)
        self.setWindowIcon(QIcon("bloxcy_icon.png"))

    #---JSON LOADER---
     
    def load_json(self, path, is_list=False):
        if os.path.exists(path):
            try:
                with open(path, "r") as f: return json.load(f)
            except: return [] if is_list else {}
        return [] if is_list else {}

    #---SETTINGS & CONFIG---
    def load_settings(self):
        default_config = {
        "theme_hex": "#FF6600",
        "theme_name": "Titan Orange",
        "safe_search": True,
        "stealth_mode": False
    }

    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r") as f:
                data = json.load(f)

                if isinstance(data, dict):
                    return {**default_config, **data}

        except Exception as e:
            print("Config load failed:", e)

    # Create new config if missing
    try:
        with open(CONFIG_PATH, "w") as f:
            json.dump(default_config, f, indent=4)

    except Exception as e:
        print("Could not create config file:", e)
        return default_config

    def save_settings(self):
        with open(CONFIG_PATH, "w") as f: json.dump(self.settings, f, indent=4)

    def save_registry(self, data):
        with open(USER_DB_PATH, "w") as f: json.dump(data, f, indent=4)

    def save_history(self, history_list):
        if self.settings.get("stealth_mode"): return 
        with open(HISTORY_PATH, "w") as f: json.dump(history_list[:1000], f, indent=4)

    def save_interests(self, query):
        if self.settings.get("stealth_mode") or not query: return
        self.interests.append(query)
        with open(INTERESTS_PATH, "w") as f: json.dump(self.interests[-100:], f, indent=4)

    def save_recovery(self, urls):
        if not self.settings.get("stealth_mode"):
            with open(RECOVERY_PATH, "w") as f: json.dump(urls, f)

    def log_event(self, message):
        if self.settings.get("stealth_mode"): return
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        try:
            with open(LOG_PATH, "a", encoding="utf-8") as f: f.write(f"[{timestamp}] {message}\n")
        except: pass
    
    #---HARDWARE & SYSTEM MONITORING---
class ResourceMonitor(QThread):
    stats_ready = Signal(str)
    def run(self):
        while True:
            try:
                cpu = psutil.cpu_percent(interval=1)
                ram = psutil.virtual_memory().percent
                self.stats_ready.emit(f" [ TITAN KERNEL ]  CPU: {cpu}%  |  RAM: {ram}%   |  SECURE GATE: ONLINE ")
            except: pass
            time.sleep(2)

import requests
from bs4 import BeautifulSoup
from PySide6.QtCore import QThread, Signal # <-- PySide6 Import Fix

class FeedHunter(QThread):
    # 1. THE PYSIDE FIX: 'pyqtSignal' will crash your app now. It must be 'Signal'.
    feed_ready = Signal(list) 
    
    def __init__(self, interests):
        super().__init__()
        self.interests = interests
        
    def run(self):
        # 2. THE UI FIX: If there are no interests, emit an empty list. 
        # If you just 'return', the UI might wait forever for a signal that never comes.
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
                r = requests.get(f"https://news.google.com/rss/search?q={topic}&hl=en-US&gl=US&ceid=US:en")
                soup = BeautifulSoup(r.text, 'xml')
                for item in soup.find_all('item')[:3]: 
                    all_results.append({
                        "topic": topic.upper(), 
                        "title": item.find('title').text, 
                        "url": item.find('link').text
                    })
            except Exception as e: 
                # 3. THE SILENT KILLER FIX: A bare 'except:' is dangerous because it catches 
                # system exits and keyboard interrupts. Catch 'Exception' instead.
                print(f"Titan Error: FeedHunter failed on topic '{topic}' - {e}")
                continue
                
        self.feed_ready.emit(all_results)


class GlobalScraper(QThread):
    results_ready = Signal(list)
    def __init__(self, query):
        super().__init__(); self.query = query
    def run(self):
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
        try:
            r = requests.get(f"https://duckduckgo.com/?q={self.query}", headers=headers)
            soup = BeautifulSoup(r.text, 'html.parser')
            intel_list = []
            for g in soup.find_all('div', class_='g')[:5]:
                title = g.find('h3'); link = g.find('a', href=True); snippet = g.find('div', class_='VwiC3b')
                if title and link: intel_list.append({"title": title.text, "url": link['href'], "info": snippet.text if snippet else "No intel."})
            self.results_ready.emit(intel_list)
        except Exception as e: self.results_ready.emit([{"title": "ERROR", "info": str(e), "url": ""}])

class BloxcyInterceptor(QWebEngineUrlRequestInterceptor):
    def interceptRequest(self, info):
        url = info.requestUrl().toString()
        # The 'Forbidden List' - you can add thousands of these
        ad_domains = [
            "doubleclick.net", "googleadservices.com", 
            "adnxs.com", "pagead2.googlesyndication.com"
        ]
        
        for ad in ad_domains:
            if ad in url:
                print(f"🚫 BLOCKED: {url}")
                info.block(True) # Cuts the connection instantly
                return

# To activate it in your Bloxcy/Gravity build:
interceptor = BloxcyInterceptor()
profile = QWebEngineProfile.defaultProfile()
profile.setUrlRequestInterceptor(interceptor)

class IntelScraper(QThread):
    intel_ready = Signal(str, str, str)
    def __init__(self, query):
        super().__init__(); self.query = query
    def run(self):
        title = f"INTEL REPORT: {self.query.upper()}"
        try: data_body = wikipedia.summary(self.query, sentences=4)
        except: data_body = "Intel unavailable for this node. Ensure precise query mapping."
        self.intel_ready.emit(title, data_body, self.query)

class VisionCore(QThread):
    vision_ready = Signal(str)
    def __init__(self, image_path):
        super().__init__(); self.image_path = image_path
    def run(self):
        try:
            reader = easyocr.Reader(['en'], gpu=False) 
            results = reader.readtext(self.image_path, detail=0)
            self.vision_ready.emit(" ".join(results) if results else "VISION_ERR: No textual data detected.")
        except Exception as e: self.vision_ready.emit(f"VISION_CRITICAL_FAIL: {str(e)}")

#-----Secure Network Intersection-----
class SecureGatePage(QWebEnginePage):
    def __init__(self, parent, manager):
        super().__init__(parent); self.manager = manager
    def acceptNavigationRequest(self, url, _type, isMainFrame):
        url_str = url.toString().lower()
        if any(url_str.endswith(ext) for ext in [".exe", ".msi", ".bat", ".scr"]): return False 
        if self.manager.settings.get("safe_search") and "google.com" in url_str and "/search" in url_str and "safe=active" not in url_str:
            joiner = "&" if "?" in url_str else "?"
            self.setUrl(QUrl(url.toString() + joiner + "safe=active&ssui=on"))
            return False
        return super().acceptNavigationRequest(url, _type, isMainFrame)

#-----UI COMPONENTS-----
def generate_css(theme_hex):
    return f"""
        QMainWindow, QWidget {{ 
            background-color: #222222; 
            color: #f5f5f5; 
            font-family: 'Segoe UI', system-ui, sans-serif; 
        }}
        QToolBar {{ 
            background: #222222; 
            border-bottom: 1px solid #333; 
            padding: 6px; 
            spacing: 8px; 
        }}
        QLineEdit, QTextEdit {{ 
            background-color: #333333; 
            border: 1px solid #444; 
            border-radius: 16px; /* Pill-shaped URL bar */
            padding: 8px 18px; 
            color: #fff; 
            font-size: 14px; 
        }}
        QLineEdit:focus {{ 
            border: 1px solid {theme_hex}; 
            background-color: #3a3a3a;
        }}
        QTextBrowser, QListWidget {{ 
            background-color: #2b2b2b; 
            border: 1px solid #333; 
            border-radius: 8px; 
            padding: 12px; 
            color: #e0e0e0; 
            line-height: 1.5; 
        }}
        QPushButton {{ 
            background-color: #333333; 
            color: #fff; 
            font-weight: 600; 
            border: 1px solid #444; 
            border-radius: 14px; 
            padding: 6px 16px; 
        }}
        QPushButton:hover {{ 
            background-color: {theme_hex}; 
            color: #000; 
            border: 1px solid {theme_hex}; 
        }}
        QTabBar::tab {{ 
            background: #222222; 
            color: #999; 
            padding: 8px 20px; 
            border: none; 
            border-right: 1px solid #333; 
        }}
        QTabBar::tab:selected {{ 
            background: #333333; 
            color: #fff; 
            border-top: 2px solid {theme_hex}; 
            border-top-left-radius: 4px;
            border-top-right-radius: 4px;
            font-weight: bold; 
        }}
        QDockWidget::title {{ 
            background: #222222; 
            padding: 10px; 
            color: #fff; 
            text-align: left; 
            font-size: 13px; 
            font-weight: bold; 
        }}
    """

def generate_home_html(theme_hex):
    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <style>
            :root {{
                --bg-color: #222222;
                --surface: #333333;
                --accent: {theme_hex};
                --text-main: #f5f5f5;
                --text-muted: #999999;
            }}
            body {{ 
                background: var(--bg-color); 
                color: var(--text-main); 
                font-family: 'Segoe UI', system-ui, sans-serif; 
                display: flex; 
                flex-direction: column; 
                align-items: center; 
                justify-content: center; 
                height: 100vh; 
                margin: 0; 
                overflow: hidden;
            }}
            .logo-container {{
                text-align: center;
                margin-bottom: 35px;
            }}
            h1 {{ 
                font-size: 72px; 
                margin: 0; 
                font-weight: 800; 
                color: var(--text-main);
                letter-spacing: -2px;
            }}
            .version {{ 
                font-size: 13px; 
                color: var(--text-muted); 
                letter-spacing: 4px; 
                margin-top: 5px;
                font-weight: 600;
                text-transform: uppercase;
            }}
            .toggle-container {{
                display: flex;
                background: var(--surface);
                border-radius: 30px;
                padding: 4px;
                margin-bottom: 25px;
                gap: 4px;
            }}
            .mode-button {{
                padding: 8px 24px;
                border-radius: 26px;
                background: transparent;
                color: var(--text-main);
                font-size: 14px;
                font-weight: 600;
                cursor: pointer;
                display: flex;
                align-items: center;
                gap: 8px;
                border: none;
                transition: background 0.2s;
            }}
            .mode-button.active {{
                background: #4a4a4a;
                box-shadow: 0 2px 5px rgba(0,0,0,0.2);
            }}
            .mode-button:hover:not(.active) {{
                background: #3e3e3e;
            }}
            .search-container {{
                width: 100%;
                max-width: 580px;
            }}
            .search-input {{ 
                width: 100%;
                box-sizing: border-box;
                padding: 16px 24px; 
                background: var(--surface); 
                border: 1px solid #444; 
                color: var(--text-main); 
                font-size: 16px; 
                border-radius: 28px; 
                outline: none; 
                transition: border-color 0.2s, background 0.2s;
            }}
            .search-input:focus {{
                border-color: var(--accent);
                background: #3a3a3a;
            }}
            .icon {{ font-size: 16px; }}
        </style>
    </head>
    <body>
        <div class="logo-container">
            <h1>BLOXCY</h1>
            <div class="version">V{VERSION}</div>
        </div>

        <div class="toggle-container">
            <button class="mode-button active"><span class="icon">🔍</span> Search</button>
            <button class="mode-button"><span class="icon">✨</span> Blox.ai</button>
        </div>

        <div class="search-container">
            <form action="https://www.google.com/search">
                <input type="text" name="q" class="search-input" 
                       placeholder="Search the web without being tracked" autofocus autocomplete="off">
            </form>
        </div>
    </body>
    </html>
    """

@contextlib.contextmanager
def stdoutIO(stdout=None):
    old = sys.stdout; stdout = stdout or io.StringIO(); sys.stdout = stdout; yield stdout; sys.stdout = old

class BloxcyTitan(QMainWindow):
    def __init__(self, user_id):
        super().__init__()
        self.user_id = user_id
        self.manager = BloxcyDataManager()
        self.theme_hex = self.manager.settings.get("theme_hex", "#FF6600")
        
        self.setWindowTitle(f"BLOXCY TITAN | OPERATOR: {self.user_id} | BUILD: {VERSION}")
        self.resize(1800, 1000)
        self.setStyleSheet(generate_css(self.theme_hex))
        
        # Audio & Logic Core Init
        self.speech_engine = pyttsx3.init()
        self.narrator_on = False
        self.tab_previews = {}
        self.closed_tab_stack = []
        
        # UI Setup
        self.tabs = QTabWidget(documentMode=True, tabsClosable=True)
        self.tabs.setMovable(True)
        self.tabs.currentChanged.connect(self.update_tab_preview) # Titan Eyes Hook
        self.tabs.tabBar().setMouseTracking(True)
        self.tabs.tabBar().installEventFilter(self) # For hover previews
        self.tabs.tabCloseRequested.connect(self.close_session_tab)
        self.setCentralWidget(self.tabs)

        self.statusBar().setStyleSheet(f"background: #000; color: {self.theme_hex}; font-family: Consolas; font-weight: bold; padding: 5px;")
        self.res_mon = ResourceMonitor()
        self.res_mon.stats_ready.connect(lambda s: self.statusBar().showMessage(s))
        self.res_mon.start()

        self.build_terminal_dock()
        self.build_ai_dock()       
        self.build_settings_dock() 
        self.build_operator_hub()  
        self.build_master_toolbar()

        # Global Shortcuts (ApplicationShortcut fixes focus greed)
        self.setup_global_shortcuts()
        
        # Blackbox Recovery Check
        self.check_session_recovery()

        # Blackbox Timer (Saves state every 30s)
        self.recovery_timer = QTimer(self)
        self.recovery_timer.timeout.connect(self.save_current_session)
        self.recovery_timer.start(30000)

    # --- ARCHITECTURE MODULES ---
    def setup_global_shortcuts(self):
        sc_new = QShortcut(QKeySequence("Ctrl+T"), self)
        sc_new.setContext(Qt.ApplicationShortcut)
        sc_new.activated.connect(lambda: self.create_new_tab())

        sc_close = QShortcut(QKeySequence("Ctrl+W"), self)
        sc_close.setContext(Qt.ApplicationShortcut)
        sc_close.activated.connect(lambda: self.close_session_tab(self.tabs.currentIndex()))

        sc_restore = QShortcut(QKeySequence("Ctrl+Shift+T"), self)
        sc_restore.setContext(Qt.ApplicationShortcut)
        sc_restore.activated.connect(self.restore_last_tab)
        
        sc_hub = QShortcut(QKeySequence("Ctrl+H"), self)
        sc_hub.setContext(Qt.ApplicationShortcut)
        sc_hub.activated.connect(lambda: self.hub_dock.setVisible(not self.hub_dock.isVisible()))

    def build_master_toolbar(self):
        self.deck = QToolBar("Master Control")
        self.deck.setMovable(False); self.addToolBar(self.deck)
        self.deck.addAction(" ◄ ", lambda: self.tabs.currentWidget().back())
        self.deck.addAction(" ► ", lambda: self.tabs.currentWidget().forward())
        self.deck.addAction(" ↻ ", lambda: self.tabs.currentWidget().reload())

        self.omni_bar = QLineEdit()
        self.omni_bar.setPlaceholderText("w/ Wiki | y/ YouTube | g/ GitHub | p/ Python | Or URL...")
        self.omni_bar.returnPressed.connect(self.process_omni_request)
        self.deck.addWidget(self.omni_bar)
        
        self.deck.addAction("  🔊 VOICE  ", self.toggle_narrator) 
        self.deck.addAction("  🕹️ HUB  ", lambda: self.hub_dock.setVisible(not self.hub_dock.isVisible()))
        self.deck.addAction("  🧠 AI  ", lambda: self.ai_dock.setVisible(not self.ai_dock.isVisible())) 
        self.deck.addAction(" [ ⚙️ CFG ] ", lambda: self.settings_dock.setVisible(not self.settings_dock.isVisible()))
        self.deck.addAction(" [ 📟 TERM ] ", lambda: self.terminal_dock.setVisible(not self.terminal_dock.isVisible()))
        self.deck.addAction(" [ + ] ", lambda: self.create_new_tab())

    def build_operator_hub(self):
        self.hub_dock = QDockWidget("🕹️ TITAN_OPERATOR_HUB", self)
        c = QWidget(); l = QVBoxLayout(c); l.setContentsMargins(0, 0, 0, 0)
        self.hub_tabs = QTabBar(); self.hub_tabs.setObjectName("HubTabs")
        
        for name in ["🐍 CODE", "🧮 MATH", "👁️ VIS", "📡 FEED", "🔖 BM", "📜 LOGS", "🔥 PULSE"]:
            self.hub_tabs.addTab(name)
        self.hub_tabs.currentChanged.connect(self.switch_hub_mode)
        self.hub_stack = QStackedWidget()
        
        # 1. CODE
        pg_code = QWidget(); l1 = QVBoxLayout(pg_code)
        self.cr_in = QTextEdit(placeholderText="# Write Python scripts here...\nprint('Titan Online')")
        btn_run = QPushButton("EXECUTE KERNEL"); btn_run.clicked.connect(self.execute_code)
        l1.addWidget(self.cr_in); l1.addWidget(btn_run); self.hub_stack.addWidget(pg_code)

        # 2. MATH
        pg_math = QWidget(); l2 = QVBoxLayout(pg_math)
        self.m_in = QLineEdit(placeholderText="Equation..."); self.m_in.returnPressed.connect(self.solve_algebra)
        self.m_out = QLabel("AWAITING..."); self.m_out.setAlignment(Qt.AlignCenter)
        l2.addWidget(self.m_in); l2.addWidget(self.m_out); l2.addStretch(); self.hub_stack.addWidget(pg_math)

        # 3. VISION
        pg_vis = QWidget(); l3 = QVBoxLayout(pg_vis)
        btn_vis = QPushButton("LOAD_IMAGE_SCAN"); btn_vis.clicked.connect(self.run_vision_scan)
        self.v_out = QTextBrowser(); l3.addWidget(btn_vis); l3.addWidget(self.v_out); self.hub_stack.addWidget(pg_vis)

        # 4. FEED
        pg_feed = QWidget(); l4 = QVBoxLayout(pg_feed)
        self.feed_out = QTextBrowser(); self.feed_out.setOpenExternalLinks(False)
        self.feed_out.anchorClicked.connect(lambda url: self.create_new_tab(url.toString()))
        btn_rf = QPushButton("REFRESH INTEL"); btn_rf.clicked.connect(self.refresh_feed)
        l4.addWidget(btn_rf); l4.addWidget(self.feed_out); self.hub_stack.addWidget(pg_feed)

        # 6. LOGS
        pg_logs = QWidget(); l6 = QVBoxLayout(pg_logs)
        self.log_list = QListWidget(); self.log_list.itemDoubleClicked.connect(lambda i: self.create_new_tab(i.text()))
        l6.addWidget(self.log_list); self.hub_stack.addWidget(pg_logs)

        # 7. PULSE
        pg_pulse = QWidget(); l7 = QVBoxLayout(pg_pulse)
        pl = QLabel("TOP 5 NODES FREQUENCY"); pl.setStyleSheet(f"font-weight: bold; color: {self.theme_hex};")
        self.pulse_list = QListWidget(); self.pulse_list.itemDoubleClicked.connect(lambda i: self.create_new_tab(i.text().split(' (')[0]))
        l7.addWidget(pl); l7.addWidget(self.pulse_list); self.hub_stack.addWidget(pg_pulse)

        l.addWidget(self.hub_tabs); l.addWidget(self.hub_stack)
        self.hub_dock.setWidget(c); self.addDockWidget(Qt.RightDockWidgetArea, self.hub_dock); self.hub_dock.hide() 
        self.render_bookmarks()

    def build_terminal_dock(self):
        self.terminal_dock = QDockWidget("📟 AUDIT_TERMINAL", self)
        self.terminal_out = QTextBrowser()
        self.terminal_out.setStyleSheet("background: #050505; color: #00FF41; font-family: Consolas; font-size: 14px;")
        self.terminal_dock.setWidget(self.terminal_out); self.addDockWidget(Qt.BottomDockWidgetArea, self.terminal_dock); self.terminal_dock.hide()

    def build_ai_dock(self):
        self.ai_dock = QDockWidget("🧠 BLOXCY_AI CORE", self)
        c = QWidget(); l = QVBoxLayout(c)
        self.ai_in = QLineEdit(placeholderText="Query Bloxcy_ai...")
        self.ai_in.returnPressed.connect(self.manual_ai_query)
        self.ai_out = QTextBrowser(); self.ai_out.setOpenExternalLinks(False)
        self.ai_out.anchorClicked.connect(lambda url: self.create_new_tab(url.toString()))
        l.addWidget(self.ai_in); l.addWidget(self.ai_out)
        self.ai_dock.setWidget(c); self.addDockWidget(Qt.LeftDockWidgetArea, self.ai_dock); self.ai_dock.hide()

    def build_settings_dock(self):
        self.settings_dock = QDockWidget("⚙️ TITAN_REGISTRY", self)
        c = QWidget(); l = QVBoxLayout(c)
        self.safe_cb = QCheckBox("Force SafeSearch"); self.safe_cb.setChecked(self.manager.settings.get("safe_search", True)); self.safe_cb.toggled.connect(lambda v: self.update_setting("safe_search", v))
        self.stealth_cb = QCheckBox("Ghost Mode (No Logs)"); self.stealth_cb.setChecked(self.manager.settings.get("stealth_mode", False)); self.stealth_cb.toggled.connect(lambda v: self.update_setting("stealth_mode", v))
        self.theme_btn = QPushButton(f"THEME: {self.manager.settings.get('theme_name', 'Titan Orange')}"); self.theme_btn.clicked.connect(self.cycle_theme)
        save_btn = QPushButton("COMMIT REGISTRY"); save_btn.clicked.connect(self.manager.save_settings); save_btn.setStyleSheet(f"background: {self.theme_hex}; color: #000; margin-top: 5px;")
        l.addWidget(self.safe_cb); l.addWidget(self.stealth_cb); l.addWidget(self.theme_btn); l.addWidget(save_btn); l.addStretch()
        self.settings_dock.setWidget(c); self.addDockWidget(Qt.LeftDockWidgetArea, self.settings_dock); self.settings_dock.hide()

    # --- TITAN EYES & EVENT FILTERS ---
    def eventFilter(self, source, event):
        if source == self.tabs.tabBar() and event.type() == QEvent.MouseMove:
            tab_index = self.tabs.tabBar().tabAt(event.pos())
            if tab_index in self.tab_previews:
                QToolTip.showText(event.globalPos(), "", self.tabs) # clear standard
                self.show_titan_eye(tab_index)
        return super().eventFilter(source, event)

    def update_tab_preview(self, index):
        if index != -1 and self.tabs.count() > 0:
            for i in range(self.tabs.count()):
                if i != index: # Snapshot the old tab before switching
                    try:
                        w = self.tabs.widget(i)
                        px = w.grab().scaled(250, 180, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                        self.tab_previews[i] = px
                    except: pass

    def show_titan_eye(self, index):
        if hasattr(self, 'preview_popup') and self.preview_popup.isVisible(): self.preview_popup.hide()
        if index in self.tab_previews:
            self.preview_popup = QLabel(self, flags=Qt.ToolTip | Qt.FramelessWindowHint)
            self.preview_popup.setPixmap(self.tab_previews[index])
            pos = self.tabs.tabBar().tabRect(index).topLeft()
            g_pos = self.tabs.tabBar().mapToGlobal(pos)
            self.preview_popup.move(g_pos.x() + 10, g_pos.y() + 30)
            self.preview_popup.show()
            QTimer.singleShot(2000, self.preview_popup.hide) # Auto-hide

    # --- LOGIC & SYSTEM METHODS ---
    def log_to_terminal(self, msg, is_html=False):
        time_str = datetime.datetime.now().strftime("%H:%M:%S")
        if is_html: self.terminal_out.append(f"[{time_str}] {msg}")
        else: self.terminal_out.append(f"[{time_str}] {msg}"); self.manager.log_event(msg)

    def toggle_narrator(self):
        self.narrator_on = not self.narrator_on
        self.log_to_terminal(f"NARRATOR: {'ONLINE' if self.narrator_on else 'OFFLINE'}")
        
        if self.narrator_on:
            # 1. Get the active web page (Swap this variable if yours is named differently)
            current_view = self.tabs.currentWidget() 
            
            # 2. Check if a page exists AND if the user actually highlighted something
            if current_view and current_view.page().hasSelection():
                # Grab the exact text the user highlighted!
                selected_text = current_view.page().selectedText()
                self.read_aloud(selected_text)
            else:
                # Fallback if they turn it on without highlighting anything
                self.read_aloud("Titan Narrator activated. Please highlight text to read.")

    def read_aloud(self, text):
        if self.narrator_on:
            # Keeping your QTimer setup so the speech engine doesn't crash the UI
            QTimer.singleShot(1, lambda: self.speech_engine.say(text))
            QTimer.singleShot(2, lambda: self.speech_engine.runAndWait())

    def execute_code(self, code_str=None):
        code = code_str or self.cr_in.toPlainText()
        self.log_to_terminal("--- EXECUTING SCRIPT ---")
        if not self.terminal_dock.isVisible(): self.terminal_dock.show()
        with stdoutIO() as s:
            try: exec(code, {"__builtins__": __builtins__, "math": math, "requests": requests})
            except Exception as e: print(f"CRITICAL ERROR: {e}")
        for line in s.getvalue().splitlines():
            if line.strip(): self.log_to_terminal(f"> {line}")

    def solve_algebra(self):
        try: self.m_out.setText(f"RES: {eval(self.m_in.text().strip().replace('x','*'))}")
        except: self.m_out.setText("SYNTAX_ERR")

    def run_vision_scan(self):
        file, _ = QFileDialog.getOpenFileName(self, "Select Image", "", "Images (*.png *.jpg *.jpeg)")
        if file:
            self.v_out.setText("SCANNING...")
            self.v_thread = VisionCore(file); self.v_thread.vision_ready.connect(lambda txt: self.v_out.setText(txt)); self.v_thread.start()

    def manual_ai_query(self):
        q = self.ai_in.text().strip()
        if not q: return
        self.ai_out.setHtml(f"<b style='color:{self.theme_hex};'>SCANNING: {q}</b>")
        try:
            s = wikipedia.summary(q, sentences=4)
            self.ai_out.setHtml(f"<h3 style='color:{self.theme_hex};'>{q.upper()}</h3><p style='color:#ccc;'>{s}</p>")
            self.read_aloud(s)
        except: self.ai_out.setHtml("<b style='color:red;'>NODE_MISSING</b>")

    # --- SESSION RECOVERY & DOM HANDLING ---
    def save_current_session(self):
        urls = [self.tabs.widget(i).url().toString() for i in range(self.tabs.count()) if self.tabs.widget(i).url().toString()]
        self.manager.save_recovery(urls)

    def check_session_recovery(self):
        if os.path.exists(RECOVERY_PATH) and not self.manager.settings.get("stealth_mode"):
            try:
                with open(RECOVERY_PATH, "r") as f: urls = json.load(f)
                if urls:
                    reply = QMessageBox.question(self, 'Titan Blackbox', 'Previous session detected. Restore nodes?', QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes)
                    if reply == QMessageBox.Yes:
                        for u in urls:
                            if u and not u.startswith("data:"): self.create_new_tab(u)
                        return
            except: pass
        self.create_new_tab() # Load default if no recovery

    def create_new_tab(self, qurl=None):
        browser = QWebEngineView(); browser.setPage(SecureGatePage(browser, self.manager))
        browser.setContextMenuPolicy(Qt.CustomContextMenu)
        browser.customContextMenuRequested.connect(lambda pos, b=browser: self.show_context_menu(pos, b))

        if qurl: browser.setUrl(QUrl(qurl))
        else: browser.setHtml(generate_home_html(self.theme_hex))
        
        browser.urlChanged.connect(lambda q, b=browser: self.audit_navigation(q, b))
        browser.titleChanged.connect(lambda t, b=browser: self.update_tab_title(b, t))
        browser.loadFinished.connect(lambda _, b=browser: self.inject_wikipedia_dom(b))
        
        idx = self.tabs.addTab(browser, "NODE_INIT"); self.tabs.setCurrentIndex(idx)

    def close_session_tab(self, i):
        if self.tabs.count() > 1:
            url = self.tabs.widget(i).url().toString()
            if url and not url.startswith("data:"): self.closed_tab_stack.append(url)
            self.tabs.removeTab(i)

    def restore_last_tab(self):
        if self.closed_tab_stack:
            last = self.closed_tab_stack.pop()
            self.create_new_tab(last)
            self.log_to_terminal(f"RESTORED: {last[:40]}")

    def show_context_menu(self, pos, browser):
        menu = QMenu(self)
        menu.setStyleSheet(f"QMenu {{ background: #111; color: {self.theme_hex}; font-family: Consolas; }}")
        sel = browser.page().selectedText()
        if sel:
            menu.addAction(f"AI Inspect: '{sel[:15]}...'").triggered.connect(lambda: self.search_omni_text(sel))
            menu.addAction("Execute Python Snippet").triggered.connect(lambda: self.execute_code(sel))
        menu.addAction("Copy").triggered.connect(lambda: browser.page().triggerAction(QWebEnginePage.Copy))
        menu.exec_(browser.mapToGlobal(pos))

    def search_omni_text(self, text):
        self.ai_dock.show(); self.ai_in.setText(text); self.manual_ai_query()

    def update_tab_title(self, browser, title):
        idx = self.tabs.indexOf(browser)
        if idx != -1: self.tabs.setTabText(idx, (title[:15] + '..') if len(title) > 15 else title)

    def audit_navigation(self, qurl, browser):
        target = qurl.toString()
        if any(w in target.lower() for w in SECURITY_BLACKLIST):
            browser.setHtml("<body style='background:#000;color:red;'><h1>SHIELD_ACTIVATED</h1></body>")
        if browser == self.tabs.currentWidget(): self.omni_bar.setText(target)
        if target.startswith("http") and not self.manager.settings.get("stealth_mode"):
            if target in self.manager.history: self.manager.history.remove(target)
            self.manager.history.insert(0, target)
            self.manager.save_history(self.manager.history)
            if self.hub_stack.currentIndex() == 5: self.render_history_logs()
            if self.hub_stack.currentIndex() == 6: self.render_pulse()

    def inject_wikipedia_dom(self, browser):
        url = browser.url().toString()
        if "google.com/search" in url:
            match = re.search(r'[?&]q=([^&]+)', url)
            if match:
                q = match.group(1).replace('+', ' ').replace('%20', ' ')
                self.intel_thread = IntelScraper(q)
                self.intel_thread.intel_ready.connect(lambda t, b, q: self.inject_html(browser, t, b))
                self.intel_thread.start()

    def inject_html(self, browser, title, body):
        html = f"<div style='background:#0a0a0a; border:2px solid {self.theme_hex}; padding:25px; font-family:Consolas;'><b style='color:{self.theme_hex};'>[✦] {title}</b><br><span style='color:#ccc;'>{body}</span></div>"
        js = f"if(!document.getElementById('bx-in')){{var b=document.createElement('div');b.id='bx-in';b.innerHTML=`{html}`;var t=document.getElementById('search')||document.body;t.insertBefore(b,t.firstChild);}}"
        browser.page().runJavaScript(js)

    # --- OMNI-SWITCH & FEED PIPELINE ---
    def process_omni_request(self):
        raw_cmd = self.omni_bar.text().strip()
        if not raw_cmd: return
        self.log_to_terminal(f"OMNI_RECEIVE: {raw_cmd}")
        
        if raw_cmd.startswith("w/ "): url = f"https://en.wikipedia.org/wiki/{raw_cmd[3:].strip().replace(' ', '_')}"
        elif raw_cmd.startswith("y/ "): url = f"https://www.youtube.com/results?search_query={raw_cmd[3:].strip().replace(' ', '+')}"
        elif raw_cmd.startswith("g/ "): url = f"https://github.com/search?q={raw_cmd[3:].strip()}"
        elif raw_cmd.startswith("p/ "): url = f"https://docs.python.org/3/search.html?q={raw_cmd[3:].strip()}"
        else:
            if "." in raw_cmd and " " not in raw_cmd: url = raw_cmd if raw_cmd.startswith("http") else f"https://{raw_cmd}"
            else:
                self.manager.save_interests(raw_cmd)
                self.refresh_feed() 
                if not self.terminal_dock.isVisible(): self.terminal_dock.show()
                self.g_scraper = GlobalScraper(raw_cmd)
                self.g_scraper.results_ready.connect(self.display_scraped_results)
                self.g_scraper.start()
                url = f"https://www.google.com/search?q={raw_cmd}"

        self.tabs.currentWidget().setUrl(QUrl(url))

    def display_scraped_results(self, results):
        self.log_to_terminal(f"<b><span style='color: {self.theme_hex};'>===== [ GLOBAL INTEL ] =====</span></b>", True)
        for idx, res in enumerate(results, 1):
            if res.get("title") == "ERROR": break
            self.log_to_terminal(f"<span style='color: #fff;'><b>[{idx}] {res['title']}</b></span><br><span style='color: #aaa;'>{res['info'][:100]}...</span>", True)

    # --- HUD & DATA RENDERING ---
    def switch_hub_mode(self, index):
        self.hub_stack.setCurrentIndex(index)
        if index == 5: self.render_history_logs()
        elif index == 6: self.render_pulse()

    def refresh_feed(self):
        self.log_to_terminal("PINGING GLOBAL RSS NODES...")
        self.feed_thread = FeedHunter(self.manager.interests)
        self.feed_thread.feed_ready.connect(self.populate_feed_ui)
        self.feed_thread.start()

    def populate_feed_ui(self, results):
        html = ""
        for res in results: html += f"<div style='margin-bottom:15px; background:#111; padding:10px;'><b style='color:#00FF41;'>[{res['topic']}]</b><br><span style='color:#fff;'>{res['title']}</span><br><a href='{res['url']}' style='color:{self.theme_hex};'>[ENGAGE]</a></div>"
        self.feed_out.setHtml(html)

    def render_history_logs(self):
        self.log_list.clear()
        for entry in self.manager.history: self.log_list.addItem(entry)

    def render_pulse(self):
        self.pulse_list.clear()
        for url, count in Counter(self.manager.history).most_common(5): self.pulse_list.addItem(f"{url} ({count}x)")

    def update_setting(self, key, value):
        self.manager.settings[key] = value

    def cycle_theme(self):
        themes = [("Titan Orange", "#FF6600"), ("Matrix Green", "#00FF41"), ("Cyber Blue", "#00F0FF")]
        next_idx = (next((i for i, t in enumerate(themes) if t[0] == self.manager.settings.get("theme_name")), -1) + 1) % len(themes)
        name, hex_val = themes[next_idx]
        self.manager.settings["theme_name"] = name; self.manager.settings["theme_hex"] = hex_val; self.theme_hex = hex_val
        self.theme_btn.setText(f"THEME: {name}"); self.setStyleSheet(generate_css(self.theme_hex))
        self.statusBar().setStyleSheet(f"background: #000; color: {self.theme_hex}; font-family: Consolas; font-weight: bold; padding: 5px;")
# =============================================================================
# 7. SECURE ACCESS GATEWAY
# =============================================================================
class BloxcyGate(QWidget):
    def __init__(self):
        super().__init__()
        self.manager = BloxcyDataManager(); self.setWindowTitle("TITAN ACCESS GATEWAY")
        self.setFixedSize(500, 600); self.setStyleSheet(generate_css("#FF6600")) 
        l = QVBoxLayout(self)
        title = QLabel("BLOXCY"); title.setAlignment(Qt.AlignCenter); title.setStyleSheet("font-size: 80px; font-weight: 900; color: #FF6600; margin-bottom: 20px;")
        self.id_f = QLineEdit(placeholderText="OPERATOR_ID")
        self.key_f = QLineEdit(placeholderText="SECURITY_KEY"); self.key_f.setEchoMode(QLineEdit.Password)
        auth = QPushButton("AUTHORIZE TITAN OS"); auth.clicked.connect(self.authenticate)
        enrl = QPushButton("ENROLL_NEW_OPERATOR"); enrl.clicked.connect(self.enroll)
        l.addWidget(title); l.addWidget(self.id_f); l.addWidget(self.key_f); l.addWidget(auth); l.addWidget(enrl)

    def authenticate(self):
        uid, psw = self.id_f.text(), self.key_f.text()
        if uid in self.manager.registry and self.manager.registry[uid]['key'] == psw: self.boot(uid)
        else: QMessageBox.critical(self, "DENIED", "AUTHENTICATION BREACH DETECTED.")

    def enroll(self):
        uid, psw = self.id_f.text(), self.key_f.text()
        if uid and psw:
            self.manager.registry[uid] = {"key": psw, "role": "operator"}
            self.manager.save_registry(self.manager.registry); self.boot(uid)

    def boot(self, user):
        self.core = BloxcyTitan(user); self.core.showMaximized(); self.close()

if __name__ == "__main__":
    # STEP 1: Create the App first. No browser code can run before this.
    app = QApplication(sys.argv)
    
    # STEP 2: Optional - Set a style so it looks 'Google-level'
    app.setStyle("Fusion") 
    
    # STEP 3: Now it is safe to create the Window
    window = BloxcyTitan()
    window.show()
    
    # STEP 4: Start the heart of the program
    sys.exit(app.exec())