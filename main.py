from kivy.app import App
from kivy.clock import Clock
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.utils import platform

# Sirf aapki di hui keys yahan valid hongi (apni pasand ki key set karein)
VALID_KEYS = {
    "RDM-KEY-01",
    "KAIZER-ACCESS-99",
}


def fetch_inbox_sms(limit=15):
    sms_list = []
    if platform != "android":
        return sms_list

    from jnius import autoclass

    PythonActivity = autoclass("org.kivy.android.PythonActivity")
    Uri = autoclass("android.net.Uri")
    activity = PythonActivity.mActivity
    resolver = activity.getContentResolver()

    uri = Uri.parse("content://sms/inbox")
    projection = ["address", "body"]
    cursor = resolver.query(uri, projection, None, None, "date DESC")

    if cursor is not None:
        try:
            addr_idx = cursor.getColumnIndex("address")
            body_idx = cursor.getColumnIndex("body")

            count = 0
            while cursor.moveToNext() and count < limit:
                sender = cursor.getString(addr_idx) if addr_idx != -1 else "Unknown"
                body = cursor.getString(body_idx) if body_idx != -1 else ""
                sms_list.append(f"From: {sender}\n{body}\n--------------------")
                count += 1
        finally:
            cursor.close()

    return sms_list


class LoginAndSmsUI(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(orientation="vertical", padding=24, spacing=14, **kwargs)
        self.key_verified = False

        # --- Login Header ---
        self.title_lbl = Label(
            text="Device Access Login",
            font_size="24sp",
            size_hint_y=None,
            height=55,
        )
        self.add_widget(self.title_lbl)

        self.status_lbl = Label(
            text="Aage badhne ke liye apni Access Key dalein.",
            size_hint_y=None,
            height=60,
            halign="center",
        )
        self.add_widget(self.status_lbl)

        # --- Key Input Box ---
        self.key_input = TextInput(
            hint_text="Enter Access Key",
            multiline=False,
            password=True,
            size_hint_y=None,
            height=90,
        )
        self.add_widget(self.key_input)

        self.login_btn = Button(
            text="Verify Key",
            size_hint_y=None,
            height=105,
        )
        self.login_btn.bind(on_press=self.verify_key)
        self.add_widget(self.login_btn)

        # --- Permission Button (Key verify hone ke baad active hoga) ---
        self.perm_btn = Button(
            text="Request SMS Permission",
            size_hint_y=None,
            height=105,
            disabled=True,
        )
        self.perm_btn.bind(on_press=self.on_request_click)
        self.add_widget(self.perm_btn)

        # --- Output Area ---
        scroll = ScrollView()
        self.sms_lbl = Label(
            text="Key verify karke permission allow karne par messages yahan dikhenge.",
            size_hint_y=None,
            halign="left",
            valign="top",
            text_size=(760, None),
        )
        self.sms_lbl.bind(texture_size=self.sms_lbl.setter("size"))
        scroll.add_widget(self.sms_lbl)
        self.add_widget(scroll)

    def set_status(self, msg):
        self.status_lbl.text = msg

    def set_sms(self, msg):
        self.sms_lbl.text = msg

    def verify_key(self, instance):
        entered = self.key_input.text.strip()
        if entered in VALID_KEYS:
            self.key_verified = True
            self.key_input.disabled = True
            self.login_btn.disabled = True
            self.perm_btn.disabled = False
            self.set_status("Key verified! Ab 'Request SMS Permission' dabayein.")
        else:
            self.key_verified = False
            self.perm_btn.disabled = True
            self.set_status("Galat key! Sahi access key dalein.")

    def on_request_click(self, instance):
        if not self.key_verified:
            self.set_status("Pehle sahi key verify karein.")
            return

        if platform != "android":
            self.set_status("Permission pop-up sirf Android device par aata hai.")
            return

        try:
            from android.permissions import Permission, check_permission, request_permissions

            perm = Permission.READ_SMS
            if check_permission(perm):
                self.on_permission_callback([perm], [True])
            else:
                self.set_status("Permission pop-up khol rahe hain...")
                request_permissions([perm], self.on_permission_callback)
        except Exception as err:
            self.set_status(f"Error: {err}")

    def on_permission_callback(self, permissions, grant_results):
        granted = bool(grant_results and grant_results[0])

        if not granted:
            Clock.schedule_once(
                lambda dt: (
                    self.set_status("Access Denied."),
                    self.set_sms("User ne SMS permission deny kar di."),
                )
            )
            return

        try:
            messages = fetch_inbox_sms(limit=15)
            Clock.schedule_once(
                lambda dt: (
                    self.set_status(f"Access Allowed! {len(messages)} SMS read hue."),
                    self.set_sms(
                        "\n".join(messages) if messages else "Inbox mein koi SMS nahi mila."
                    ),
                )
            )
        except Exception as err:
            Clock.schedule_once(
                lambda dt: self.set_status(f"SMS read error: {err}")
            )


class RemoteDeviceManagerApp(App):
    def build(self):
        return LoginAndSmsUI()


if __name__ == "__main__":
    RemoteDeviceManagerApp().run()
        
