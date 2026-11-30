[app]

title = My BH Cost
package.name = mybhcost
package.domain = org.ayyappan
source.dir = .
source.include_exts = py,png,jpg,jpeg,kv,atlas
version = 1.0
requirements = python3,kivy,openpyxl
orientation = portrait
fullscreen = 0

[buildozer]

log_level = 2
warn_on_root = 1

[app:android]

android.api = 35
android.minapi = 23
android.archs = arm64-v8a
android.accept_sdk_license = True
