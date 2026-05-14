import os
import speech_recognition as sr
import pyttsx3
import threading
import tkinter as tk
import queue
import webbrowser
import re
import wikipedia
from urllib.parse import quote_plus
from difflib import get_close_matches

# --- ENGINE CONFIG ---
engine = pyttsx3.init()
engine.setProperty('rate', 190)

def speak(text):
    print(f"Assistant: {text}")
    engine.say(text)
    engine.runAndWait()

class GeminiAssistantPro:
    def __init__(self, root):
        self.root = root
        self.root.title("Voice Assistant")
        self.root.geometry("300x95+40+40")
        self.root.attributes("-topmost", True)
        self.root.overrideredirect(True) 
        
        self.home = os.path.expanduser("~")
        self.is_active = False
        self.msg_queue = queue.Queue()
        self.is_maximized = False
        self.prev_geometry = self.root.geometry()

        # --- DATA MAPPING ---
        self.web_apps = {
           
        }

        self.future_scope_text = (
            "Multi-command execution\n"
            "→ User can say “open chrome and search youtube and then play music”\n"
            "→ Assistant splits and executes multiple tasks sequentially.\n\n"
            "Fuzzy matching (AI-like understanding)\n"
            "→ Even if user says slightly wrong words, it still works\n"
            "→ Example: “open chrom” → opens Chrome\n\n"
            "File management using voice\n"
            "→ Rename, delete, search files directly through voice\n"
            "→ This is not present in basic assistants.\n\n"
            "Direct file opening via voice\n"
            "→ User can say “open file hands.py” or “open file <filename>”\n"
            "→ Finds and opens the first matching file from the current folder.\n\n"
            "Local + Web integration\n"
            "→ Opens system apps (VS Code, CMD, Settings)\n"
            "→ Also handles websites, Google search, YouTube search.\n\n"
            "Dynamic URL detection\n"
            "→ If user says “open github.com”, it directly opens it without predefined mapping.\n\n"
            "Process control (Advanced feature)\n"
            "→ Can terminate running apps using voice (taskkill command).\n\n"
            "Custom GUI with real-time feedback\n"
            "→ Built using Tkinter with live status updates (Listening, Processing, etc.)\n\n"
            "Threading for smooth performance\n"
            "→ Voice recognition runs in background → UI doesn’t freeze."
        )

        self.local_apps = {
            "vs code": "code",
            "antigravity": "start antigravity", # Launches the app if in system path
            "file explorer": "explorer .",
            "explorer": "explorer .",
            "settings": "start ms-settings:",
            "system settings": "start ms-settings:",
            "windows settings": "start ms-settings:",
            "task manager": "taskmgr",
            "command prompt": "start cmd",
            "cmd": "start cmd",
            "terminal": "start cmd",
            "powershell": "start powershell",
            "control panel": "control",
            "device manager": "devmgmt.msc",
            "registry editor": "regedit",
            "notepad": "notepad",
            "calculator": "calc",
            "paint": "mspaint",
            "word": "start winword",
            "powerpoint": "start powerpnt",
            "python idle": "python -m idlelib.idle",
            "chrome": "start chrome",
            "google chrome": "start chrome"
        }

        # UI Layout
        self.title_bar = tk.Frame(root, bg="#111", highlightbackground="#333", highlightthickness=1)
        self.title_bar.pack(fill=tk.X, side=tk.TOP)
        self.title_bar.bind("<Button-1>", self.start_move)
        self.title_bar.bind("<B1-Motion>", self.move_window)

        self.title_label = tk.Label(self.title_bar, text="Voice Assistant", fg="white", bg="#111", font=("Segoe UI", 8, "bold"))
        self.title_label.pack(side=tk.LEFT, padx=8, pady=4)
        self.title_label.bind("<Button-1>", self.start_move)
        self.title_label.bind("<B1-Motion>", self.move_window)

        self.btn_close = tk.Button(self.title_bar, text="✕", command=self.close_window, bg="#111", fg="#fff", bd=0, font=("Segoe UI", 8), activebackground="#ea4335", activeforeground="#fff")
        self.btn_close.pack(side=tk.RIGHT, padx=2, pady=4)
        self.btn_maximize = tk.Button(self.title_bar, text="▢", command=self.toggle_maximize, bg="#111", fg="#fff", bd=0, font=("Segoe UI", 12), activebackground="#222", activeforeground="#fff")
        self.btn_maximize.pack(side=tk.RIGHT, padx=2, pady=4)
        self.btn_minimize = tk.Button(self.title_bar, text="▁", command=self.minimize_window, bg="#111", fg="#fff", bd=0, font=("Segoe UI", 10), activebackground="#222", activeforeground="#fff")
        self.btn_minimize.pack(side=tk.RIGHT, padx=2, pady=4)
       

        self.frame = tk.Frame(root, bg="#111", highlightbackground="#333", highlightthickness=1)
        self.frame.pack(fill=tk.BOTH, expand=True)

        self.lbl_dictation = tk.Label(self.frame, text="Ready for command...", fg="#aaa", bg="#111", font=("Segoe UI", 8))
        self.lbl_dictation.pack(pady=10)

        self.btn_frame = tk.Frame(self.frame, bg="#111")
        self.btn_frame.pack(fill=tk.X, side=tk.BOTTOM)

        self.btn_start = tk.Button(self.btn_frame, text="ACTIVATE", command=self.start_voice, bg="#4285F4", fg="white", font=("Arial", 7, "bold"), relief=tk.FLAT)
        self.btn_start.pack(side=tk.LEFT, fill=tk.X, expand=True)

        self.btn_stop = tk.Button(self.btn_frame, text="STOP", command=self.stop_voice, bg="#ea4335", fg="white", font=("Arial", 7, "bold"), relief=tk.FLAT)
        self.btn_stop.pack(side=tk.RIGHT, fill=tk.X, expand=True)

        self.root.after(100, self.update_ui)

    def start_voice(self):
        if not self.is_active:
            self.is_active = True
            threading.Thread(target=self.voice_thread, daemon=True).start()

    def stop_voice(self):
        self.is_active = False
        self.msg_queue.put(("System Paused", "#ea4335"))

    def close_window(self):
        self.is_active = False
        self.root.destroy()

    def minimize_window(self):
        self.root.update_idletasks()
        self.root.state('iconic')

    def toggle_maximize(self):
        if self.is_maximized:
            self.root.state('normal')
            self.root.geometry(self.prev_geometry)
            self.is_maximized = False
        else:
            self.prev_geometry = self.root.geometry()
            self.root.state('zoomed')
            self.is_maximized = True

    def start_move(self, event):
        self._drag_x = event.x
        self._drag_y = event.y

    def move_window(self, event):
        x = event.x_root - self._drag_x
        y = event.y_root - self._drag_y
        self.root.geometry(f"+{x}+{y}")

    def notify_and_speak(self, text, color="#fff"):
        self.msg_queue.put((text, color))
        speak(text)

    def extract_target(self, cmd):
        cleaned = re.sub(r'\b(open|launch|start|run|browse|please|browser|app|my|the|for)\b', '', cmd)
        cleaned = re.sub(r'[^a-z0-9\s]', '', cleaned)
        return " ".join(cleaned.split()).strip()

    def find_best_match(self, target, options):
        if not target or not options:
            return None
        if target in options:
            return target
        match = get_close_matches(target, options, n=1, cutoff=0.5)
        if match:
            return match[0]
        norm_options = {re.sub(r'\s+', '', opt): opt for opt in options}
        target_norm = re.sub(r'\s+', '', target)
        return norm_options.get(target_norm)

    def split_commands(self, cmd):
        parts = re.split(r'\b(?:and then|then|and)\b', cmd)
        return [p.strip() for p in parts if p.strip()]

    def extract_youtube_search(self, part):
        part = part.lower()
        match = re.search(r'play\s+(.+?)\s+(?:from|on)\s+youtube', part)
        if match:
            return match.group(1).strip()
        match = re.search(r'play\s+(.+)', part)
        if match:
            return match.group(1).strip()
        return None

    def is_url_like(self, text):
        text = text.strip()
        return '.' in text and not text.startswith(' ') and not text.endswith('.')

    def normalize_url(self, target):
        if not target:
            return None
        if target.startswith('http://') or target.startswith('https://'):
            return target
        if self.is_url_like(target):
            if target.startswith('www.'):
                return 'https://' + target
            return 'https://' + target
        return None

    def find_files(self, query):
        query = query.lower()
        results = []
        for root, dirs, files in os.walk(os.getcwd()):
            for filename in files:
                if query in filename.lower():
                    results.append(os.path.join(root, filename))
        return results

    def open_url(self, url, speak_text=None):
        webbrowser.open(url)
        if speak_text:
            self.notify_and_speak(speak_text)

    def handle_command_part(self, part):
        if not part:
            return False

        # File operations
        if 'rename' in part and ' to ' in part:
            match = re.search(r'rename\s+(?:file\s+)?(.+?)\s+to\s+(.+)', part)
            if match:
                old_name = match.group(1).strip()
                new_name = match.group(2).strip()
                matches = self.find_files(old_name)
                if matches:
                    src = matches[0]
                    dst = os.path.join(os.path.dirname(src), new_name)
                    if not os.path.splitext(dst)[1] and os.path.splitext(src)[1]:
                        dst += os.path.splitext(src)[1]
                    os.rename(src, dst)
                    self.notify_and_speak(f"Renamed {os.path.basename(src)} to {os.path.basename(dst)}.")
                    return True
                self.notify_and_speak(f"Could not find a file named {old_name}.")
                return True

        if 'delete' in part or 'remove' in part:
            target = self.extract_target(part)
            if target:
                matches = self.find_files(target)
                if matches:
                    path = matches[0]
                    os.remove(path)
                    self.notify_and_speak(f"Deleted {os.path.basename(path)}.")
                    return True
                self.notify_and_speak(f"Could not find a file matching {target}.")

        open_file_match = re.search(r'\b(?:open|launch|start)\s+file\s+(.+)', part)
        if open_file_match:
            target = open_file_match.group(1).strip()
            if target:
                matches = self.find_files(target)
                if matches:
                    path = matches[0]
                    os.startfile(path)
                    self.notify_and_speak(f"Opening {os.path.basename(path)}.")
                    return True
                self.notify_and_speak(f"Could not find a file named {target}.")
                return True

        if 'find' in part or 'search file' in part:
            target = self.extract_target(part)
            if target:
                matches = self.find_files(target)
                if matches:
                    self.notify_and_speak(f"Found {len(matches)} file(s). Opening folder for the first match.")
                    os.startfile(os.path.dirname(matches[0]))
                    return True
                self.notify_and_speak(f"No files found matching {target}.")
                return True

        if 'kill' in part or 'terminate' in part:
            target = self.extract_target(part)
            if target:
                proc_name = target.split()[0]
                if not proc_name.lower().endswith('.exe'):
                    proc_name += '.exe'
                os.system(f"taskkill /f /im {proc_name}")
                self.notify_and_speak(f"Sent kill command for {proc_name}.")
                return True

        if 'youtube' in part or 'play' in part:
            query = self.extract_youtube_search(part)
            if query and query not in ['youtube', 'play']:
                self.open_url(f"https://www.youtube.com/results?search_query={quote_plus(query)}", f"Searching YouTube for {query}.")
                return True
            if ' youtube' in part or 'youtube ' in part or part.strip() == 'youtube':
                self.open_url('https://www.youtube.com', 'Opening YouTube.')
                return True

        target = self.extract_target(part)

        # If the target looks like a website, open it directly
        url = self.normalize_url(target)
        if url:
            self.open_url(url, f"Opening {target}.")
            return True

        web_match = self.find_best_match(target, self.web_apps.keys())
        if web_match:
            self.open_url(self.web_apps[web_match], f"Opening {web_match} on the web.")
            return True

        local_match = self.find_best_match(target, self.local_apps.keys())
        if local_match:
            self.notify_and_speak(f"Opening {local_match}.")
            os.system(self.local_apps[local_match])
            return True

        if 'browser' in part or any(browser in part for browser in ['chrome', 'edge', 'firefox']):
            if 'edge' in part:
                self.notify_and_speak('Opening Microsoft Edge.')
                os.system('start msedge')
            elif 'firefox' in part:
                self.notify_and_speak('Opening Firefox.')
                os.system('start firefox')
            else:
                self.notify_and_speak('Opening your browser.')
                os.system('start chrome')
            return True

        if 'search' in part or 'find' in part or 'look up' in part:
            if target:
                self.open_url(f"https://www.google.com/search?q={quote_plus(target)}", f"Searching the web for {target}.")
                return True

        if target:
            self.open_url(f"https://www.google.com/search?q={quote_plus(target)}", f"Searching the web for {target}.")
            return True

        return False

    def update_ui(self):
        try:
            while True:
                txt, color = self.msg_queue.get_nowait()
                self.lbl_dictation.config(text=txt, fg=color)
        except queue.Empty: pass
        self.root.after(100, self.update_ui)

    def process_logic(self, cmd):
        """Processes AI Questions, Web Apps, and Local Apps."""
        cmd = cmd.lower()

        # 1. Future scope response
        if 'future scope' in cmd or 'scope of the project' in cmd:
            self.notify_and_speak(self.future_scope_text)
            return

        # 2. AI KNOWLEDGE CHECK
        if any(word in cmd for word in ["what is", "who is", "tell me about"]):
            topic = cmd.replace("what is", "").replace("tell me about", "").replace("who is", "").strip()
            self.msg_queue.put((f"Searching: {topic}", "#4285F4"))
            try:
                answer = wikipedia.summary(topic, sentences=2)
                self.notify_and_speak(answer)
            except:
                self.notify_and_speak("I couldn't find a detailed answer, but I can search the web for you.")
            return

        parts = self.split_commands(cmd)
        handled_any = False

        for part in parts:
            if self.handle_command_part(part):
                handled_any = True

        if handled_any:
            return

        target = self.extract_target(cmd)
        if target:
            self.notify_and_speak(f"Searching the web for {target}.")
            webbrowser.open(f"https://www.google.com/search?q={quote_plus(target)}")
            return

        self.notify_and_speak("I'm not sure how to help with that.")

    def voice_thread(self):
        r = sr.Recognizer()
        r.pause_threshold = 0.8
        while self.is_active:
            with sr.Microphone() as source:
                self.msg_queue.put(("Listening...", "#4285F4"))
                r.adjust_for_ambient_noise(source, duration=0.4)
                try:
                    audio = r.listen(source, timeout=None, phrase_time_limit=8)
                    text = r.recognize_google(audio).lower()
                    self.msg_queue.put((text[:40], "#fff"))
                    self.process_logic(text)
                except sr.UnknownValueError:
                    self.msg_queue.put(("Waiting...", "#555"))
                except Exception as e:
                    print(f"Error: {e}")

if __name__ == "__main__":
    root = tk.Tk()
    app = GeminiAssistantPro(root)
    root.mainloop()
