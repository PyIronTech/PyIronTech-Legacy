import sys
import base64
import os
import json
from datetime import datetime, date
from PyQt5.QtWidgets import *
from PyQt5.QtWebEngineWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtGui import QIcon, QFont, QColor

# ===== 1. DATABASE & CONFIG =====
USER_DATA_FILE = "bloxcy_users.json"
HISTORY_FILE = "bloxcy_history.json"
REPORTS_FILE = "bloxcy_reports.txt"
LOGO_FILE = "bloxcy.png"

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

EDUCATIONAL_TERMS = ["science", "biology", "wiki", "edu", "school", "history"]

def calculate_age(birth_date):
    today = date.today()
    return today.year - birth_date.year - ((today.month, today.day) < (birth_date.month, birth_date.day))

def load_data():
    global USER_DB
    if os.path.exists(USER_DATA_FILE):
        try:
            with open(USER_DATA_FILE, "r") as f: USER_DB = json.load(f)
        except: USER_DB = {}

def save_db():
    with open(USER_DATA_FILE, "w") as f: json.dump(USER_DB, f)

# ===== 2. THE IRON LOCK ENGINE =====
class LockedWebPage(QWebEnginePage):
    def acceptNavigationRequest(self, url, _type, isMainFrame):
        url_str = url.toString().lower()

        # NEW: Virus Warning Logic
        if url_str.endswith(".exe") or url_str.endswith(".zip"):
            warn = QMessageBox.warning(None, "BLOXCY SECURITY", 
                "CAUTION: You are trying to download an EXE or ZIP file.\n\nThese files can contain viruses that harm your computer. Do you trust this site?",
                QMessageBox.Yes | QMessageBox.No)
            if warn == QMessageBox.No: return False

        # Block Bypasses
        bypasses = ["bing.com", "duckduckgo.com", "yahoo.com", "yandex.com", "ask.com"]
        if any(b in url_str for b in bypasses): return False

        # Force SafeSearch
        if "google.com" in url_str:
            if any(p in url_str for p in ["safe=off", "safesearch=off", "/preferences", "/settings"]):
                return False
            if "/search" in url_str and "safe=active" not in url_str:
                sep = "&" if "?" in url_str else "?"
                self.setUrl(QUrl(url.toString() + sep + "safe=active&ssui=on"))
                return False
        
        return super().acceptNavigationRequest(url, _type, isMainFrame)

# ===== 3. BLOXCY STYLING =====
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

