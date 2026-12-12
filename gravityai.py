import json
import requests
from bs4 import BeautifulSoup
import os

class GravityAI:
    def __init__(self, memory_file="bloxcy_memory.json"):
        self.memory_file = memory_file
        self.memory = self.load_memory()
        self.headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Bloxcy/21.2"}

    def load_memory(self):
        if os.path.exists(self.memory_file):
            with open(self.memory_file, 'r') as f:
                return json.load(f)
        return {"user_name": "User", "learned_facts": {}}

    def save_memory(self):
        with open(self.memory_file, 'w') as f:
            json.dump(self.memory, f, indent=4)

    def scrape_web(self, query):
        """The 'Search' engine of the AI"""
        try:
            url = f"https://html.duckduckgo.com/html/?q={query}"
            r = requests.get(url, headers=self.headers, timeout=5)
            soup = BeautifulSoup(r.text, 'html.parser')
            # Grab the first result snippet
            snippet = soup.find('a', class_='result__snippet')
            return snippet.text if snippet else "I found the page, but couldn't read the summary."
        except:
            return "Connection lost. I can't reach the web right now."

    def process_query(self, user_input):
        cmd = user_input.lower().strip()

        # 1. IDENTITY CHECK (Priority 1)
        if "who are you" in cmd:
            return "Hey there! I am Gravity, Your AI assistant. How can i help you today?"

        # 2. LEARNING LOGIC (Priority 2)
        # Example: "Remember my name is Lenovo"
        if "remember" in cmd:
            fact = user_input.split("remember", 1)[1].strip()
            self.memory["learned_facts"][len(self.memory["learned_facts"])] = fact
            self.save_memory()
            return f"Understood. I have stored that in the Bloxcy vault: '{fact}'"

        # 3. MATH/CALCULATOR (Priority 3)
        if any(char in cmd for char in "+-*/") and any(i.isdigit() for i in cmd):
            try:
                # Basic safety check for eval
                result = eval(cmd, {"__builtins__": None}, {})
                return f"Calculation complete: {result}"
            except: pass

        # 4. WEB SCRAPING (Final Priority)
        # If Gravity doesn't know the answer, it searches the web
        return self.scrape_web(user_input)

# --- HOW TO CONNECT TO YOUR BROWSER UI ---
# ai = GravityAI()
# response = ai.process_query("What is Python?")
# self.ai_output.append(response)