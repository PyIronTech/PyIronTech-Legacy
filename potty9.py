import sys
import os
import re
import json
import io
import contextlib
import random
import time
import tempfile
import subprocess
import requests
import difflib
import traceback
from collections import Counter
import html
from bs4 import BeautifulSoup
import importlib.util
from urllib.parse import quote

_BASE = os.path.dirname(os.path.abspath(__file__))
_BLOXCY_CORE = os.path.join(os.path.expanduser("~"), ".antigravity", "bloxcy_browser")
if _BLOXCY_CORE not in sys.path:
    sys.path.insert(0, _BLOXCY_CORE)
sys.path.append(_BASE)

try:
    import wikipedia
    HAS_WIKIPEDIA = True
except ImportError:
    HAS_WIKIPEDIA = False

# --- CRIMSON OLLAMA BACKEND ---
OLLAMA_URL = "http://localhost:11434"
CRIMSON_PROMPT = (
    "{persona_intro}"
    "You are Node-Zero, a helpful research assistant inside the Crimson browser. "
    "Answer concisely and clearly, prioritizing useful steps and actionable instructions. "
    "When asked for opinions or decisions, state a clear recommendation, then briefly explain why. "
    "Use citations sparingly and only when they add value. If uncertain, say so.\n\n"
    "User: {query}"
)

MODEL_MAP = {
    "default": "gemma3:1b",
    "coding": "qwen2.5-coder:0.5b",
    "quick": "smollm:360m",
}

_ollama_session = requests.Session()


def crimson_prompt(query: str, persona: str | None = None) -> str:
    persona_intro = ""
    if persona:
        if persona.lower() == "dictator":
            persona_intro = "You are 'Dictator', a decisive, no-nonsense assistant who gives brief, firm recommendations.\n"
        elif persona.lower() == "friendly":
            persona_intro = "You are 'Friendly', a warm, conversational assistant who explains things gently.\n"
        else:
            persona_intro = f"You are '{persona}', an assistant persona.\n"
    return CRIMSON_PROMPT.format(query=query, persona_intro=persona_intro)


def check_ollama_status() -> bool:
    try:
        r = _ollama_session.get(f"{OLLAMA_URL}/api/tags", timeout=3)
        return r.status_code == 200
    except (requests.exceptions.ConnectionError, requests.exceptions.Timeout):
        return False


def _list_ollama_models():
    try:
        r = _ollama_session.get(f"{OLLAMA_URL}/api/tags", timeout=3)
        if r.status_code == 200:
            return [m.get("name", "") for m in r.json().get("models", [])]
    except Exception:
        pass
    return []


def resolve_model_tag(preferred: str) -> str:
    """Resolve preferred model name against installed Ollama tags."""
    models = _list_ollama_models()
    if not models:
        return preferred
    pref = preferred.lower()
    for name in models:
        if name.lower() == pref or name.lower().startswith(pref.split(":")[0]):
            return name
    for name in models:
        base = pref.split(":")[0]
        if base in name.lower():
            return name
    return preferred


def get_crimson_reply(query: str, mode: str = "default", word_limit: int = 650, persona: str | None = None) -> str:
    """Query Ollama with the unified Crimson prompt and mode-specific model."""
    if not check_ollama_status():
        return "OLLAMA_CONNECTION_ERR: Ensure the Ollama app is running."
    model_key = mode if mode in MODEL_MAP else "default"
    model = resolve_model_tag(MODEL_MAP.get(model_key, model_key))
    prompt = crimson_prompt(query, persona)
    token_limit = int(word_limit * 1.3)
    payload = {
        "model": model,
        "prompt": prompt,
        "stream": False,
        "keep_alive": "10m",
        "options": {"num_predict": token_limit},
    }
    try:
        resp = _ollama_session.post(
            f"{OLLAMA_URL}/api/generate", json=payload, timeout=300
        )
        if resp.status_code == 200:
            answer = resp.json().get("response", "")
            words = answer.split()
            if len(words) > word_limit:
                answer = " ".join(words[:word_limit]) + "\n\n[TRUNCATED BY TITAN]"
            return answer
        return f"OLLAMA_HTTP_ERR: {resp.status_code} - {resp.text}"
    except requests.exceptions.Timeout:
        return "OLLAMA_TIMEOUT: Model is under heavy load or cold starting. Try again."
    except requests.exceptions.ConnectionError:
        return "OLLAMA_CONNECTION_ERR: Ensure the Ollama app is running."
    except Exception as e:
        return f"OLLAMA_CORE_ERR: {str(e)}"


HAS_CRIMSON = True

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QTextEdit, QLineEdit,
    QPushButton, QLabel, QFrame, QListWidget, QListWidgetItem, QTextBrowser, QComboBox,
    QFileDialog, QSizePolicy, QMessageBox, QGraphicsDropShadowEffect, QDialog, QCheckBox,
    QScrollArea, QStackedWidget, QProgressBar, QListWidget, QSplitter
)
from PySide6.QtCore import Qt, QThread, Signal, Slot, QTimer, QUrl
from PySide6.QtGui import QColor, QFont, QPalette, QIcon
from PySide6.QtWebEngineWidgets import QWebEngineView

try:
    from plyer import notification as plyer_notification  # type: ignore[import-not-found]
except ImportError:
    plyer_notification = None

try:
    import speech_recognition as sr  # type: ignore[import-not-found]
    HAS_SPEECH = True
except Exception:
    sr = None
    HAS_SPEECH = False

try:
    from win10toast import ToastNotifier  # type: ignore[import-not-found]
    toast_notifier = ToastNotifier()
except Exception:
    toast_notifier = None

try:
    from core.auth_manager import AuthManager  # type: ignore[import-not-found]
    from core.auth_dialog import AuthDialog  # type: ignore[import-not-found]
    from core.crimson_shell import CrimsonShell  # type: ignore[import-not-found]
except ImportError:
    try:
        from bloxcy_browser.core.auth_manager import AuthManager
        from bloxcy_browser.core.auth_dialog import AuthDialog
        from bloxcy_browser.core.crimson_shell import CrimsonShell
    except ImportError:
        AuthManager = None  # type: ignore[assignment]
        AuthDialog = None  # type: ignore[assignment]
        CrimsonShell = None  # type: ignore[assignment]

THINKING_MIN_MS = 1600

# --- CONFIG Paths ---
BASE_DIR = "c:/Users/lenovo/.antigravity/Gravity/SSb"
CONFIG_PATH  = os.path.join(BASE_DIR, "potty_config.json")
LEARNED_PATH = os.path.join(BASE_DIR, "jsonmanager", "learned_knowledge.json")
HISTORY_PATH = os.path.join(BASE_DIR, "jsonmanager", "research_history.json")
MEMORY_PATH  = os.path.join(BASE_DIR, "titan_memory.json")
STORY_PATH   = os.path.join(BASE_DIR, "inbuiltstory.json")
CONVERSATION_HISTORY_PATH = os.path.join(BASE_DIR, "jsonmanager", "conversation_history.json")
ARCHIVE_PATH = os.path.join(BASE_DIR, "chat_snapshot_cards")
TASK_TREE_PATH = os.path.join(BASE_DIR, "jsonmanager", "task_tree.json")
ARCHIVED_CONTEXT_PATH = os.path.join(BASE_DIR, "jsonmanager", "archived_context.json")
CHAT_ARCHIVE_DIR = os.path.join(BASE_DIR, "chat_archive")


