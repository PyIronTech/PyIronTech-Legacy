import sys
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QLineEdit, QPushButton, QToolBar, 
                             QColorDialog, QMessageBox)
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtCore import QUrl
from PySide6.QtGui import QPalette, QColor

class RetroBloxcy(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Bloxcy Legacy Edition v1.0")
        self.resize(1024, 768)

        # --- CENTRAL WIDGET ---
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.layout = QVBoxLayout(self.central_widget)
        self.layout.setContentsMargins(2, 2, 2, 2)
        self.layout.setSpacing(0)

        # --- RETRO STYLE (Classic Windows Grey) ---
        self.base_style = """
            QMainWindow, QWidget { 
                background-color: #d4d0c8; 
                font-family: 'MS Sans Serif', 'Arial';
                font-size: 12px;
            }
            QLineEdit { 
                border: 2px inset #ffffff; 
                background-color: white; 
                padding: 3px; 
            }
            QPushButton { 
                border: 2px outset #ffffff; 
                background-color: #d4d0c8; 
                padding: 4px 10px; 
                min-width: 50px;
            }
            QPushButton:pressed { 
                border: 2px inset #ffffff; 
            }
            QToolBar { 
                background-color: #d4d0c8; 
                border-bottom: 1px solid #808080; 
                spacing: 5px;
            }
        """
        self.setStyleSheet(self.base_style)

        # --- BROWSER ENGINE ---
        self.browser = QWebEngineView()
        self.browser.setUrl(QUrl("https://www.google.com"))

        # --- NAVIGATION BAR ---
        self.nav_bar = QHBoxLayout()
        
        self.back_btn = QPushButton("Back")
        self.back_btn.clicked.connect(self.browser.back)
        
        self.fwd_btn = QPushButton("Next")
        self.fwd_btn.clicked.connect(self.browser.forward)
        
        self.refresh_btn = QPushButton("Refresh")
        self.refresh_btn.clicked.connect(self.browser.reload)

        self.url_bar = QLineEdit()
        self.url_bar.returnPressed.connect(self.navigate_to_url)
        
        self.go_btn = QPushButton("GO")
        self.go_btn.clicked.connect(self.navigate_to_url)

        self.nav_bar.addWidget(self.back_btn)
        self.nav_bar.addWidget(self.fwd_btn)
        self.nav_bar.addWidget(self.refresh_btn)
        self.nav_bar.addWidget(self.url_bar)
        self.nav_bar.addWidget(self.go_btn)

        # --- CUSTOM TOOLS BAR ---
        self.tools_bar = QHBoxLayout()
        
        self.color_btn = QPushButton("UI Color")
        self.color_btn.clicked.connect(self.change_ui_color)
        
        self.clear_history_btn = QPushButton("Wipe History")
        self.clear_history_btn.clicked.connect(self.clear_history)
        
        self.tools_bar.addWidget(self.color_btn)
        self.tools_bar.addWidget(self.clear_history_btn)
        self.tools_bar.addStretch() # Pushes buttons to the left

        # --- ADD TO MAIN LAYOUT ---
        self.layout.addLayout(self.nav_bar)
        self.layout.addLayout(self.tools_bar)
        self.layout.addWidget(self.browser)

        # Update URL bar when page changes
        self.browser.urlChanged.connect(self.update_url_text)

    def navigate_to_url(self):
        url = self.url_bar.text()
        if not url.startswith("http"):
            url = "http://" + url
        self.browser.setUrl(QUrl(url))

    def update_url_text(self, q):
        self.url_bar.setText(q.toString())

    def change_ui_color(self):
        # Pick a color and apply it to the retro theme
        color = QColorDialog.getColor()
        if color.isValid():
            hex_color = color.name()
            new_style = self.base_style.replace("#d4d0c8", hex_color)
            self.setStyleSheet(new_style)

    def clear_history(self):
        # Access the history object and nuke it
        history = self.browser.history()
        history.clear()
        
        # Also clear the browser cache for a total wipe
        self.browser.page().profile().clearHttpCache()
        
        QMessageBox.information(self, "Success", "Browsing history has been wiped clean!")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = RetroBloxcy()
    window.show()
    sys.exit(app.exec())