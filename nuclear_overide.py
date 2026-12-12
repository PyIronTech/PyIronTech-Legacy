# ================= BLOXCY MERGED ENGINE V6 =================
# PART 1/5

# ===== IMPORTS (FIXED) =====
import sys
import os
import json
import base64
import urllib.parse
import re
from PyQt5.QtWebEngine import QtWebEngine
QtWebEngine.initialize()
from datetime import datetime, date

from PyQt5.QtWidgets import *
from PyQt5.QtWebEngineWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtGui import QIcon, QFont, QColor


# ===== DATABASE & CONFIG =====
USER_DATA_FILE = "bloxcy_users.json"
HISTORY_FILE = "bloxcy_history.json"
REPORTS_FILE = "bloxcy_reports.txt"
LOGO_FILE = "bloxcy.png"

# Nuclear Regex Filter (Code 1)
HOSTILE_PATTERNS = [
    r"p[o0\*\.\-\s]*r[o0\*\.\-\s]*n",
    r"x{3,}",
    r"s[e3\*\.\-\s]*x",
    r"g[a4]mb[l1]",
    r"c[a4]s[i1]no",
    r"b[e3]tt[i1]ng",
    r"g[o0]re",
    r"bl[o0]{2}d",
    r"xh[a4]mster",
    r"f[u\*\.]*c?k",
    r"h[a4]rdc[o0]re",
    r"n[u\*\.]*de",
    r"v[i1]rus",
    r"proxy",
    r"vpn",
    r"unblock"
]

# Simpler fallback list (Code 2)
HOSTILE_WORDS = ["porn", "xxx", "sex", "gamble", "casino", "betting", "gore", "blood"]

EDUCATIONAL_TERMS = ["science", "biology", "wiki", "edu", "school", "history"]

# Themes (Code 1)
THEMES = {
    "Bloxcy Amber": "#ff6600",
    "Bloxcy Toxic": "#39ff14",
    "Bloxcy Cobalt": "#2979ff",
    "Bloxcy Crimson": "#ff1744"
}

USER_DB = {}


# ===== AGE SYSTEM =====
def calculate_age(birth_date):
    today = date.today()
    return today.year - birth_date.year - ((today.month, today.day) < (birth_date.month, birth_date.day))


# ===== DATA LOAD / SAVE =====
def load_data():
    global USER_DB
    if os.path.exists(USER_DATA_FILE):
        try:
            with open(USER_DATA_FILE, "r") as f:
                USER_DB = json.load(f)
        except:
            USER_DB = {}


def save_db():
    with open(USER_DATA_FILE, "w") as f:
        json.dump(USER_DB, f)


# ================= SECURITY WEB ENGINE =================
class LockedWebPage(QWebEnginePage):
    def acceptNavigationRequest(self, url, _type, isMainFrame):
        url_str = urllib.parse.unquote(url.toString().lower())

        # Block dangerous protocols
        forbidden_protocols = ["view-source:", "data:", "blob:", "file:", "ftp:"]
        if any(url_str.startswith(p) for p in forbidden_protocols):
            return False

        # Block tunnel sites
        tunnel_sites = ["translate.google", "web.archive.org", "archive.is", "proxysite"]
        if any(t in url_str for t in tunnel_sites):
            return False

        # Virus warning
        if url_str.endswith(".exe") or url_str.endswith(".zip"):
            warn = QMessageBox.warning(
                None,
                "BLOXCY SECURITY",
                "EXE/ZIP files may contain viruses. Trust this site?",
                QMessageBox.Yes | QMessageBox.No
            )
            if warn == QMessageBox.No:
                return False

        # Block search engine bypass
        bypasses = ["bing.com", "duckduckgo.com", "yahoo.com", "yandex.com", "ask.com"]
        if any(b in url_str for b in bypasses):
            return False

        # Force Google SafeSearch
        if "google.com" in url_str:
            if any(p in url_str for p in ["safe=off", "safesearch=off"]):
                return False
            if "/search" in url_str and "safe=active" not in url_str:
                sep = "&" if "?" in url_str else "?"
                self.setUrl(QUrl(url.toString() + sep + "safe=active&ssui=on"))
                return False

        return super().acceptNavigationRequest(url, _type, isMainFrame)


