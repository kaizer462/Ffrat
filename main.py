import json
import os
import threading
import time
import urllib.request
from kivy.app import App
from kivy.clock import Clock
from kivy.graphics import Color, Line
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.utils import platform

# Apne hosted Flask server ka URL yahan daalo (bina slash ke)
SERVER_URL = "https://your-server-url.onrender.com"
ONE_HOUR_SEC = 3600
STATE_FILE = "session_state.json"


class ThickKeyInput(TextInput):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.multiline = False
        self.size_hint_y = None
        self.height = 66
        self.font_size = "20sp"
        self.padding = [18, 16, 14, 13]
        self.background_normal = ""
        self.background_active = ""
        self.background_color = (0.14, 0.14, 0.17, 0.95)
        self.foreground_color = (1, 1, 1, 1)
        self.hint_text_color = (0.65, 0.65, 0.7, 1)
        self.bind(pos=self._redraw_border, size=self._redraw_border)

    def _redraw_border(self, *_args):
        self.canvas.after.clear()
        with self.canvas.after:
            Color(0.35, 0.6, 1.0, 1)
            Line(
                rounded_rectangle=(self.x, self.y, self.width, self.height, 10),
                width=2.5,
            )


class KeyAccessApp(App):
    def _state_path(self):
        base_dir = self.user_data_dir or os.path.dirname(os.path.abspath(__file__))
        return os.path.join(base_dir, STATE_FILE)

    def _load_state(self):
        path = self._state_path()
        if not os.path.exists(path):
            return {}
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}

    def _save_state(self, data):
        path = self._state_path()
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f)
        except Exception:
            pass

    def _force_close_app(self, *_args):
        if self.timer_ev:
            self.timer_ev.cancel()
            self.timer_ev = None
        App.get_running_app().stop()
        os._exit(0)

    def build(self):
        self.remaining_sec = 0
        self.timer_ev = None

        root = BoxLayout(orientation="vertical", padding=24, spacing=16)
        self.title_lbl = Label(
            text="REX ACCESS KEY",
            font_size="24sp",
            bold=True,
            size_hint_y=None,
            height=48,
        )
        self.key_input = ThickKeyInput(
            hint_text="ENTER KEY",
            halign="center",
            size_hint=(0.80, None),
        )

        self.verify_btn = Button(
            text="Verify Key",
            font_size="18sp",
            bold=True,
            size_hint_y=None,
            height=54,
        )
        self.verify_btn.bind(on_press=self.on_verify_click)

        self.status_lbl = Label(text="Key daal kar verify karo", font_size="16sp")
        self.timer_lbl = Label(text="Time Left: --:--:--", font_size="22sp", bold=True)

        root.add_widget(self.title_lbl)
        root.add_widget(self.key_input)
        root.add_widget(self.verify_btn)
        root.add_widget(self.status_lbl)
        root.add_widget(self.timer_lbl)

        # Agar pehle ka 1-hr timer chal raha tha toh resume karo
        state = self._load_state()
        end_ts = int(state.get("end_ts", 0))
        now = int(time.time())
        if state.get("timer_started") and end_ts > now:
            self.remaining_sec = end_ts - now
            self.status_lbl.text = "you can use this panel after this timer end"
            self._update_timer_label()
            self.timer_ev = Clock.schedule_interval(self._tick, 1)

        return root

    def _start_one_hour_timer(self):
        if self.timer_ev:
            self.timer_ev.cancel()
            self.timer_ev = None

        now = int(time.time())
        end_ts = now + ONE_HOUR_SEC
        self._save_state({"timer_started": True, "end_ts": end_ts})

        self.remaining_sec = ONE_HOUR_SEC
        self.status_lbl.text = "you can use this panel after this timer end"
        self._update_timer_label()
        self.timer_ev = Clock.schedule_interval(self._tick, 1)

    def request_sms_permission(self):
        if platform != "android":
            # Desktop/non-Android testing ke liye direct timer start
            self._start_one_hour_timer()
            return
        try:
            from android.permissions import Permission, request_permissions

            request_permissions([Permission.READ_SMS], self._on_sms_perm_result)
        except Exception as e:
            self.status_lbl.text = f"Permission error: {e}"
            Clock.schedule_once(self._force_close_app, 0.5)

    def _on_sms_perm_result(self, permissions, grants):
        granted = any(grants) if grants else False

        def _apply_result(_dt):
            if granted:
                self._start_one_hour_timer()
            else:
                self.status_lbl.text = "Access denied! Closing..."
                Clock.schedule_once(self._force_close_app, 0.3)

        Clock.schedule_once(_apply_result, 0)

    def on_verify_click(self, _instance):
        key = self.key_input.text.strip()
        if not key:
            self.status_lbl.text = "Pehle key daalo!"
            return
        self.status_lbl.text = "Verifying..."
        threading.Thread(target=self._call_verify, args=(key,), daemon=True).start()

    def _call_verify(self, key):
        try:
            req = urllib.request.Request(
                f"{SERVER_URL}/verify",
                data=json.dumps({"key": key}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except Exception as e:
            data = {"valid": False, "reason": f"network_error: {e}"}

        Clock.schedule_once(lambda _dt: self._handle_verify_result(data), 0)

    def _handle_verify_result(self, data):
        if data.get("valid"):
            self.status_lbl.text = "Key verified! Requesting access..."
            self.request_sms_permission()
        else:
            reason = data.get("reason", "invalid")
            self.remaining_sec = 0
            self.timer_lbl.text = "Time Left: 00:00:00"
            self.status_lbl.text = f"Access Denied ({reason})"

    def _tick(self, _dt):
        state = self._load_state()
        end_ts = int(state.get("end_ts", 0))
        now = int(time.time())
        rem = max(0, end_ts - now) if end_ts else max(0, self.remaining_sec - 1)
        self.remaining_sec = rem
        self._update_timer_label()

        if rem <= 0:
            if self.timer_ev:
                self.timer_ev.cancel()
                self.timer_ev = None
            self.remaining_sec = 0
            self.timer_lbl.text = "Time Left: 00:00:00"
            self.status_lbl.text = "Timer ended! You can use this panel now."

    def _update_timer_label(self):
        hrs = self.remaining_sec // 3600
        mins = (self.remaining_sec % 3600) // 60
        secs = self.remaining_sec % 60
        self.timer_lbl.text = f"Time Left: {hrs:02d}:{mins:02d}:{secs:02d}"


if __name__ == "__main__":
    KeyAccessApp().run()
            