# ===== 4. MAIN APP ENGINE =====
class BloxcyBrowser(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Bloxcy Search Engine")
        self.resize(1400, 900)
        self.setStyleSheet(STYLESHEET)

        self.tabs = QTabWidget(documentMode=True, tabsClosable=True)
        self.tabs.tabCloseRequested.connect(lambda i: self.tabs.removeTab(i) if self.tabs.count() > 1 else None)
        self.setCentralWidget(self.tabs)

        # History Sidebar
        self.history_dock = QDockWidget("BLOXY HISTORY", self)
        side_container = QWidget()
        side_layout = QVBoxLayout()
        self.history_list = QListWidget()
        self.history_list.itemClicked.connect(lambda item: self.tabs.currentWidget().setUrl(QUrl(item.text())))
        self.purge_btn = QPushButton("PURGE ALL HISTORY")
        self.purge_btn.setObjectName("PurgeBtn")
        self.purge_btn.clicked.connect(self.clear_history)
        side_layout.addWidget(self.history_list)
        side_layout.addWidget(self.purge_btn)
        side_container.setLayout(side_layout)
        self.history_dock.setWidget(side_container)
        self.addDockWidget(Qt.RightDockWidgetArea, self.history_dock)
        self.load_history()

        # Toolbar
        navbar = QToolBar()
        self.addToolBar(navbar)
        navbar.addAction(" ◀ ", lambda: self.tabs.currentWidget().back())
        navbar.addAction(" ▶ ", lambda: self.tabs.currentWidget().forward())
        navbar.addAction(" 🔄 ", lambda: self.tabs.currentWidget().reload())

        self.url_bar = QLineEdit()
        self.url_bar.returnPressed.connect(self.navigate_to_url)
        navbar.addWidget(self.url_bar)
        navbar.addAction(" 🕒 ", lambda: self.history_dock.setVisible(not self.history_dock.isVisible()))
        navbar.addAction(" ➕ ", self.add_new_tab)
        
        report_act = QAction(" 🚨 REPORT ", self)
        report_act.triggered.connect(self.report_site)
        navbar.addAction(report_act)

        self.add_new_tab()

    def add_new_tab(self):
        browser = QWebEngineView()
        browser.setPage(LockedWebPage(browser))
        browser.setHtml(BLOXY_HOME_HTML)
        
        # Connect Title Change for dynamic tab names
        browser.titleChanged.connect(lambda title, b=browser: self.update_tab_title(title, b))
        browser.urlChanged.connect(lambda q, b=browser: self.sync_and_filter(q, b))
        browser.loadFinished.connect(lambda _, b=browser: self.inject_logo(b))
        
        index = self.tabs.addTab(browser, "Bloxcy Home")
        self.tabs.setCurrentIndex(index)

    def update_tab_title(self, title, browser):
        idx = self.tabs.indexOf(browser)
        if idx != -1:
            # Shorten very long titles
            display_title = (title[:15] + '..') if len(title) > 15 else title
            self.tabs.setTabText(idx, display_title)

    def sync_and_filter(self, qurl, browser):
        url_str = qurl.toString()
        if browser == self.tabs.currentWidget(): self.url_bar.setText(url_str)
        is_bad = any(re.search(p, url_str.lower()) for p in HOSTILE_PATTERNS)
        if is_bad and not any(e in url_str.lower() for e in EDUCATIONAL_TERMS):
            browser.setHtml("<body style='background:#000;color:red;text-align:center;padding-top:20%;font-family:sans-serif;'><h1>ACCESS DENIED</h1></body>")
        if url_str.startswith("http"):
            self.history_list.insertItem(0, url_str)
            self.save_history()

    def navigate_to_url(self):
        u = self.url_bar.text().strip()
        
        # NEW: Wikipedia Shortcut (!w)
        if "!w" in u.lower():
            query = u.lower().replace("!w", "").strip()
            u = f"https://en.wikipedia.org/wiki/{query.capitalize()}"
        elif "." not in u or " " in u:
            u = f"https://www.google.com/search?q={u}&safe=active&ssui=on"
        elif not u.startswith("http"): u = "https://" + u
        
        self.tabs.currentWidget().setUrl(QUrl(u))

    def clear_history(self):
        confirm = QMessageBox.question(self, "System Purge", "Delete all local history?", QMessageBox.Yes | QMessageBox.No)
        if confirm == QMessageBox.Yes:
            self.history_list.clear()
            if os.path.exists(HISTORY_FILE): os.remove(HISTORY_FILE)

    def inject_logo(self, browser):
        if "google.com" in browser.url().toString() and os.path.exists(LOGO_FILE):
            with open(LOGO_FILE, "rb") as f: encoded = base64.b64encode(f.read()).decode()
            js = f"var img = document.querySelector('img[alt=\"Google\"]'); if(img) img.src = 'data:image/png;base64,{encoded}'; img.srcset = '';"
            browser.page().runJavaScript(js)

    def report_site(self):
        url = self.tabs.currentWidget().url().toString()
        with open(REPORTS_FILE, "a") as f: f.write(f"REPORT: {url}\n")
        QMessageBox.information(self, "Bloxcy System", "Site reported.")

    def save_history(self):
        data = [self.history_list.item(i).text() for i in range(min(self.history_list.count(), 100))]
        with open(HISTORY_FILE, "w") as f: json.dump(data, f)

    def load_history(self):
        if os.path.exists(HISTORY_FILE):
            try:
                with open(HISTORY_FILE, "r") as f: self.history_list.addItems(json.load(f))
            except: pass

# ===== 5. LOGIN INTERFACE =====
class LoginSystem(QWidget):
    def __init__(self):
        super().__init__()
        load_data()
        self.setWindowTitle("System Access")
        self.setFixedSize(450, 550)
        self.setStyleSheet(STYLESHEET)
        layout = QVBoxLayout()
        logo_label = QLabel("BLOXCY")
        logo_label.setStyleSheet("font-size: 50px; font-weight: 900; color: #ff6600;")
        logo_label.setAlignment(Qt.AlignCenter)
        self.user_input = QLineEdit(placeholderText="OPERATOR ID")
        self.pass_input = QLineEdit(placeholderText="SECURITY KEY")
        self.pass_input.setEchoMode(QLineEdit.Password)
        self.mail_input = QLineEdit(placeholderText="PARENT EMAIL")
        self.dob_input = QDateEdit(calendarPopup=True)
        self.dob_input.setDate(QDate.currentDate().addYears(-10))
        login_btn = QPushButton("INITIATE LOGIN")
        login_btn.clicked.connect(self.login)
        signup_btn = QPushButton("REGISTER NEW OPERATOR")
        signup_btn.setStyleSheet("background: #1a1a1a; color: #ff6600; border: 1px solid #ff6600;")
        signup_btn.clicked.connect(self.signup)
        layout.addWidget(logo_label); layout.addWidget(self.user_input)
        layout.addWidget(self.pass_input); layout.addWidget(self.mail_input)
        layout.addWidget(QLabel("BIRTH DATE:")); layout.addWidget(self.dob_input)
        layout.addWidget(login_btn); layout.addWidget(signup_btn)
        self.setLayout(layout)

    def login(self):
        u, p = self.user_input.text().strip(), self.pass_input.text().strip()
        if u in USER_DB and USER_DB[u]['pass'] == p:
            bday = datetime.strptime(USER_DB[u]['dob'], "%Y-%m-%d").date()
            if calculate_age(bday) >= 18:
                del USER_DB[u]; save_db()
                QMessageBox.information(self, "Bloxcy Farewell", "Account deleted (18+).")
                return
            self.start_browser()
        else: QMessageBox.warning(self, "ERROR", "Failed.")

    def signup(self):
        u, p, m = self.user_input.text().strip(), self.pass_input.text().strip(), self.mail_input.text().strip()
        dob = self.dob_input.date().toPyDate()
        if u and p and "@" in m:
            if calculate_age(dob) >= 18: return
            USER_DB[u] = {"pass": p, "mail": m, "dob": dob.strftime("%Y-%m-%d")}
            save_db(); self.start_browser()

    def start_browser(self):
        self.browser = BloxcyBrowser()
        self.browser.show(); self.close()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    login = LoginSystem()
    login.show()
    sys.exit(app.exec_())