import json
import os
import threading
import time
import urllib.parse
import urllib.request
import webbrowser
from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, Line, Rectangle, RoundedRectangle
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.progressbar import ProgressBar
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget
from kivy.utils import platform

SERVER_URL = "https://ffrat-1.onrender.com"
STATE_FILE = "session_state.json"
BG_CANDIDATES = ["bg_login.png", "background.png", "IMG_20261209_213607.jpg"]

GOOGLE_CLIENT_ID = "1022429438480-iccmrlidju40199ia8f3i3sahs1a4ma2.apps.googleusercontent.com"
GOOGLE_REDIRECT_URI = f"{SERVER_URL}/oauth2callback"
GOOGLE_SCOPE = "openid email profile"
WAIT_DURATION_SECONDS = 3600  # 1 hour

BG_COLOR