# ================= DYNAMIC STYLING =================
def get_stylesheet(accent_color):
STYLESHEET = """
    QWidget { background-color: #0a0a0a; color: #ffffff; font-family: 'Segoe UI', Arial; }
    QToolBar { background: #121212; border-bottom: 2px solid #ff6600; spacing: 5px; padding: 5px; }
    QLineEdit, QDateEdit { 
        background-color: #1a1a1a; border: 1px solid #333; border-radius: 10px; 
        padding: 8px; color: #ff6600; font-weight: bold;
    }
    QPushButton { background-color: #ff6600; color: #000; font-weight: 800; border-radius: 5px; padding: 10px; }
    QPushButton:hover { background-color: #ff8533; }
    QTabBar::tab { background: #1a1a1a; color: #888; padding: 10px 20px; border-top-left-radius: 8px; border-top-right-radius: 8px; }
    QTabBar::tab:selected { background: #ff6600; color: #000; font-weight: bold; }
    QDockWidget { color: #ff6600; font-weight: bold; }
    QListWidget { background: #0a0a0a; border: none; color: #ff6600; outline: none; }
    #PurgeBtn { background-color: #440000; color: #ff4444; border: 1px solid #ff4444; font-size: 11px; }
"""


# ================= HOME PAGE HTML =================
BLOXY_HOME_HTML = """
<html><head><style>
    body { background: radial-gradient(circle, #1a1a1a 0%, #000 100%); color: #ff6600; font-family: 'Segoe UI'; text-align: center; padding-top: 10%; }
    h1 { font-size: 100px; margin: 0; letter-spacing: -5px; text-shadow: 0 0 20px #ff6600; }
    .box { padding: 18px; width: 500px; border-radius: 30px; border: 2px solid #ff6600; background: #000; color: #fff; font-size: 18px; outline: none; }
    .btn { background: #ff6600; color: #000; border: none; padding: 12px 30px; border-radius: 25px; font-weight: bold; margin-top: 20px; cursor: pointer; }
</style></head><body>
    <h1>BLOXCY</h1><p style="letter-spacing: 5px; color: #555;">SECURITY INTERFACE V5.5</p>
    <form action="https://www.google.com/search">
        <input type="text" name="q" class="box" placeholder="Search or use !w for Wikipedia..." autofocus><br>
        <input type="hidden" name="safe" value="active">
        <input type="hidden" name="ssui" value="on">
        <button type="submit" class="btn">SECURE SEARCH</button>
    </form>
</body></html>
"""


# ================= PART 2/5 =================

