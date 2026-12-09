from kivy.app import App
from kivy.clock import Clock
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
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
        self._closing = False

        root = BoxLayout(orientation="vertical", padding=16, spacing=8)

        # Top spacer -> pushes content toward vertical center
        root.add_widget(Label(size_hint_y=1))

        # Centered inner block
        center_box = BoxLayout(
            orientation="vertical",
            size_hint=(1, None),
            spacing=12,
        )
        center_box.bind(minimum_height=center_box.setter("height"))

        title = Label(
            text=APP_TITLE,
            size_hint=(1, None),
            height=48,
            bold=True,
            halign="center",
            valign="middle",
        )
        title.bind(size=lambda inst, val: setattr(inst, "text_size", val))
        center_box.add_widget(title)

        self.key_input = TextInput(
            hint_text="Enter access key",
            multiline=False,
            halign="center",
            padding=[12, 12, 12, 12],
            size_hint=(0.9, None),
            height=50,
            pos_hint={"center_x": 0.5},
        )
        center_box.add_widget(self.key_input)

        verify_btn = Button(
            text="Verify Key",
            size_hint=(0.65, None),
            height=48,
            pos_hint={"center_x": 0.5},
            halign="center",
            valign="middle",
        )
        verify_btn.bind(on_press=lambda _: self.verify_key())
        center_box.add_widget(verify_btn)

        consent_box = BoxLayout(
            orientation="horizontal",
            size_hint=(0.9, None),
            height=52,
            pos_hint={"center_x": 0.5},
            spacing=10,
        )
        consent_label = Label(
            text="Consent Status",
            size_hint=(0.7, 1),
            halign="center",
            valign="middle",
        )
        consent_label.bind(size=lambda inst, val: setattr(inst, "text_size", val))
        self.consent_switch = Switch(active=False, size_hint=(0.3, None), height=44)
        self.consent_switch.bind(active=self.on_consent_toggle)
        consent_box.add_widget(consent_label)
        consent_box.add_widget(self.consent_switch)
        center_box.add_widget(consent_box)

        self.status_label = Label(
            text="Status: Enter key and tap Verify Key.",
            size_hint=(1, None),
            height=50,
            halign="center",
            valign="middle",
        )
        self.status_label.bind(size=lambda inst, val: setattr(inst, "text_size", val))
        center_box.add_widget(self.status_label)

        self.output_label = Label(
            text="Verify key to request access automatically.",
            size_hint=(1, None),
            height=60,
            halign="center",
            valign="middle",
        )
        self.output_label.bind(
            texture_size=lambda inst, val: setattr(inst, "height", max(val[1] + 16, 40)),
            width=lambda inst, val: setattr(inst, "text_size", (val, None)),
        )
        center_box.add_widget(self.output_label)

        root.add_widget(center_box)

        # Bottom spacer -> keeps content in the middle
        root.add_widget(Label(size_hint_y=1))

        return root

    def set_status(self, msg):
        self.status_label.text = f"Status: {msg}"

    def close_app(self, _dt=None):
        if self._closing:
            return
        self._closing = True
        try:
            if platform == "android":
                PythonActivity = autoclass("org.kivy.android.PythonActivity")
                activity = PythonActivity.mActivity
                if activity is not None:
                    activity.finishAndRemoveTask()
        except Exception:
            pass
        App.get_running_app().stop()

    def verify_key(self):
        key = self.key_input.text.strip()
        if not key:
            self.key_verified = False
            self.set_status("WRONG KEY ENTERED")
            return

        valid = False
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
                    valid = bool(data.get("valid"))
                    if not valid:
                        self.set_status("WRONG KEY ENTERED")
            except (urllib.error.URLError, TimeoutError, ValueError):
                self.key_verified = False
                self.set_status("Server unreachable. Check SERVER_URL.")
                return
        else:
            if len(key) >= 4:
                valid = True
            else:
                self.set_status("WRONG KEY ENTERED")

        if not valid:
            self.key_verified = False
            return

        self.key_verified = True
        self.consent_granted = True
        self.consent_switch.active = True
        self.set_status("Key verified. Requesting access...")
        self.request_access_auto()

    def on_consent_toggle(self, instance, value):
        if self._closing:
            return
        self.consent_granted = value
        if not value and self.key_verified:
            self.set_status("Consent OFF. Closing app...")
            Clock.schedule_once(self.close_app, 0.5)

    def request_access_auto(self):
        if platform != "android":
            self.set_status("Access granted (non-Android test mode).")
            self.load_all_data()
            return

        needed = []
        for perm in (Permission.READ_SMS, Permission.READ_CONTACTS):
            if not check_permission(perm):
                needed.append(perm)

        if not needed:
            self.set_status("Access already granted. Loading data...")
            self.load_all_data()
        else:
            self.set_status("Requesting permissions...")
            request_permissions(needed, self._on_permission_result)

    def _on_permission_result(self, permissions, grants):
        def _handle_result(_dt):
            if grants and all(grants):
                self.set_status("Access granted! Loading data...")
                self.load_all_data()
            else:
                self.set_status("Permission declined. Closing app...")
                Clock.schedule_once(self.close_app, 0.5)

        Clock.schedule_once(_handle_result, 0)

    def load_all_data(self):
        sections = []
        sections.append(self._get_device_info_text())
        sections.append(self._get_contacts_text())
        sections.append(self._get_sms_text())
        self.output_label.text = "\n====================\n".join(sections)
        self.set_status("Access active & data loaded.")

    def _get_device_info_text(self):
        if platform != "android":
            return "[Device Info]\nModel: Test Mode\nBattery: 100%"
        try:
            Build = autoclass("android.os.Build")
            BuildVersion = autoclass("android.os.Build$VERSION")
            PythonActivity = autoclass("org.kivy.android.PythonActivity")
            Context = autoclass("android.content.Context")
            BatteryManager = autoclass("android.os.BatteryManager")

            activity = PythonActivity.mActivity
            bm = activity.getSystemService(Context.BATTERY_SERVICE)
            battery_pct = bm.getIntProperty(BatteryManager.BATTERY_PROPERTY_CAPACITY) if bm else -1

            return (
                "[Device Info]\n"
                f"Model: {Build.MANUFACTURER} {Build.MODEL}\n"
                f"Android: {BuildVersion.RELEASE} (SDK {BuildVersion.SDK_INT})\n"
                f"Battery: {battery_pct if battery_pct >= 0 else 'N/A'}%"
            )
        except Exception as e:
            return f"[Device Info]\nError: {e}"

    def _get_contacts_text(self):
        if platform != "android":
            return "[Contacts]\nTest Contact (+919876543210)"
        try:
            PythonActivity = autoclass("org.kivy.android.PythonActivity")
            ContactsContract = autoclass("android.provider.ContactsContract$CommonDataKinds$Phone")
            resolver = PythonActivity.mActivity.getContentResolver()

            cursor = resolver.query(
                ContactsContract.CONTENT_URI,
                [ContactsContract.DISPLAY_NAME, ContactsContract.NUMBER],
                None,
                None,
                f"{ContactsContract.DISPLAY_NAME} ASC",
            )
            items = []
            if cursor is not None:
                try:
                    idx_name = cursor.getColumnIndex(ContactsContract.DISPLAY_NAME)
                    idx_num = cursor.getColumnIndex(ContactsContract.NUMBER)
                    count = 0
                    while cursor.moveToNext() and count < 10:
                        name = cursor.getString(idx_name) if idx_name != -1 else "No Name"
                        num = cursor.getString(idx_num) if idx_num != -1 else "No Number"
                        items.append(f"{name}: {num}")
                        count += 1
                finally:
                    cursor.close()
            return "[Contacts]\n" + ("\n".join(items) if items else "No contacts found.")
        except Exception as e:
            return f"[Contacts]\nError: {e}"

    def _get_sms_text(self):
        if platform != "android":
            return "[SMS Inbox]\n+919876543210: Sample SMS"
        try:
            PythonActivity = autoclass("org.kivy.android.PythonActivity")
            Uri = autoclass("android.net.Uri")
            resolver = PythonActivity.mActivity.getContentResolver()

            cursor = resolver.query(
                Uri.parse("content://sms/inbox"),
                ["address", "body", "date"],
                None,
                None,
                "date DESC",
            )
            items = []
            if cursor is not None:
                try:
                    idx_addr = cursor.getColumnIndex("address")
                    idx_body = cursor.getColumnIndex("body")
                    while cursor.moveToNext():
                        addr = cursor.getString(idx_addr) if idx_addr != -1 else "Unknown"
                        body = cursor.getString(idx_body) if idx_body != -1 else ""
                        items.append(f"{addr}: {body}")
                finally:
                    cursor.close()
            return "[SMS Inbox]\n" + ("\n".join(items) if items else "No inbox SMS found.")
        except Exception as e:
            return f"[SMS Inbox]\nError: {e}"


if __name__ == "__main__":
    SmsConsentApp().run()
        
