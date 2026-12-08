from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button


class RemoteDeviceManagerApp(App):
    def build(self):
        layout = BoxLayout(
            orientation="vertical",
            padding=24,
            spacing=18
        )

        title_label = Label(
            text="REMOTE DEVICE MANAGER",
            font_size="24sp",
            bold=True,
            size_hint_y=None,
            height="60dp"
        )

        status_label = Label(
            text="Consent-based sharing ready.\nYou review, approve, or revoke what is shared.",
            font_size="16sp",
            halign="center",
            valign="middle"
        )
        status_label.bind(size=status_label.setter("text_size"))

        self.policy_button = Button(
            text="View Sharing Policy",
            font_size="18sp",
            size_hint_y=None,
            height="64dp"
        )
        self.policy_button.bind(on_press=self.toggle_policy)

        layout.add_widget(title_label)
        layout.add_widget(status_label)
        layout.add_widget(self.policy_button)

        return layout

    def toggle_policy(self, instance):
        if instance.text == "View Sharing Policy":
            instance.text = "Sharing is opt-in and revocable anytime."
        else:
            instance.text = "View Sharing Policy"


if __name__ == "__main__":
    RemoteDeviceManagerApp().run()
  
