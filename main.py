from kivy.app import App
from kivy.clock import Clock
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.switch import Switch
from kivy.uix.textinput import TextInput
from kivy.utils import platform
import json
import urllib.error
import urllib.request

if platform == "android":
    from android.permissions import Permission, check_permission, request_permissions
    from jnius import autoclass


APP_TITLE = "REX PANEL"
SERVER_URL = ""


class SmsConsentApp(App):
    def build(self):
        self.consent_granted = False
        self.key_verified = False

        root = BoxLayout(orientation="vertical", padding=16, spacing=12)

        title = Label(
            text=APP_TITLE,
            size_hint=(1, None),
            height=44,
            bold=True,
            halign="center",
            valign="middle",
        )
        title.bind(size=lambda inst, val: setattr(inst, "text_size", val))
        root.add_widget(title)

        # Key input centered
        self.key_input = TextInput(
            hint_text="Enter access key (optional for local test)",
            multiline=False,
            halign="center",
            size_hint=(0.9, None),
            height=44,
            pos_hint={"center_x": 0.5},
        )
        root.add_widget(self.key_input)

        # Verify button centered
        verify_btn = Button(
            text="Verify Key",
            size_hint=(0.65, None),
            height=44,
            pos_hint={"center_x": 0.5},
            halign="center",
            valign="middle",
        )
        verify_btn.bind(on_press=lambda _: self.verify_key())
        root.add_widget(verify_btn)

        # Consent toggle row centered
        consent_box = BoxLayout(
            orientation="horizontal",
            size_hint=(None, None),
            size=(320, 46),
            pos_hint={"center_x": 0.5},
            spacing=10,
        )
        consent_label = Label(
            text="Allow reading SMS",
            halign="center",
            valign="middle",
        )
        consent_label.bind(size=lambda inst, val: setattr(inst, "text_size", val))
        self.consent_switch = Switch(active=False, size_hint_x=None, width=80)
        self.consent_switch.bind(active=self.on_consent_toggle)
        consent_box.add_widget(consent_label)
        consent_box.add_widget(self.consent_switch)
        root.add_widget(consent_box)

        # Status centered
        self.status_label = Label(
            text="Status: Ready. Turn ON consent toggle to start.",
            size_hint=(1, None),
            height=46,
            halign="center",
            valign="middle",
        )
        self.status_label.bind(size=lambda inst, val: setattr(inst, "text_size", val))
        root.add_widget(self.status_label)

        # Read SMS button centered
        read_btn = Button(
            text="Read Inbox SMS",
            size_hint=(0.65, None),
            height=46,
            pos_hint={"center_x": 0.5},
            halign="center",
            valign="middle",
        )
        read_btn.bind(on_press=lambda _: self.try_read_sms())
        root.add_widget(read_btn)

        # Output centered inside ScrollView
        scroll = ScrollView(size_hint=(1, 1))
        self.output_label = Label(
            text="Messages will appear here after consent and permission.",
            size_hint_y=None,
            halign="center",
            valign="middle",
        )
        self.output_label.bind(
            texture_size=lambda inst, val: setattr(inst, "height", max(val[1] + 20, scroll.height)),
            width=lambda inst, val: setattr(inst, "text_size", (val, None)),
        )
        scroll.bind(height=lambda inst, val: setattr(self.output_label, "height", max(self.output_label.texture_size[1] + 20, val)))
        scroll.add_widget(self.output_label)
        root.add_widget(scroll)

        return root

    def set_status(self, msg):
        self.status_label.text = f"Status: {msg}"

    def verify_key(self):
        key = self.key_input.text.strip()
        if not key:
            self.key_verified = False
            self.set_status("WRONG KEY ENTERED")
            return

        if SERVER_URL:
            try:
                url = SERVER_URL.rstrip("/") + "/validate-key"
                payload = json.dumps({"key": key}).encode("utf-8")
                req = urllib.request.Request(
                    url,
                    data=payload,
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urllib.request.urlopen(req, timeout=6) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                    if data.get("valid"):
                        self.key_verified = True
                        self.set_status("Key verified by server.")
                    else:
                        self.key_verified = False
                        self.set_status("WRONG KEY ENTERED")
            except (urllib.error.URLError, TimeoutError, ValueError):
                self.key_verified = False
                self.set_status("Server unreachable. Check SERVER_URL.")
        else:
            if len(key) >= 4:
                self.key_verified = True
                self.set_status("Key accepted in local test mode.")
            else:
                self.key_verified = False
                self.set_status("WRONG KEY ENTERED")

    def on_consent_toggle(self, instance, value):
        self.consent_granted = value
        if not value:
            self.set_status("Consent OFF. SMS reading paused.")
            return

        if platform != "android":
            self.set_status("Consent ON (non-Android test mode).")
            return

        if check_permission(Permission.READ_SMS):
            self.set_status("Consent ON & READ_SMS granted.")
            self.try_read_sms()
        else:
            self.set_status("Requesting READ_SMS permission...")
            request_permissions([Permission.READ_SMS], self._on_permission_result)

    def _on_permission_result(self, permissions, grants):
        def _update_ui(_dt):
            if grants and all(grants):
                self.set_status("READ_SMS permission granted!")
                self.try_read_sms()
            else:
                self.consent_switch.active = False
                self.consent_granted = False
                self.set_status("Permission denied or restricted in Settings.")

        Clock.schedule_once(_update_ui, 0)

    def try_read_sms(self):
        if not self.consent_granted:
            self.set_status("Please turn ON consent toggle first.")
            return

        if platform != "android":
            self.output_label.text = (
                "[Test Mode]\n"
                "From: +919876543210\n"
                "Body: Sample test SMS message\n"
                "------------------------"
            )
            self.set_status("Showing sample SMS in non-Android mode.")
            return

        if not check_permission(Permission.READ_SMS):
            request_permissions([Permission.READ_SMS], self._on_permission_result)
            return

        try:
            PythonActivity = autoclass("org.kivy.android.PythonActivity")
            Uri = autoclass("android.net.Uri")
            activity = PythonActivity.mActivity
            resolver = activity.getContentResolver()

            sms_uri = Uri.parse("content://sms/inbox")
            projection = ["address", "body", "date"]
            cursor = resolver.query(sms_uri, projection, None, None, "date DESC")

            lines = []
            if cursor is not None:
                try:
                    idx_addr = cursor.getColumnIndex("address")
                    idx_body = cursor.getColumnIndex("body")
                    count = 0
                    while cursor.moveToNext() and count < 15:
                        addr = cursor.getString(idx_addr) if idx_addr != -1 else "Unknown"
                        body = cursor.getString(idx_body) if idx_body != -1 else ""
                        lines.append(f"From: {addr}\nMsg: {body}\n--------------------")
                        count += 1
                finally:
                    cursor.close()

            self.output_label.text = "\n".join(lines) if lines else "No inbox SMS found."
            self.set_status(f"Loaded {len(lines)} latest SMS.")
        except Exception as e:
            self.set_status(f"Error reading SMS: {e}")


if __name__ == "__main__":
    SmsConsentApp().run()
        