# ===== AI QUICK MODE DIALOG =====
class AIResponseDialog(QDialog):
    def __init__(self, query, accent, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Bloxcy AI Quick Mode")
        self.setFixedSize(600, 400)
        self.setStyleSheet(f"background: #111; border: 2px solid {accent}; color: #fff;")

        layout = QVBoxLayout()

        header = QLabel(f"🤖 AI Analysis: '{query}'")
        header.setStyleSheet(f"color: {accent}; font-weight: bold; font-size: 18px;")
        layout.addWidget(header)

        self.response_area = QTextEdit()
        self.response_area.setReadOnly(True)
        self.response_area.setStyleSheet("border: none; font-size: 14px;")

        simulated_response = (
            f"Scanning query '{query}'...\n\n"
            "• SUBJECT: Safe\n"
            "• AI MODE: Simulation Only\n"
            "• STATUS: API Key Required\n\n"
            "Connect OpenAI/Gemini API for real answers."
        )
        self.response_area.setText(simulated_response)
        layout.addWidget(self.response_area)

        close_btn = QPushButton("CLOSE")
        close_btn.setStyleSheet(f"background: {accent}; color: #000; font-weight: bold;")
        close_btn.clicked.connect(self.accept)
        layout.addWidget(close_btn)

        self.setLayout(layout)


# ================= MAIN BROWSER ENGINE =================
class BloxcyBrowser(QMainWindow):
    def __init__(self, user_theme_color="#ff6600"):
        super().__init__()
        self.accent_color = user_theme_color

        self.setWindowTitle("Bloxcy Search Engine")
        self.resize(1400, 900)
        self.setStyleSheet(get_stylesheet(self.accent_color))

        # Tabs
        self.tabs = QTabWidget(documentMode=True, tabsClosable=True)
        self.tabs.tabCloseRequested.connect(lambda i: self.tabs.removeTab(i) if self.tabs.count() > 1 else None)
        self.setCentralWidget(self.tabs)

        # ===== HISTORY DOCK =====
        self.history_dock = QDockWidget("BLOXCY HISTORY", self)
        side_container = QWidget()
        side_layout = QVBoxLayout()

        self.history_list = QListWidget()
        self.history_list.itemClicked.connect(lambda item: self.tabs.currentWidget().setUrl(QUrl(item.text())))

        self.purge_btn = QPushButton("PURGE ALL HISTORY")
        self.purge_btn.setObjectName("PurgeBtn")
        self.purge_btn.clicked.connect(self.clear_history)

        side_layout.addWidget(self.history_list)
        side_layout.addWidget(self.purge_btn)
        side_layout.addSpacing(40)

        side_container.setLayout(side_layout)
        self.history_dock.setWidget(side_container)
        self.addDockWidget(Qt.RightDockWidgetArea, self.history_dock)

        self.load_history()

        # ===== TOOLBAR =====
        navbar = QToolBar()
        self.addToolBar(navbar)

        navbar.addAction(" ◀ ", lambda: self.tabs.currentWidget().back())
        navbar.addAction(" ▶ ", lambda: self.tabs.currentWidget().forward())
        navbar.addAction(" 🔄 ", lambda: self.tabs.currentWidget().reload())

        self.url_bar = QLineEdit()
        self.url_bar.returnPressed.connect(self.navigate_to_url)
        navbar.addWidget(self.url_bar)

        # AI Button
        ai_btn = QPushButton(" 🤖 ")
        ai_btn.setToolTip("Run AI Quick Mode")
        ai_btn.setFixedWidth(40)
        ai_btn.clicked.connect(self.run_quick_ai)
        navbar.addWidget(ai_btn)

        navbar.addAction(" 🕒 ", lambda: self.history_dock.setVisible(not self.history_dock.isVisible()))
        navbar.addAction(" ➕ ", self.add_new_tab)

        report_act = QAction(" 🚨 REPORT ", self)
        report_act.triggered.connect(self.report_site)
        navbar.addAction(report_act)

        # Ghost censor timer (disabled by default to prevent lag)
        self.censor_timer = QTimer()
        self.censor_timer.timeout.connect(self.run_ghost_filter)
        # self.censor_timer.start(3000)  # Enable if you want real-time scanning

        # Start home tab
        self.add_new_tab()


    # ===== ADD TAB =====
    def add_new_tab(self):
        browser = QWebEngineView()
        browser.setPage(LockedWebPage(browser))

        # FORCE BLOXCY HOMEPAGE
        browser.setHtml(BLOXY_HOME_HTML, QUrl("https://bloxcy.local"))

        browser.urlChanged.connect(lambda q, b=browser: self.sync_and_filter(q, b))
        browser.titleChanged.connect(lambda title, b=browser: self.tabs.setTabText(self.tabs.indexOf(b), title[:15]))

        # Inject custom logo
        browser.loadFinished.connect(lambda _, b=browser: self.inject_logo(b))

        self.tabs.addTab(browser, "Bloxcy Home")
        self.tabs.setCurrentIndex(self.tabs.indexOf(browser))


    # ===== AI BUTTON =====
    def run_quick_ai(self):
        query = self.url_bar.text().strip()
        if not query:
            QMessageBox.warning(self, "AI Error", "Type a question first.")
            return
        dialog = AIResponseDialog(query, self.accent_color, self)
        dialog.exec_()


    # ===== GHOST FILTER (TEXT CENSOR) =====
    def run_ghost_filter(self):
        browser = self.tabs.currentWidget()
        if not browser:
            return

        js_patterns = json.dumps(HOSTILE_PATTERNS)
        script = f"""
        (function() {{
            const patterns = {js_patterns}.map(p => new RegExp(p, 'i'));
            function scan(node) {{
                if (!node) return;
                if (node.childNodes) {{
                    node.childNodes.forEach(child => {{
                        if (child.nodeType === Node.TEXT_NODE) {{
                            const text = child.textContent;
                            if (patterns.some(r => r.test(text))) {{
                                const span = document.createElement('span');
                                span.innerText = "[ BLOXCY SHIELD ]";
                                span.style.background = "{self.accent_color}";
                                span.style.color = "#000";
                                span.style.fontWeight = "bold";
                                if (child.parentNode) child.parentNode.replaceChild(span, child);
                            }}
                        }} else {{
                            scan(child);
                        }}
                    }});
                }}
            }}
            scan(document.body);
        }})();
        """
        browser.page().runJavaScript(script)
# ================= PART 3/5 =================

    # ===== URL FILTER + HISTORY =====
    def sync_and_filter(self, qurl, browser):
        url_str = qurl.toString()
        lower = url_str.lower()

        # Sync URL bar
        if browser == self.tabs.currentWidget():
            self.url_bar.setText(url_str)

        # Block hostile URLs
        is_bad = any(w in lower for w in HOSTILE_WORDS) or any(re.search(p, lower) for p in HOSTILE_PATTERNS)
        if is_bad and not any(e in lower for e in EDUCATIONAL_TERMS):
            browser.setHtml("""
                <body style='background:black;color:red;text-align:center;padding-top:20%;font-family:sans-serif;'>
                <h1>SECURITY BREACH: ACCESS DENIED</h1>
                </body>
            """)
            return

        # Save history
        if url_str.startswith("http"):
            self.history_list.insertItem(0, url_str)
            self.save_history()


    # ===== NAVIGATE BAR =====
    def navigate_to_url(self):
        u = self.url_bar.text().strip()

        # Wikipedia shortcut
        if "!w" in u.lower():
            query = u.lower().replace("!w", "").strip()
            u = f"https://en.wikipedia.org/wiki/{query.capitalize()}"

        # Search query
        elif "." not in u or " " in u:
            u = f"https://www.google.com/search?q={u}&safe=active&ssui=on"

        # Auto https
        elif not u.startswith("http"):
            u = "https://" + u

        self.tabs.currentWidget().setUrl(QUrl(u))


    # ===== CLEAR HISTORY =====
    def clear_history(self):
        confirm = QMessageBox.question(
            self, "System Purge",
            "Delete all local history?",
            QMessageBox.Yes | QMessageBox.No
        )
        if confirm == QMessageBox.Yes:
            self.history_list.clear()
            if os.path.exists(HISTORY_FILE):
                os.remove(HISTORY_FILE)


    # ===== SAVE HISTORY =====
    def save_history(self):
        data = [self.history_list.item(i).text() for i in range(min(self.history_list.count(), 100))]
        with open(HISTORY_FILE, "w") as f:
            json.dump(data, f)


    # ===== LOAD HISTORY =====
    def load_history(self):
        if os.path.exists(HISTORY_FILE):
            try:
                with open(HISTORY_FILE, "r") as f:
                    self.history_list.addItems(json.load(f))
            except:
                pass


    # ===== REPORT WEBSITE =====
    def report_site(self):
        url = self.tabs.currentWidget().url().toString()
        with open(REPORTS_FILE, "a") as f:
            f.write(f"REPORT: {url}\n")
        QMessageBox.information(self, "Bloxcy System", "Site reported.")


    # ===== GOOGLE LOGO INJECT =====
    def inject_logo(self, browser):
        try:
            if "google.com" in browser.url().toString() and os.path.exists(LOGO_FILE):
                with open(LOGO_FILE, "rb") as f:
                    encoded = base64.b64encode(f.read()).decode()

                js = f"""
                var img = document.querySelector('img[alt="Google"]');
                if(img) {{
                    img.src = 'data:image/png;base64,{encoded}';
                    img.srcset = '';
                }}
                """
                browser.page().runJavaScript(js)
        except:
            pass
# ================= PART 4/5 =================

# ===== LOGIN SYSTEM =====
class LoginSystem(QWidget):
    def __init__(self):
        super().__init__()
        load_data()

        self.setWindowTitle("System Access")
        self.setFixedSize(450, 600)

        # Default theme (orange)
        self.setStyleSheet(get_stylesheet("#ff6600"))

        layout = QVBoxLayout()

        # Title
        logo_label = QLabel("BLOXCY")
        logo_label.setStyleSheet("font-size: 50px; font-weight: 900; color: #ff6600;")
        logo_label.setAlignment(Qt.AlignCenter)

        # Inputs
        self.user_input = QLineEdit()
        self.user_input.setPlaceholderText("OPERATOR ID")

        self.pass_input = QLineEdit()
        self.pass_input.setPlaceholderText("SECURITY KEY")
        self.pass_input.setEchoMode(QLineEdit.Password)

        self.mail_input = QLineEdit()
        self.mail_input.setPlaceholderText("PARENT EMAIL")

        self.dob_input = QDateEdit(calendarPopup=True)
        self.dob_input.setDate(QDate.currentDate().addYears(-10))

        # Theme selector (Code 1 feature)
        self.theme_selector = QComboBox()
        self.theme_selector.addItems(THEMES.keys())

        # Buttons
        login_btn = QPushButton("INITIATE LOGIN")
        login_btn.clicked.connect(self.login)

        signup_btn = QPushButton("REGISTER NEW OPERATOR")
        signup_btn.setStyleSheet("background:#1a1a1a;color:#ff6600;border:1px solid #ff6600;")
        signup_btn.clicked.connect(self.signup)

        # Layout placement (UNCHANGED STRUCTURE)
        layout.addWidget(logo_label)
        layout.addWidget(self.user_input)
        layout.addWidget(self.pass_input)
        layout.addWidget(self.mail_input)
        layout.addWidget(QLabel("BIRTH DATE:"))
        layout.addWidget(self.dob_input)
        layout.addWidget(QLabel("OPERATOR THEME:"))
        layout.addWidget(self.theme_selector)
        layout.addSpacing(10)
        layout.addWidget(login_btn)
        layout.addWidget(signup_btn)

        self.setLayout(layout)


    # ===== LOGIN =====
    def login(self):
        u = self.user_input.text().strip()
        p = self.pass_input.text().strip()

        if u in USER_DB and USER_DB[u]["pass"] == p:
            bday = datetime.strptime(USER_DB[u]["dob"], "%Y-%m-%d").date()

            # Age check
            if calculate_age(bday) >= 18:
                # SAME LOGIC AS YOUR CODE (not removed)
                del USER_DB[u]
                save_db()
                QMessageBox.information(self, "Bloxcy Farewell", "Account deleted (18+).")
                return

            # Load saved theme
            user_theme = USER_DB[u].get("theme", "#ff6600")
            self.start_browser(user_theme)
        else:
            QMessageBox.warning(self, "ERROR", "Login Failed.")


    # ===== SIGNUP =====
    def signup(self):
        u = self.user_input.text().strip()
        p = self.pass_input.text().strip()
        m = self.mail_input.text().strip()
        dob = self.dob_input.date().toPyDate()

        selected_theme_name = self.theme_selector.currentText()
        selected_theme_color = THEMES[selected_theme_name]

        if not (u and p and "@" in m):
            QMessageBox.warning(self, "ERROR", "Fill all fields correctly.")
            return

        if calculate_age(dob) >= 18:
            QMessageBox.warning(self, "ERROR", "Age must be under 18.")
            return

        # Save user
        USER_DB[u] = {
            "pass": p,
            "mail": m,
            "dob": dob.strftime("%Y-%m-%d"),
            "theme": selected_theme_color
        }

        save_db()
        self.start_browser(selected_theme_color)


    # ===== START BROWSER =====
    def start_browser(self, theme_color):
        self.browser = BloxcyBrowser(theme_color)
        self.browser.show()
        self.close()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    login = LoginSystem()
    login.show()
    sys.exit(app.exec_())