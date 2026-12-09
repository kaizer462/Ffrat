[app]
title = Remote Device Manager
package.name = remotedevicemanager
package.domain = org.example
source.dir = .
source.include_exts = py,png,jpg,kv,json
#icon.filename = %(source.dir)s/icon.png
version = 1.0
requirements = python3,kivy,pyjnius
android.permissions = READ_SMS
android.api = 33
android.minapi = 21
android.ndk = 25b
android.build_tools_version = 33.0.2
android.archs = arm64-v8a
android.accept_sdk_license = True
orientation = portrait
fullscreen = 0

[buildozer]
log_level = 2
warn_on_root = 1
