
[app]
title = Tirelire Goals
package.name = tireliregoals
package.domain = com.xrtechnologie
source.dir = .
source.include_exts = py,kv,png,jpg,json,ttf
version = 1.0.0
requirements = python3,kivy
orientation = portrait
fullscreen = 0

android.permissions = VIBRATE
android.api = 35
android.minapi = 24
android.ndk = 27c
android.accept_sdk_license = True
android.archs = arm64-v8a, armeabi-v7a

[buildozer]
log_level = 2
warn_on_root = 1
