import time
from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, Line, RoundedRectangle
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.screenmanager import Screen, ScreenManager
from kivy.uix.textinput import TextInput

APP_TITLE = "REX PANEL V1"
BG_IMAGE_PATH = "bg_login.png"
DEMO_VALID_KEYS = {"REX-VIP-2026": 3600}  # key: duration in seconds


def add_rounded_card(
    widget,
    fill_rgba=(0.06, 0.06, 0.08, 0.72),
    border_rgba=(0.95, 0.22, 0.22, 0.88),
    radius=16,
    width=1.5,
):
    with widget.canvas.before:
        Color(*fill_rgba)
        bg_rect = RoundedRectangle(pos=widget.pos, size=widget.size, radius=[radius])
        Color(*border_rgba)
        border_line = Line(
            rounded_rectangle=(widget.x, widget.y, widget.width, widget.height, radius),
            width=width,
        )

    def _sync(instance, _value):
        bg_rect.pos = instance.pos
        bg_rect.size = instance.size
        border_line.rounded_rectangle = (
            instance.x,
            instance.y,
            instance.width,
            instance.height,
            radius,
        )

    widget.bind(pos=_sync, size=_sync)


class LoginScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        container = FloatLayout()

        # 1. Full-screen background photo
        bg_image = Image(
            source=BG_IMAGE_PATH,
            size_hint=(1, 1),
            pos_hint={"x": 0, "y": 0},
            allow_stretch=True,
            keep_ratio=False,
        )
        container.add_widget(bg_image)

        # 2. Foreground vertical layout (middle se thoda niche)
        root = BoxLayout(orientation="vertical", padding=16, spacing=12)
        root.add_widget(Label(size_hint_y=1.65))

        panel = BoxLayout(
            orientation="vertical",
            size_hint=(0.96, None),
            padding=[14, 18, 14, 18],
            spacing=14,
            pos_hint={"center_x": 0.5},
        )
        panel.bind(minimum_height=panel.setter("height"))
        add_rounded_card(panel)

        # Sabse bada: REX PANEL V1
        title = Label(
            text=APP_TITLE,
            size_hint=(0.98, None),
            height=70,
            bold=True,
            font_size="27sp",
            color=(1, 1, 1, 1),
            pos_hint={"center_x": 0.5},
            halign="center",
            valign="middle",
        )
        title.bind(size=lambda inst, val: setattr(inst, "text_size", val))
        panel.add_widget(title)

        # Sabse chhota: ENTER KEY
        self.key_input = TextInput(
            hint_text="ENTER KEY",
            multiline=False,
            halign="center",
            font_size="16sp",
            padding=[14, 13, 14, 13],
            size_hint=(0.80, None),
            height=50,
            background_normal="",
            background_color=(0.14, 0.14, 0.17, 0.95),
            foreground_color=(1, 1, 1, 1),
            hint_text_color=(0.72, 0.72, 0.78, 1),
            pos_hint={"center_x": 0.5},
        )
        panel.add_widget(self.key_input)

        # Key se bada, par REX PANEL V1 se chhota: LOGIN
        login_btn = Button(
            text="LOGIN",
            size_hint=(0.90, None),
            height=58,
            bold=True,
            font_size="20sp",
            background_normal="",
            background_color=(0.84, 0.12, 0.16, 1),
            color=(1, 1, 1, 1),
            pos_hint={"center_x": 0.5},
            halign="center",
            valign="middle",
        )
        login_btn.bind(
            on_press=lambda _: App.get_running_app().verify_and_login(
                self.key_input.text
            )
        )
        panel.add_widget(login_btn)

        self.status_label = Label(
            text="",
            size_hint=(0.95, None),
            height=42,
            font_size="15sp",
            color=(1, 0.45, 0.45, 1),
            pos_hint={"center_x": 0.5},
            halign="center",
            valign="middle",
        )
        self.status_label.bind(size=lambda inst, val: setattr(inst, "text_size", val))
        panel.add_widget(self.status_label)

        root.add_widget(panel)
        root.add_widget(Label(size_hint_y=0.45))

        container.add_widget(root)
        self.add_widget(container)

    def set_status(self, msg, is_error=True):
        self.status_label.color = (1, 0.45, 0.45, 1) if is_error else (0.4, 1, 0.6, 1)
        self.status_label.text = msg


class TimerScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._end_ts = None
        self._event = None

        root = BoxLayout(orientation="vertical", padding=20, spacing=16)
        with root.canvas.before:
            Color(0.07, 0.07, 0.09, 1)
            self._bg = RoundedRectangle(pos=root.pos, size=root.size, radius=[0])
        root.bind(
            pos=lambda inst, val: setattr(self._bg, "pos", val),
            size=lambda inst, val: setattr(self._bg, "size", val),
        )

        root.add_widget(Label(size_hint_y=1))

        header = Label(
            text=f"{APP_TITLE} - ACTIVE",
            size_hint=(1, None),
            height=56,
            bold=True,
            font_size="22sp",
            color=(1, 0.25, 0.25, 1),
            halign="center",
            valign="middle",
        )
        header.bind(size=lambda inst, val: setattr(inst, "text_size", val))
        root.add_widget(header)

        self.timer_label = Label(
            text="00:00:00",
            size_hint=(1, None),
            height=72,
            bold=True,
            font_size="34sp",
            color=(1, 1, 1, 1),
            halign="center",
            valign="middle",
        )
        self.timer_label.bind(size=lambda inst, val: setattr(inst, "text_size", val))
        root.add_widget(self.timer_label)

        logout_btn = Button(
            text="LOGOUT",
            size_hint=(0.85, None),
            height=54,
            bold=True,
            font_size="18sp",
            background_normal="",
            background_color=(0.25, 0.25, 0.30, 1),
            color=(1, 1, 1, 1),
            pos_hint={"center_x": 0.5},
        )
        logout_btn.bind(on_press=lambda _: App.get_running_app().logout())
        root.add_widget(logout_btn)

        root.add_widget(Label(size_hint_y=1))
        self.add_widget(root)

    def start_timer(self, duration_seconds):
        self._end_ts = time.time() + max(0, int(duration_seconds))
        self._tick(0)
        if self._event is None:
            self._event = Clock.schedule_interval(self._tick, 1)

    def stop_timer(self):
        if self._event is not None:
            self._event.cancel()
            self._event = None
        self._end_ts = None

    def _tick(self, _dt):
        if self._end_ts is None:
            self.timer_label.text = "00:00:00"
            return
        remaining = int(self._end_ts - time.time())
        if remaining <= 0:
            self.timer_label.text = "EXPIRED"
            self.stop_timer()
            return
        hrs = remaining // 3600
        mins = (remaining % 3600) // 60
        secs = remaining % 60
        self.timer_label.text = f"{hrs:02d}:{mins:02d}:{secs:02d}"


class RexPanelApp(App):
    def build(self):
        self.title = APP_TITLE
        Window.clearcolor = (0.06, 0.06, 0.08, 1)

        sm = ScreenManager()
        self.login_screen = LoginScreen(name="login")
        self.timer_screen = TimerScreen(name="timer")
        sm.add_widget(self.login_screen)
        sm.add_widget(self.timer_screen)
        sm.current = "login"
        return sm

    def verify_and_login(self, raw_key):
        key = (raw_key or "").strip()
        if not key:
            self.login_screen.set_status("Please enter a key.", is_error=True)
            return

        if key in DEMO_VALID_KEYS:
            self.login_screen.set_status("Access granted!", is_error=False)
            self.timer_screen.start_timer(DEMO_VALID_KEYS[key])
            self.root.current = "timer"
        else:
            self.login_screen.set_status("Invalid key.", is_error=True)

    def logout(self):
        self.timer_screen.stop_timer()
        self.login_screen.key_input.text = ""
        self.login_screen.set_status("", is_error=False)
        self.root.current = "login"


if __name__ == "__main__":
    RexPanelApp().run()
