from PyQt5.QtWidgets import QApplication
from PyQt5.QtWebEngineWidgets import QWebEngineView
import sys

app = QApplication(sys.argv)
view = QWebEngineView()
view.setHtml("<h1>Bloxcy Loaded</h1>")
view.show()
sys.exit(app.exec())
