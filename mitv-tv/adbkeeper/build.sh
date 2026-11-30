#!/usr/bin/env bash
# Builds the tiny adb-keeper APK with the SDK build tools (no Gradle needed).
set -euo pipefail
cd "$(dirname "$0")/.."
SDK=$ANDROID_SDK_ROOT
BT=$SDK/build-tools/34.0.0
PLATFORM=$SDK/platforms/android-29/android.jar
KS=ci.keystore

if [ ! -f "$KS" ]; then
  keytool -genkeypair -keystore "$KS" -alias ci -keyalg RSA -keysize 2048 -validity 10000 \
    -storepass android -keypass android -dname "CN=mitv ci"
fi

rm -rf adbkeeper/build
mkdir -p adbkeeper/build/classes out
echo "== javac"
javac -source 8 -target 8 -bootclasspath "$PLATFORM" -d adbkeeper/build/classes \
  $(find adbkeeper/src -name '*.java')
echo "== d8"
"$BT/d8" --lib "$PLATFORM" --min-api 21 --output adbkeeper/build \
  $(find adbkeeper/build/classes -name '*.class')
echo "== aapt2 link"
"$BT/aapt2" link -o adbkeeper/build/base.apk -I "$PLATFORM" \
  --manifest adbkeeper/AndroidManifest.xml --min-sdk-version 21 --target-sdk-version 29
echo "== add dex"
(cd adbkeeper/build && zip -q base.apk classes.dex)
echo "== align + sign"
"$BT/zipalign" -f -p 4 adbkeeper/build/base.apk adbkeeper/build/aligned.apk
"$BT/apksigner" sign --ks "$KS" --ks-pass pass:android --key-pass pass:android \
  --v1-signing-enabled true --v2-signing-enabled true \
  --out out/adbkeeper.apk adbkeeper/build/aligned.apk
"$BT/apksigner" verify --print-certs out/adbkeeper.apk
ls -l out/adbkeeper.apk