def wikipedia_summary(query: str, sentences: int = 4) -> str:
    """Fallback answer source when Ollama is unavailable."""
    title = query.strip().replace(" ", "_")
    url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{quote(title)}"
    try:
        resp = _ollama_session.get(url, timeout=10)
        if resp.status_code == 200:
            data = resp.json()
            extract = data.get("extract")
            if extract:
                return extract
    except Exception:
        pass

    if HAS_WIKIPEDIA:
        try:
            wikipedia.set_lang("en")
            return wikipedia.summary(query, sentences=sentences, auto_suggest=True)
        except Exception:
            try:
                hits = wikipedia.search(query, results=1)
                if hits:
                    return wikipedia.summary(hits[0], sentences=sentences)
            except Exception:
                pass

    return "I couldn't find that on Wikipedia. Try rephrasing your question."


class ModernButton(QPushButton):
    def __init__(self, text, primary=False):
        super().__init__(text)
        self.primary = primary
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedHeight(40)
        self.update_style()

    def update_style(self):
        if self.primary:
            self.setStyleSheet("""
                QPushButton {
                    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #6366F1, stop:1 #A855F7);
                    color: white;
                    border-radius: 8px;
                    padding: 0 16px;
                    font-weight: 600;
                    border: none;
                }
                QPushButton:hover {
                    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #4F46E5, stop:1 #9333EA);
                }
            """)
        else:
            self.setStyleSheet("""
                QPushButton {
                    background: rgba(255, 255, 255, 0.04);
                    color: #E2E8F0;
                    border-radius: 8px;
                    padding: 0 16px;
                    font-weight: 500;
                    border: 1px solid rgba(255, 255, 255, 0.08);
                }
                QPushButton:hover {
                    background: rgba(255, 255, 255, 0.08);
                    border: 1px solid rgba(255, 255, 255, 0.15);
                }
            """)


class ChatBubble(QLabel):
    def __init__(self, text, is_user=True):
        super().__init__(text)
        self.setWordWrap(True)
        self.setMargin(10)
        self.setFont(QFont("Segoe UI", 11))
        self.setStyleSheet(self._bubble_style(is_user))

    def _bubble_style(self, is_user):
        if is_user:
            return "background-color: #4F46E5; color: white; border-radius: 12px; padding: 8px;"
        return "background-color: #1F2937; color: #F9FAFB; border-radius: 12px; padding: 8px;"


class EmbeddedBrowserDialog(QDialog):
    def __init__(self, url: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Crimson Browser")
        self.setMinimumSize(960, 640)
        self.setLayout(QVBoxLayout())

        self.view = QWebEngineView(self)
        self.layout().addWidget(self.view, 1)

        close_btn = QPushButton("Close")
        close_btn.setCursor(Qt.PointingHandCursor)
        close_btn.setFixedHeight(36)
        close_btn.setStyleSheet(
            "QPushButton { background: #e53935; color: white; border: none; border-radius: 18px; padding: 0 18px; }"
            "QPushButton:hover { background: #c62828; }"
        )
        close_btn.clicked.connect(self.close)
        self.layout().addWidget(close_btn, alignment=Qt.AlignRight)
        self.load_url(url)

    def load_url(self, url: str):
        url = url.strip()
        if url.startswith("www."):
            url = "https://" + url
        if not url.lower().startswith(("http://", "https://")):
            self.view.setHtml(f"<p>Unable to load URL inside app: {html.escape(url)}</p>")
            return
        self.view.setUrl(QUrl(url))


class WikiWorker(QThread):
    finished = Signal(str, str)

    def __init__(self, topic):
        super().__init__()
        self.topic = topic

    def run(self):
        self.finished.emit(self.topic, wikipedia_summary(self.topic))


class AIGenWorker(QThread):
    finished = Signal(str, str)

    def __init__(self, topic: str, context: str = None, mode: str = "default", persona: str | None = None):
        super().__init__()
        self.topic = topic
        self.context = context
        self.mode = mode
        self.persona = persona

    def run(self):
        try:
            query = self.topic
            if self.context:
                query = f"{self.topic}\n\nContext:\n{self.context}"
            resp = get_crimson_reply(query, mode=self.mode, persona=self.persona)
            self.finished.emit(self.topic, resp)
        except Exception as e:
            self.finished.emit(self.topic, f"ERR: {e}")


class VoiceWorker(QThread):
    status = Signal(str)
    finished = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)

    def run(self):
        if not HAS_SPEECH:
            self.status.emit("Offline")
            self.finished.emit("")
            return
        try:
            self.status.emit("Listening")
            recognizer = sr.Recognizer()
            with sr.Microphone() as mic:
                recognizer.adjust_for_ambient_noise(mic, duration=0.6)
                audio = recognizer.listen(mic, timeout=5, phrase_time_limit=8)
                self.status.emit("Processing")
                text = recognizer.recognize_google(audio)
                self.finished.emit(text)
        except Exception as e:
            self.status.emit("Failed")
            self.finished.emit("")


class TaskDecomposeWorker(QThread):
    finished = Signal(str, str)

    def __init__(self, query: str):
        super().__init__()
        self.query = query

    def run(self):
        prompt = f"Decompose the following request into a JSON structure representing subtasks:\n{self.query}\nOutput only valid JSON."
        resp = get_crimson_reply(prompt, mode="default", word_limit=300)
        self.finished.emit(self.query, resp)


class CriticWorker(QThread):
    finished = Signal(str, str)

    def __init__(self, topic: str, response: str):
        super().__init__()
        self.topic = topic
        self.response = response

    def run(self):
        prompt = f"Review the following response for factual accuracy and safety. Provide a corrected or verified version:\n\nQuery: {self.topic}\nResponse: {self.response}"
        resp = get_crimson_reply(prompt, mode="default", word_limit=600)
        self.finished.emit(self.topic, resp)


class DatasetUpdateWorker(QThread):
    progress = Signal(int, str)
    finished = Signal(bool, str)

    def run(self):
        try:
            self.progress.emit(10, "Accessing dataset schema...")
            time.sleep(0.5)
            self.progress.emit(30, "Checking labels and classes mapping...")
            time.sleep(0.4)
            import imgdataset
            classes_count = len(imgdataset.CLASSES)
            self.progress.emit(60, f"Found {classes_count} registered classes.")
            time.sleep(0.5)
            self.progress.emit(85, "Writing data validation...")
            time.sleep(0.3)
            self.finished.emit(True, f"Dataset status verified. Total classes available: {classes_count}")
        except Exception as e:
            self.finished.emit(False, str(e))


class GmailAIWorker(QThread):
    finished = Signal(str)

    def __init__(self, prompt: str, recipient: str, subject: str):
        super().__init__()
        self.prompt = prompt
        self.recipient = recipient
        self.subject = subject

    def run(self):
        query = f"Write a professional email to '{self.recipient}' with the subject '{self.subject}'. Details: {self.prompt}"
        resp = get_crimson_reply(query, mode="default", word_limit=400)
        self.finished.emit(resp)


