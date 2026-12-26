"""Check the base manifest emitted by bundletool dump manifest on stdin."""
import sys
import xml.etree.ElementTree as ET

ANDROID = "{http://schemas.android.com/apk/res/android}"
source = ET.parse("android/AndroidManifest.xml").getroot()
bundle = ET.parse(sys.stdin).getroot()


def expect(value, expected, field):
    if value != expected:
        sys.exit(f"Bundle {field} is {value!r}, expected {expected!r}")


def permissions(manifest):
    return sorted(p.attrib[ANDROID + "name"] for p in manifest
                  if p.tag.startswith("uses-permission"))


for field in ("versionName", "versionCode"):
    expect(bundle.get(ANDROID + field), source.attrib[ANDROID + field], field)
expect(permissions(bundle), permissions(source), "permissions")

app = bundle.find("application")
if app is None:
    sys.exit("Missing application in bundle")
for field in ("debuggable", "testOnly"):
    expect(app.get(ANDROID + field, "false"), "false", field)
for field in ("allowBackup", "usesCleartextTraffic"):
    expect(app.get(ANDROID + field), "false", field)