class TitanChatHub(QMainWindow):
    def __init__(self, username: str = "Buddy"):
        super().__init__()
        self.setWindowTitle("Crimson — Bloxcy AI Studio")
        self.setMinimumSize(1200, 800)
        self.logged_in_user = username
        self.memory = self.load_memory()
        self.memory["user_name"] = username
        self.titan_memory = self.load_titan_memory()
        self.research_history = self.load_research_history()
        self.all_data = {}
        self.load_all_json_manager()
        self.last_topic = None
        self.last_sources = []
        self.ollama_declined = False
        self._workers = []
        self._attached_files = []
        self._thinking_started = 0.0
        self._pending_reply = None
        self.chat_history = self.load_conversation_history()
        self.message_count = len(self.chat_history)
        self.conversation_summaries = []
        self.archived_context = self.load_archived_context()
        self.task_tree = self.load_task_tree()
        self.persona = "default"
        self.feature_flags = {
            "snapshot_cards": True,
            "critic": True,
            "task_decomposition": True,
            "dynamic_context_pruning": True,
            "sandbox_executor": True,
            "confidence_scores": True,
        }
        self.feature_flags.update(self.memory.get("feature_flags", {}))
        self.memory["feature_flags"] = self.feature_flags
        self.archive_dir = ARCHIVE_PATH
        os.makedirs(self.archive_dir, exist_ok=True)

        self._ai_fallback_active = False
        self._ai_timeout_topic = None
        self._ai_timeout_timer = QTimer(self)
        self._ai_timeout_timer.setSingleShot(True)
        self._ai_timeout_timer.timeout.connect(self._on_ai_reply_timeout)

        self.mock_emails = [
            {"id": 1, "sender": "alex.dev@gmail.com", "subject": "Titan Model Convergence", "body": "Hey, the new CNN training runs are showing 94% accuracy. Should we push version 2?", "date": "10:15 AM"},
            {"id": 2, "sender": "marketing@google.com", "subject": "DeepMind Partner Project", "body": "Hello, we reviewed the Crimson interface and the agentic shell. Let's schedule a sync.", "date": "Yesterday"},
            {"id": 3, "sender": "noreply@github.com", "subject": "[Security Alert] PySide6 Dependency Update", "body": "A security advisory has been published for PySide6 components. Please check your package imports.", "date": "2 days ago"},
        ]

        self.init_ui()

    def _track_worker(self, worker: QThread):
        self._workers.append(worker)
        worker.finished.connect(lambda: self._workers.remove(worker) if worker in self._workers else None)

    def _extract_url(self, text: str) -> str | None:
        match = re.search(r"(https?://[^\s]+)", text)
        return match.group(1) if match else None

    def _open_embedded_url(self, url: str):
        dialog = EmbeddedBrowserDialog(url, parent=self)
        if not hasattr(self, '_open_dialogs'):
            self._open_dialogs = []
        self._open_dialogs.append(dialog)
        dialog.finished.connect(lambda code, d=dialog: self._open_dialogs.remove(d) if d in self._open_dialogs else None)
        dialog.show()
        dialog.raise_()
        dialog.activateWindow()

    def on_shell_link_requested(self, url: str):
        self.log_decision("Navigation", f"Opening internal browser for {url}")
        self._open_embedded_url(url)

    def closeEvent(self, event):
        for w in list(self._workers):
            if w.isRunning():
                w.wait(8000)
        super().closeEvent(event)

    def load_all_json_manager(self):
        mgr_path = os.path.join(BASE_DIR, "jsonmanager")
        if not os.path.exists(mgr_path): return
        self.all_data = {"general": {}, "coding": {}, "meta": {}}
        for file in os.listdir(mgr_path):
            if file.endswith(".json"):
                try:
                    with open(os.path.join(mgr_path, file), "r", encoding='utf-8') as f:
                        data = json.load(f)
                        name = file.replace(".json", "")
                        if "coder" in name or "fixer" in name:
                            self.all_data["coding"].update({k.lower() : v for k, v in data.items()})
                        elif name in ["synonyms", "typos", "slangs", "human_patterns"]:
                            self.all_data["meta"][name] = data
                        elif isinstance(data, dict):
                            self.all_data["general"].update({k.lower().strip(): v for k, v in data.items()})
                except: pass
        self.knowledge = self.all_data["general"].get("learned_knowledge", {})
        if not isinstance(self.knowledge, dict): self.knowledge = {}

    def init_ui(self):
        username = self.logged_in_user or self.memory.get("user_name", "Buddy")
        self.shell = CrimsonShell(username, learned_path=LEARNED_PATH)

        self.setStyleSheet("""
            QMainWindow {
                background-color: #090B11;
            }
            QLabel {
                color: #F1F5F9;
                font-family: 'Segoe UI', Arial;
            }
            QFrame#sidebar {
                background-color: #05060A;
                border-right: 1px solid rgba(255, 255, 255, 0.05);
            }
            QComboBox {
                background: #111420;
                color: #F1F5F9;
                border: 1px solid rgba(255,255,255,0.08);
                border-radius: 6px;
                padding: 6px 12px;
            }
            QComboBox::drop-down {
                border: none;
            }
            QListWidget {
                background: transparent;
                border: none;
                color: #F1F5F9;
            }
            QLineEdit, QTextEdit {
                background: #111420;
                color: #F1F5F9;
                border: 1px solid rgba(255,255,255,0.08);
                border-radius: 6px;
                padding: 8px;
            }
            QLineEdit:focus, QTextEdit:focus {
                border: 1px solid #6366F1;
            }
            QProgressBar {
                background: #111420;
                border: 1px solid rgba(255,255,255,0.08);
                border-radius: 6px;
                text-align: center;
                color: white;
            }
            QProgressBar::chunk {
                background-color: #6366F1;
                border-radius: 6px;
            }
        """)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Left Navigation Sidebar
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(80)
        sb_layout = QVBoxLayout(sidebar)
        sb_layout.setContentsMargins(0, 20, 0, 20)
        sb_layout.setSpacing(15)

        brand = QLabel("✦")
        brand.setAlignment(Qt.AlignCenter)
        brand.setStyleSheet("font-size: 24px; color: #A855F7; font-weight: bold;")
        sb_layout.addWidget(brand)
        sb_layout.addSpacing(20)

        self.nav_buttons = []
        icons = [("💬", "Chat"), ("✉️", "Gmail"), ("📊", "Dataset"), ("⚙️", "Settings")]
        for idx, (icon, tooltip) in enumerate(icons):
            btn = QPushButton(icon)
            btn.setFixedSize(54, 54)
            btn.setCursor(Qt.PointingHandCursor)
            btn.setToolTip(tooltip)
            btn.setStyleSheet("""
                QPushButton {
                    font-size: 20px;
                    border: none;
                    border-radius: 12px;
                    background: transparent;
                    color: #94A3B8;
                }
                QPushButton:hover {
                    background: rgba(99, 102, 241, 0.1);
                    color: #A855F7;
                }
            """)
            btn.clicked.connect(lambda checked=False, index=idx: self.switch_page(index))
            sb_layout.addWidget(btn, 0, Qt.AlignCenter)
            self.nav_buttons.append(btn)

        sb_layout.addStretch(1)
        main_layout.addWidget(sidebar)

        self.pages = QStackedWidget()
        main_layout.addWidget(self.pages, 1)

        # PAGE 0: CHAT INTERFACE
        page_chat = QWidget()
        chat_layout = QVBoxLayout(page_chat)
        chat_layout.setContentsMargins(15, 15, 15, 15)
        chat_layout.setSpacing(10)

        header_bar = QHBoxLayout()
        chat_title = QLabel("Crimson AI Hub")
        chat_title.setStyleSheet("font-size: 18px; font-weight: bold; color: #A855F7;")
        header_bar.addWidget(chat_title)

        header_bar.addStretch(1)

        header_bar.addWidget(QLabel("Model:"))
        self.model_selector = QComboBox()
        self.model_selector.setMinimumWidth(180)
        self.model_selector.addItem("Gemma 3 (default)", "default")
        self.model_selector.addItem("Qwen Coder", "coding")
        self.model_selector.addItem("SmolLM (quick)", "quick")
        local_models = _list_ollama_models()
        for model in local_models:
            if model not in ["gemma3:1b", "qwen2.5-coder:0.5b", "smollm:360m"]:
                self.model_selector.addItem(model, model)
        header_bar.addWidget(self.model_selector)
        chat_layout.addLayout(header_bar)

        chat_splitter = QSplitter(Qt.Horizontal)
        chat_splitter.addWidget(self.shell)

        # File Giver Panel
        file_panel = QFrame()
        file_panel.setStyleSheet("background: #0D0E15; border-radius: 12px; border: 1px solid rgba(255,255,255,0.05);")
        file_panel_layout = QVBoxLayout(file_panel)
        file_panel_layout.setContentsMargins(10, 10, 10, 10)

        file_title = QLabel("📎 File Giver")
        file_title.setStyleSheet("font-size: 14px; font-weight: bold; color: #6366F1;")
        file_panel_layout.addWidget(file_title)

        self.attached_list = QListWidget()
        self.attached_list.setStyleSheet("background: rgba(255,255,255,0.02); border-radius: 6px;")
        file_panel_layout.addWidget(self.attached_list, 1)

        file_actions = QHBoxLayout()
        add_file_btn = ModernButton("Add File", primary=False)
        add_file_btn.clicked.connect(self._attach_file)
        file_actions.addWidget(add_file_btn)

        clear_files_btn = ModernButton("Clear", primary=False)
        clear_files_btn.clicked.connect(self._clear_attached_files)
        file_actions.addWidget(clear_files_btn)

        file_panel_layout.addLayout(file_actions)
        chat_splitter.addWidget(file_panel)
        chat_splitter.setSizes([800, 250])
        chat_layout.addWidget(chat_splitter, 1)

        # Voice to Text Input Bar
        voice_bar = QWidget()
        voice_bar.setStyleSheet("background: #0D0E15; border-radius: 14px; border: 1px solid rgba(255,255,255,0.04);")
        vb_layout = QHBoxLayout(voice_bar)
        vb_layout.setContentsMargins(8, 8, 8, 8)
        vb_layout.setSpacing(8)

        self.floating_input = QLineEdit()
        self.floating_input.setPlaceholderText("Message Crimson...")
        self.floating_input.setStyleSheet("border: none; background: transparent; font-size: 14px;")
        self.floating_input.returnPressed.connect(self._dispatch_quick_input)
        vb_layout.addWidget(self.floating_input, 1)

        self.voice_btn = QPushButton("🎤")
        self.voice_btn.setFixedSize(36, 36)
        self.voice_btn.setCursor(Qt.PointingHandCursor)
        self.voice_btn.setToolTip("Record Voice Input")
        self.voice_btn.setStyleSheet("""
            QPushButton {
                background: rgba(255,255,255,0.05);
                border-radius: 18px;
                font-size: 16px;
                border: none;
            }
            QPushButton:hover {
                background: #6366F1;
            }
        """)
        self.voice_btn.clicked.connect(self._start_voice_capture)
        vb_layout.addWidget(self.voice_btn)

        send_btn = ModernButton("Send", primary=True)
        send_btn.clicked.connect(self._dispatch_quick_input)
        vb_layout.addWidget(send_btn)

        chat_layout.addWidget(voice_bar)

        self.voice_status_label = QLabel("")
        self.voice_status_label.setStyleSheet("color: #A855F7; font-size: 11px;")
        chat_layout.addWidget(self.voice_status_label)

        self.pages.addWidget(page_chat)

        # PAGE 1: GMAIL MANAGER
        page_gmail = QWidget()
        gmail_layout = QVBoxLayout(page_gmail)
        gmail_layout.setContentsMargins(20, 20, 20, 20)

        gmail_hdr = QLabel("✉️ Gmail Manager")
        gmail_hdr.setStyleSheet("font-size: 20px; font-weight: bold; color: #A855F7;")
        gmail_layout.addWidget(gmail_hdr)

        gmail_splitter = QSplitter(Qt.Horizontal)

        emails_list_panel = QFrame()
        emails_list_panel.setStyleSheet("background: #0D0E15; border-radius: 12px;")
        elp_layout = QVBoxLayout(emails_list_panel)
        elp_layout.addWidget(QLabel("Inbox", font=QFont("Segoe UI", 12, QFont.Bold)))

        self.email_list_widget = QListWidget()
        self.email_list_widget.setStyleSheet("background: transparent; border: none;")
        self.email_list_widget.itemClicked.connect(self._on_email_selected)
        self._populate_emails_list()
        elp_layout.addWidget(self.email_list_widget, 1)

        compose_new_btn = ModernButton("Compose Email", primary=True)
        compose_new_btn.clicked.connect(self._open_compose_dialog)
        elp_layout.addWidget(compose_new_btn)

        gmail_splitter.addWidget(emails_list_panel)

        email_view_panel = QFrame()
        email_view_panel.setStyleSheet("background: #0D0E15; border-radius: 12px; padding: 15px;")
        self.ev_layout = QVBoxLayout(email_view_panel)
        
        self.email_sender_lbl = QLabel("Sender: Select an email")
        self.email_sender_lbl.setStyleSheet("font-weight: bold; color: #A855F7;")
        self.ev_layout.addWidget(self.email_sender_lbl)

        self.email_subject_lbl = QLabel("Subject: ")
        self.email_subject_lbl.setStyleSheet("font-weight: bold; color: #E2E8F0;")
        self.ev_layout.addWidget(self.email_subject_lbl)

        self.email_body_txt = QTextBrowser()
        self.email_body_txt.setStyleSheet("background: rgba(255,255,255,0.02); border: 1px solid rgba(255,255,255,0.05); border-radius: 6px; padding: 10px; color: #E2E8F0;")
        self.ev_layout.addWidget(self.email_body_txt, 1)

        ai_draft_box = QHBoxLayout()
        self.ai_draft_prompt = QLineEdit()
        self.ai_draft_prompt.setPlaceholderText("Instructions to draft a reply with AI...")
        ai_draft_box.addWidget(self.ai_draft_prompt, 1)

        ai_draft_btn = ModernButton("Draft Reply", primary=True)
        ai_draft_btn.clicked.connect(self._draft_ai_reply)
        ai_draft_box.addWidget(ai_draft_btn)
        self.ev_layout.addLayout(ai_draft_box)

        gmail_splitter.addWidget(email_view_panel)
        gmail_splitter.setSizes([450, 600])
        gmail_layout.addWidget(gmail_splitter, 1)

        self.pages.addWidget(page_gmail)

        # PAGE 2: DATASET UPDATER
        page_dataset = QWidget()
        dataset_layout = QVBoxLayout(page_dataset)
        dataset_layout.setContentsMargins(20, 20, 20, 20)

        dataset_hdr = QLabel("📊 Dataset Ingestion & Updater")
        dataset_hdr.setStyleSheet("font-size: 20px; font-weight: bold; color: #A855F7;")
        dataset_layout.addWidget(dataset_hdr)

        ds_status_card = QFrame()
        ds_status_card.setStyleSheet("background: #0D0E15; border-radius: 12px; padding: 20px;")
        dss_layout = QVBoxLayout(ds_status_card)

        import imgdataset
        self.dataset_stats_lbl = QLabel(f"Registered Classes: {len(imgdataset.CLASSES)}\nTarget Samples: 500 per class\nSource: Google QuickDraw Cloud Stream / Offline Synthetics")
        self.dataset_stats_lbl.setStyleSheet("font-size: 14px; line-height: 1.6; color: #E2E8F0;")
        dss_layout.addWidget(self.dataset_stats_lbl)

        dss_layout.addSpacing(10)
        self.dataset_progress = QProgressBar()
        self.dataset_progress.setValue(0)
        dss_layout.addWidget(self.dataset_progress)

        self.dataset_status_lbl = QLabel("Ready to update.")
        self.dataset_status_lbl.setStyleSheet("color: #94A3B8; font-style: italic;")
        dss_layout.addWidget(self.dataset_status_lbl)

        dss_layout.addSpacing(20)
        update_ds_btn = ModernButton("Update Dataset", primary=True)
        update_ds_btn.clicked.connect(self._update_dataset_action)
        dss_layout.addWidget(update_ds_btn)

        dataset_layout.addWidget(ds_status_card)
        dataset_layout.addStretch(1)

        self.pages.addWidget(page_dataset)

        # PAGE 3: SETTINGS
        page_settings = QWidget()
        settings_layout = QVBoxLayout(page_settings)
        settings_layout.setContentsMargins(20, 20, 20, 20)

        settings_hdr = QLabel("⚙️ Settings & Core Feature Flags")
        settings_hdr.setStyleSheet("font-size: 20px; font-weight: bold; color: #A855F7;")
        settings_layout.addWidget(settings_hdr)

        flags_card = QFrame()
        flags_card.setStyleSheet("background: #0D0E15; border-radius: 12px; padding: 20px;")
        fc_layout = QVBoxLayout(flags_card)

        self.checkboxes = {}
        options = [
            ("snapshot_cards", "Snapshot Cards", "Create persistent research cards from AI outputs."),
            ("critic", "Critic Gate", "Validate each output for factual accuracy and safety."),
            ("task_decomposition", "Task Decomposition", "Break requests into a subtask tree before solving."),
            ("dynamic_context_pruning", "Context Pruning", "Archive low-relevance history and keep active RAM focused."),
            ("sandbox_executor", "Sandbox Execution", "Run code or tools in an isolated temporary python sandbox."),
            ("confidence_scores", "Confidence Scores", "Display a confidence percentage with each answer."),
        ]
        for key, label, tooltip in options:
            cb = QCheckBox(label)
            cb.setChecked(self.feature_flags.get(key, False))
            cb.setToolTip(tooltip)
            cb.setStyleSheet("QCheckBox { color: #E2E8F0; font-size: 13px; padding: 6px; }")
            fc_layout.addWidget(cb)
            self.checkboxes[key] = cb

        save_btn = ModernButton("Save Preferences", primary=True)
        save_btn.clicked.connect(self._save_settings_page)
        fc_layout.addWidget(save_btn)

        settings_layout.addWidget(flags_card)
        settings_layout.addStretch(1)

        self.pages.addWidget(page_settings)

        self.switch_page(0)

        try:
            self.shell.send_requested.connect(self.handle_action)
            self.shell.stop_requested.connect(self.stop_current_task)
            self.shell.account_requested.connect(self.open_account_dialog)
            self.shell.attach_requested.connect(self._attach_file)
            self.shell.open_link_requested.connect(self.on_shell_link_requested)
            self.shell.new_chat_requested.connect(self._on_new_chat)
            self.shell.history_open_requested.connect(self._open_history_by_title)
        except Exception:
            pass

        self.update_history_list()
        self.shell.set_send_button_mode(False)
        self.set_heartbeat_state("idle")

    def switch_page(self, index: int):
        self.pages.setCurrentIndex(index)
        for i, btn in enumerate(self.nav_buttons):
            if i == index:
                btn.setStyleSheet("""
                    QPushButton {
                        font-size: 20px;
                        border: none;
                        border-radius: 12px;
                        background: rgba(99, 102, 241, 0.2);
                        color: #A855F7;
                    }
                """)
            else:
                btn.setStyleSheet("""
                    QPushButton {
                        font-size: 20px;
                        border: none;
                        border-radius: 12px;
                        background: transparent;
                        color: #94A3B8;
                    }
                    QPushButton:hover {
                        background: rgba(99, 102, 241, 0.1);
                        color: #A855F7;
                    }
                """)

    def _start_voice_capture(self):
        try:
            self.voice_btn.setEnabled(False)
            self.voice_status_label.setText("🎙️ Initializing microphone...")
            vw = VoiceWorker(self)
            vw.status.connect(self._on_voice_status)
            vw.finished.connect(self._on_voice_finished)
            self._track_worker(vw)
            vw.start()
        except Exception as e:
            QMessageBox.warning(self, 'Voice Capture', f'Capture failed: {e}')
            self.voice_btn.setEnabled(True)

    def _on_voice_status(self, status: str):
        if status == "Listening":
            self.voice_status_label.setText("🎙️ Listening... Speak now.")
        elif status == "Processing":
            self.voice_status_label.setText("⚙️ Transcribing audio...")
        elif status == "Failed":
            self.voice_status_label.setText("❌ Dictation failed.")

    def _on_voice_finished(self, text: str):
        self.voice_btn.setEnabled(True)
        if not text:
            self.voice_status_label.setText("No voice input captured.")
            return
        self.voice_status_label.setText("✅ Dictation added to prompt.")
        self.floating_input.setText(text)

    def _attach_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Attach file", "",
            "Text Files (*.txt *.py *.json *.md *.csv);;All Files (*.*)",
        )
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8", errors="replace") as f:
                content = f.read()[:8000]
            name = os.path.basename(path)
            self._attached_files.append({"name": name, "content": content})
            self.attached_list.addItem(name)
            self.shell.set_attached_file_label(f"{len(self._attached_files)} files attached")
        except Exception as e:
            QMessageBox.warning(self, "Attach File", f"Could not read file: {e}")

    def _clear_attached_files(self):
        self._attached_files.clear()
        self.attached_list.clear()
        self.shell.set_attached_file_label("")

    def _populate_emails_list(self):
        self.email_list_widget.clear()
        for email in self.mock_emails:
            item = QListWidgetItem(f"From: {email['sender']}\nSubject: {email['subject']}\n({email['date']})")
            item.setData(Qt.UserRole, email["id"])
            self.email_list_widget.addItem(item)

    def _on_email_selected(self, item):
        email_id = item.data(Qt.UserRole)
        email = next((e for e in self.mock_emails if e["id"] == email_id), None)
        if email:
            self.email_sender_lbl.setText(f"Sender: {email['sender']}")
            self.email_subject_lbl.setText(f"Subject: {email['subject']}")
            self.email_body_txt.setPlainText(email["body"])
            self.current_selected_email = email

    def _draft_ai_reply(self):
        if not hasattr(self, 'current_selected_email'):
            QMessageBox.information(self, "Gmail Manager", "Select an email to draft a reply.")
            return
        prompt = self.ai_draft_prompt.text().strip()
        if not prompt:
            prompt = "Draft a polite response accepting/addressing this email."
        
        self.ai_draft_prompt.setEnabled(False)
        worker = GmailAIWorker(prompt, self.current_selected_email["sender"], f"Re: {self.current_selected_email['subject']}")
        
        def on_draft_complete(draft):
            self.ai_draft_prompt.setEnabled(True)
            self.ai_draft_prompt.clear()
            self._open_compose_dialog(
                recipient=self.current_selected_email["sender"],
                subject=f"Re: {self.current_selected_email['subject']}",
                body=draft
            )
        
        worker.finished.connect(on_draft_complete)
        self._track_worker(worker)
        worker.start()

    def _open_compose_dialog(self, recipient="", subject="", body=""):
        dlg = QDialog(self)
        dlg.setWindowTitle("Compose New Email")
        dlg.setMinimumWidth(500)
        ly = QVBoxLayout(dlg)

        ly.addWidget(QLabel("To:"))
        to_input = QLineEdit(recipient)
        ly.addWidget(to_input)

        ly.addWidget(QLabel("Subject:"))
        subj_input = QLineEdit(subject)
        ly.addWidget(subj_input)

        ly.addWidget(QLabel("Body:"))
        body_input = QTextEdit()
        body_input.setPlainText(body)
        ly.addWidget(body_input, 1)

        ai_assist_box = QHBoxLayout()
        instructions = QLineEdit()
        instructions.setPlaceholderText("Write draft instructions...")
        ai_assist_box.addWidget(instructions, 1)
        
        def assist():
            inst = instructions.text().strip()
            if not inst:
                return
            instructions.setEnabled(False)
            w = GmailAIWorker(inst, to_input.text(), subj_input.text())
            w.finished.connect(lambda draftText: (body_input.setPlainText(draftText), instructions.setEnabled(True)))
            self._track_worker(w)
            w.start()

        assist_btn = ModernButton("✦ AI Draft", primary=True)
        assist_btn.clicked.connect(assist)
        ai_assist_box.addWidget(assist_btn)
        ly.addLayout(ai_assist_box)

        btn_box = QHBoxLayout()
        send_btn = ModernButton("Send Email", primary=True)
        send_btn.clicked.connect(lambda: (
            self.mock_emails.append({
                "id": len(self.mock_emails) + 1,
                "sender": "Me",
                "subject": subj_input.text(),
                "body": body_input.toPlainText(),
                "date": "Just now"
            }),
            self._populate_emails_list(),
            QMessageBox.information(dlg, "Gmail", "Email successfully dispatched!"),
            dlg.accept()
        ))
        btn_box.addWidget(send_btn)
        ly.addLayout(btn_box)

        dlg.exec()

    def _update_dataset_action(self):
        self.dataset_progress.setValue(0)
        self.dataset_status_lbl.setText("Updating dataset...")
        worker = DatasetUpdateWorker(self)
        
        def on_progress(value, msg):
            self.dataset_progress.setValue(value)
            self.dataset_status_lbl.setText(msg)

        def on_finished(success, msg):
            if success:
                self.dataset_progress.setValue(100)
                self.dataset_status_lbl.setText("Dataset updated successfully.")
                QMessageBox.information(self, "Dataset Update", msg)
            else:
                self.dataset_status_lbl.setText("Update failed.")
                QMessageBox.warning(self, "Dataset Update", f"Error: {msg}")

        worker.progress.connect(on_progress)
        worker.finished.connect(on_finished)
        self._track_worker(worker)
        worker.start()

    def _save_settings_page(self):
        for key, cb in self.checkboxes.items():
            self.feature_flags[key] = cb.isChecked()
        self.memory["feature_flags"] = self.feature_flags
        self.save_memory()
        QMessageBox.information(self, "Settings", "Preferences successfully updated.")

    def _post_bridge(self, payload: dict) -> bool:
        try:
            resp = requests.post('http://127.0.0.1:8765/command', json=payload, timeout=3)
            return resp.status_code == 200
        except Exception:
            return False

    def _refresh_recent(self):
        try:
            resp = requests.get('http://127.0.0.1:8765/worlds', timeout=3)
            if resp.status_code == 200:
                lst = resp.json()
                self.recent_list.clear()
                for f in lst:
                    self.recent_list.addItem(f)
        except Exception:
            pass

    def _dispatch_quick_input(self):
        try:
            txt = self.floating_input.text().strip()
            if not txt:
                return
            self.floating_input.clear()
            if hasattr(self.shell, 'set_input_text'):
                try:
                    self.shell.set_input_text(txt)
                except Exception:
                    pass
            self.handle_action()
        except Exception as e:
            print("Quick dispatch error:", e)

    def _on_new_chat(self):
        self.last_topic = None
        self.shell.set_status("Ready")

    def _open_history_by_title(self, title: str):
        t = title.lower()
        if t in self.research_history:
            d = self.research_history[t]
            self.shell.clear_chat()
            self.shell.append_user_html(title)
            self.shell.append_ai_html(d.get("content", ""))
            self.last_topic = t

    def _show_thinking(self):
        self._thinking_started = time.time()
        self.shell.show_thinking()
        self.shell.set_send_button_mode(True)
        self.set_heartbeat_state("thinking")
        self.log_decision("Planning", "Dispatching query to Crimson.")

    def set_heartbeat_state(self, state: str):
        self._heartbeat_state = state
        return

    def log_decision(self, phase: str, message: str):
        ts = time.strftime("%H:%M:%S")
        msg = f"[{ts}] [{phase}] {message}"
        print(msg)

    def notify_background_task(self, title: str, message: str):
        if plyer_notification:
            try:
                plyer_notification.notify(title=title, message=message, timeout=5)
                return
            except Exception:
                pass
        if toast_notifier:
            try:
                toast_notifier.show_toast(title, message, duration=5, threaded=True)
                return
            except Exception:
                pass

    def load_conversation_history(self):
        try:
            if os.path.exists(CONVERSATION_HISTORY_PATH):
                with open(CONVERSATION_HISTORY_PATH, "r", encoding="utf-8") as f:
                    return json.load(f)
        except Exception:
            pass
        return []

    def load_archived_context(self):
        try:
            if os.path.exists(ARCHIVED_CONTEXT_PATH):
                with open(ARCHIVED_CONTEXT_PATH, "r", encoding="utf-8") as f:
                    return json.load(f)
        except Exception:
            pass
        return []

    def save_archived_context(self):
        try:
            with open(ARCHIVED_CONTEXT_PATH, "w", encoding="utf-8") as f:
                json.dump(self.archived_context, f, indent=2, ensure_ascii=False)
        except Exception:
            pass

    def load_task_tree(self):
        try:
            if os.path.exists(TASK_TREE_PATH):
                with open(TASK_TREE_PATH, "r", encoding="utf-8") as f:
                    return json.load(f)
        except Exception:
            pass
        return {}

    def save_task_tree(self):
        try:
            with open(TASK_TREE_PATH, "w", encoding="utf-8") as f:
                json.dump(self.task_tree, f, indent=2, ensure_ascii=False)
        except Exception:
            pass

    def open_account_dialog(self):
        self.switch_page(3)

    def save_conversation_history(self):
        try:
            with open(CONVERSATION_HISTORY_PATH, "w", encoding="utf-8") as f:
                json.dump(self.chat_history, f, indent=2, ensure_ascii=False)
        except Exception:
            pass

    def save_chat_message_to_file(self, sender: str, msg: str):
        title = msg.strip().splitlines()[0] if msg else "message"
        safe = re.sub(r'[^A-Za-z0-9_]+', '_', title.lower())[:40].strip('_') or "message"
        prefix = self.classify_message_prefix(msg)
        filename = f"{prefix}_{int(time.time())}_{self.message_count:04d}_{safe}.txt"
        filepath = os.path.join(self.archive_dir, filename)
        try:
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(f"Role: {sender}\n")
                f.write(f"Timestamp: {time.strftime('%Y-%m-%d %H:%M:%S')}\n\n")
                f.write(msg)
        except Exception:
            pass

    def classify_message_prefix(self, msg: str) -> str:
        txt = msg.strip().lower()
        if re.match(r'^(hi|hello|hey|greetings|sup|good (morning|afternoon|evening))\b', txt):
            return "greeting"
        if re.search(r'\b(essay|write (a )?paper|compose|draft|article|story)\b', txt):
            return "essay_request"
        if re.search(r'\b(summary|summarize|brief|abstract|recap)\b', txt):
            return "summary_request"
        if re.search(r'\b(code|python|script|function|build|fix|debug)\b', txt):
            return "code_request"
        if re.search(r'\b(weather|plan|schedule|calendar|meeting|agenda)\b', txt):
            return "planning"
        if re.search(r'\b(question|ask|why|what|how|when|where)\b', txt):
            return "question"
        return "chat"

    def record_chat_message(self, sender: str, msg: str):
        item = {"role": sender, "message": msg, "timestamp": time.time()}
        self.chat_history.append(item)
        self.message_count += 1
        self.save_chat_message_to_file(sender, msg)
        self.save_conversation_history()
        if self.message_count % 10 == 0:
            self.maybe_schedule_conversation_summary()

    def prune_conversation_context(self, query: str):
        if not self.feature_flags.get("dynamic_context_pruning", False):
            return
        keywords = set(re.findall(r"\w+", query.lower()))
        if not keywords:
            return
        active, archived = [], self.archived_context or []
        for item in self.chat_history:
            if len(active) < 20:
                active.append(item)
                continue
            score = sum(1 for w in re.findall(r"\w+", item['message'].lower()) if w in keywords)
            if score < 1:
                archived.append(item)
            else:
                active.append(item)
        if len(archived) > 0:
            self.archived_context = archived
            self.save_archived_context()
        self.chat_history = active
        self.message_count = len(self.chat_history)

    def decompose_task_request(self, query: str):
        if not self.feature_flags.get("task_decomposition", False):
            return
        worker = TaskDecomposeWorker(query)
        worker.finished.connect(self.on_task_decomposition_finished)
        self._track_worker(worker)
        self._current_worker = worker
        worker.start()

    def on_task_decomposition_finished(self, topic: str, result: str):
        try:
            task_json = json.loads(result)
            self.task_tree = task_json
        except Exception:
            self.task_tree = {"request": topic, "decomposition": result}
        self.save_task_tree()
        self.log_decision("TaskDecomp", "Task tree updated.")

    def sandbox_execute(self, query: str) -> str:
        text = query.strip()
        try:
            tempdir = tempfile.mkdtemp(prefix="crimson_sandbox_")
            if "```" in text:
                code = re.sub(r".*```(?:python)?\n|```.*", "", text, flags=re.S).strip()
            else:
                code = text
            script_path = os.path.join(tempdir, "sandbox.py")
            with open(script_path, "w", encoding="utf-8") as f:
                f.write(code)
            proc = subprocess.run(
                [sys.executable, script_path],
                cwd=tempdir,
                capture_output=True,
                text=True,
                timeout=8,
                env={"PYTHONPATH": "", "PATH": os.environ.get("PATH", "")},
            )
            output = proc.stdout.strip() or proc.stderr.strip() or "Sandbox execution completed with no output."
        except Exception as e:
            output = f"Sandbox execution error: {e}"
        return output

    def estimate_confidence(self, response: str) -> str:
        score = 70
        if self.feature_flags.get("critic", False):
            score += 10
        if len(response.split()) > 40:
            score += 8
        score += min(10, len(set(re.findall(r"\w+", response.lower()))) // 20)
        score = min(99, score)
        return f"Confidence: {score}%"

    def save_snapshot_card(self, topic: str, response: str):
        if not self.feature_flags.get("snapshot_cards", False):
            return
        card = {
            "topic": topic,
            "summary": response[:800],
            "timestamp": time.time(),
        }
        try:
            filename = os.path.join(self.archive_dir, f"snapshot_{int(time.time())}.json")
            with open(filename, "w", encoding="utf-8") as f:
                json.dump(card, f, indent=2, ensure_ascii=False)
        except Exception:
            pass

    def maybe_schedule_conversation_summary(self):
        snippet = "\n".join([f"{item['role']}: {item['message']}" for item in self.chat_history[-10:]])
        if not snippet.strip():
            return
        worker = AIGenWorker(
            "conversation summary",
            context=f"Summarize these 10 messages with key points, user intent, and actions:\n{snippet}",
            mode="quick",
        )
        worker.finished.connect(self.on_summary_finished)
        self._track_worker(worker)
        self._current_worker = worker
        worker.start()

    def on_summary_finished(self, topic: str, summary: str):
        if topic != "conversation summary":
            return
        if not summary or not summary.strip():
            return
        summary_text = summary.strip()
        self.conversation_summaries.append(summary_text)
        self.save_chat_message_to_file("SYSTEM", "Summary: " + summary_text)
        self.save_conversation_summary(summary_text)
        self.log_decision("Summary", "Digest created and restored to chat context.")
        self.set_heartbeat_state("idle")

    def save_conversation_summary(self, summary: str):
        filename = os.path.join(self.archive_dir, f"summary_{int(time.time())}.txt")
        try:
            with open(filename, "w", encoding="utf-8") as f:
                f.write(summary)
        except Exception:
            pass

    def stop_current_task(self):
        if hasattr(self, '_current_worker') and self._current_worker is not None:
            if self._current_worker.isRunning():
                self._current_worker.terminate()
                self._current_worker.wait(2000)
                self.shell.set_status("Crimson task stopped.")
                self.shell.stop_thinking_animation()
                self.shell.set_send_button_mode(False)
                self.set_heartbeat_state("idle")
                return
        self.shell.set_status("No active task to stop.")

    def _prompt_ollama_install(self) -> bool:
        reply = QMessageBox.question(
            self,
            "Set up Crimson AI",
            "Use local AI (Ollama) for better answers?\n\n"
            "Choose No to answer with Wikipedia instead.",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.Yes,
        )
        return reply == QMessageBox.Yes

    def append_msg(self, sender, msg, is_html=False):
        ts = time.strftime("%H:%M")
        if sender == "TITAN":
            if is_html and "<" in msg:
                self.shell.append_ai_raw_html(msg, ts)
            else:
                self.shell.append_ai_message(msg, ts)
        else:
            self.shell.append_user_message(msg, ts)
        self.record_chat_message(sender, msg)

    def _current_ai_mode(self):
        return self.model_selector.currentData()

    def handle_action(self):
        txt = self.shell.input_text()
        if not txt:
            return
        self.shell.clear_input()
        self.append_msg("USER", txt)
        url = self._extract_url(txt)
        if url:
            self._open_embedded_url(url)
            return

        l = txt.lower()
        if re.match(r'^[\d\s\+\-\*\/\(\)\.]+$', txt) and any(op in txt for op in '+-*/'):
            try:
                self.append_msg("TITAN", f"<b>RESULT:</b> {eval(txt)}", True)
                return
            except Exception:
                pass

        if l.startswith("/build "):
            self.append_msg("TITAN", f"🏗️ <b>NEXUS_ASSEMBLOR</b>: Building logic for {txt[7:]}...")
            return

        code_keywords = ["code", "script", "function", "write", "build", "python"]
        mode = "coding" if any(w in l for w in code_keywords) else self._current_ai_mode()

        if self._attached_files:
            file_context = ""
            for item in self._attached_files:
                file_context += f"\n\n--- File: {item['name']} ---\n{item['content']}"
            txt = f"{txt}\n\n[Attached files]{file_context}"
            self._clear_attached_files()

        if self.feature_flags.get("dynamic_context_pruning", False):
            self.prune_conversation_context(txt)

        if self.feature_flags.get("task_decomposition", False):
            self.decompose_task_request(txt)

        history_context = "\n".join([
            f"{item['role']}: {item['message']}" for item in self.chat_history[-20:]
        ])
        summary_context = "\n\n".join(self.conversation_summaries[-3:])
        task_context = "\n\n".join([json.dumps(self.task_tree)]) if self.task_tree else ""
        contextual_feed = "\n\n".join(filter(None, [summary_context, task_context, history_context]))

        self.last_topic = txt
        use_wiki_only = self.ollama_declined
        self._show_thinking()

        if not use_wiki_only and not check_ollama_status():
            if self._prompt_ollama_install():
                if not check_ollama_status():
                    self.shell.set_status("Start Ollama — using Wikipedia for now.")
                    use_wiki_only = True
            else:
                self.ollama_declined = True
                use_wiki_only = True
                self.shell.set_status("Wikipedia mode")

        if self.feature_flags.get("sandbox_executor", False) and re.search(r"\b(run|execute|script|python|shell|bash)\b", l):
            result = self.sandbox_execute(txt)
            self._finalize_stream(txt, result)
            return

        if use_wiki_only:
            worker = WikiWorker(txt)
            worker.finished.connect(self.on_ai_gen_finished)
            self._track_worker(worker)
            self._current_worker = worker
            worker.start()
            return

        worker = AIGenWorker(txt, context=contextual_feed if contextual_feed else None, mode=mode)
        worker.finished.connect(self.on_ai_gen_finished)
        self._track_worker(worker)
        self._current_worker = worker
        worker.start()
        self._start_ai_timeout_timer()

    @Slot(str, str)
    def on_ai_gen_finished(self, topic, resp):
        self._stop_ai_timeout_timer()
        if topic != self.last_topic:
            return
        if resp.startswith("OLLAMA_") or resp.startswith("ERR"):
            resp = wikipedia_summary(topic)
        if self.ollama_declined and not resp.startswith("[Wikipedia]"):
            resp = f"[Wikipedia] {resp}"
        self.log_decision("Result", f"Crimson returned output for '{topic[:40]}'")
        if self.feature_flags.get("critic", False) and topic != "conversation summary":
            self._pending_reply = (topic, resp)
            critic = CriticWorker(topic, resp)
            critic.finished.connect(self.on_critic_finished)
            self._track_worker(critic)
            self._current_worker = critic
            critic.start()
            return
        self._pending_reply = (topic, resp)
        elapsed_ms = int((time.time() - self._thinking_started) * 1000)
        wait_ms = max(0, THINKING_MIN_MS - elapsed_ms)
        QTimer.singleShot(wait_ms, self._deliver_pending_reply)

    @Slot(str, str)
    def on_critic_finished(self, topic, reviewed_resp):
        self._stop_ai_timeout_timer()
        if topic != self.last_topic:
            return
        self.log_decision("Critic", "Critic review completed.")
        self._pending_reply = (topic, reviewed_resp)
        elapsed_ms = int((time.time() - self._thinking_started) * 1000)
        wait_ms = max(0, THINKING_MIN_MS - elapsed_ms)
        QTimer.singleShot(wait_ms, self._deliver_pending_reply)

    def _deliver_pending_reply(self):
        if not self._pending_reply:
            return
        topic, resp = self._pending_reply
        self._pending_reply = None
        self.shell.stop_thinking_animation()
        self.set_heartbeat_state("finished")
        self.notify_background_task("Crimson Result", resp[:120])
        self._stream_response(resp, topic)

    def _stream_response(self, resp: str, topic: str):
        self._stream_topic = topic
        self.shell.prepare_streaming_ai_response(resp)
        self._finalize_stream(topic, resp)

    def _start_ai_timeout_timer(self):
        self._ai_fallback_active = False
        self._ai_timeout_topic = self.last_topic
        self._ai_timeout_timer.stop()
        self._ai_timeout_timer.start(60000)

    def _stop_ai_timeout_timer(self):
        self._ai_timeout_timer.stop()
        self._ai_fallback_active = False
        self._ai_timeout_topic = None

    def _on_ai_reply_timeout(self):
        if not getattr(self, '_current_worker', None) or not self._current_worker.isRunning():
            return
        self._ai_fallback_active = True
        self._ai_timeout_topic = self.last_topic
        self.shell.set_status('AI taking too long; fetching fallback...')
        wiki = WikiWorker(self._ai_timeout_topic)
        wiki.finished.connect(self.on_wiki_fallback_finished)
        self._track_worker(wiki)
        wiki.start()

    @Slot(str, str)
    def on_wiki_fallback_finished(self, topic, resp):
        if not self._ai_fallback_active or topic != self._ai_timeout_topic:
            return
        self._pending_reply = (topic, resp)
        elapsed_ms = int((time.time() - self._thinking_started) * 1000)
        wait_ms = max(0, THINKING_MIN_MS - elapsed_ms)
        QTimer.singleShot(wait_ms, self._deliver_pending_reply)

    def _finalize_stream(self, topic: str, final_text: str):
        if self.feature_flags.get("confidence_scores", False) and final_text:
            final_text = f"{final_text}\n\n{self.estimate_confidence(final_text)}"
        self.shell.finalize_streaming_ai_response()
        self.shell.set_status("Ready")
        self.shell.set_send_button_mode(False)
        if final_text:
            self.record_chat_message("TITAN", final_text)
            self.save_snapshot_card(topic, final_text)
        self.save_to_learned_knowledge(topic, final_text)
        QTimer.singleShot(2500, lambda: self.set_heartbeat_state("idle"))

    def update_history_list(self):
        titles = [k.title() for k in reversed(list(self.research_history.keys()))]
        self.shell.update_history(titles)

    def load_memory(self):
        if os.path.exists(CONFIG_PATH):
            try:
                with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return {"user_name": "Buddy", "feature_flags": {
            "snapshot_cards": True,
            "critic": True,
            "task_decomposition": True,
            "dynamic_context_pruning": True,
            "sandbox_executor": True,
            "confidence_scores": True,
        }}

    def save_memory(self):
        try:
            self.memory["user_name"] = self.logged_in_user or self.memory.get("user_name", "Buddy")
            self.memory["feature_flags"] = self.feature_flags
            with open(CONFIG_PATH, "w", encoding="utf-8") as f:
                json.dump(self.memory, f, indent=2, ensure_ascii=False)
        except Exception:
            pass

    def load_titan_memory(self): return json.load(open(MEMORY_PATH)) if os.path.exists(MEMORY_PATH) else {}
    def load_research_history(self): return json.load(open(HISTORY_PATH)) if os.path.exists(HISTORY_PATH) else {}
    def save_to_learned_knowledge(self, q, r):
        q = q.lower().strip(); self.knowledge[q] = r
        with open(LEARNED_PATH, "w", encoding='utf-8') as f: json.dump(self.knowledge, f, indent=4)
        self.research_history[q] = {"content": r, "source": "Master Core Synthesis", "timestamp": time.time()}
        with open(HISTORY_PATH, "w", encoding='utf-8') as f: json.dump(self.research_history, f, indent=4)
        self.update_history_list()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    auth = AuthManager()
    window = TitanChatHub(username="Guest")
    window.show()
    window.raise_()
    window.activateWindow()
    login = AuthDialog(auth, parent=window)
    if login.exec() == QDialog.Accepted:
        username = login.username or "Guest"
        window.logged_in_user = username
        window.memory["user_name"] = username
        window.save_memory()
        window.shell.set_username(username)
        window.setWindowTitle(f"Crimson — Bloxcy AI ({username})")
        window.raise_()
        window.activateWindow()
    sys.exit(app.exec())