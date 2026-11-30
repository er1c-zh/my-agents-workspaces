#!/usr/bin/env python3
"""Repack an Android APK under a different package name.

Only the package identity is changed (manifest package attribute, provider
authorities, custom permission names and dotted package strings in smali);
class names and class descriptors are left untouched, because they have to keep
matching the compiled code.

Set REPACK_PATCH_SMALI=0 to leave the smali string literals alone (useful when a
launcher keeps validating its original package name).

Usage: repack.py <apk> <source_package> <target_package> <output_name>
"""
import os
import re
import shutil
import subprocess
import sys

SDK = os.environ.get("ANDROID_SDK_ROOT", "/usr/local/lib/android/sdk")
BT = os.path.join(SDK, "build-tools", "34.0.0")
ZIPALIGN = os.path.join(BT, "zipalign")
APKSIGNER = os.path.join(BT, "apksigner")
KEYSTORE = "ci.keystore"
KS = "ci"
KS_PASS = "android"
PATCH_SMALI = os.environ.get("REPACK_PATCH_SMALI", "1") != "0"


def sh(cmd):
    print("+ " + cmd, flush=True)
    subprocess.run(cmd, shell=True, check=True)


def ensure_keystore():
    if os.path.exists(KEYSTORE):
        return
    sh(
        "keytool -genkeypair -keystore %s -alias %s -keyalg RSA -keysize 2048 -validity 10000 "
        "-storepass %s -keypass %s -dname \"CN=mitv ci\"" % (KEYSTORE, KS, KS_PASS, KS_PASS)
    )


def patch_manifest(path, src, tgt):
    with open(path, encoding="utf-8") as fh:
        text = fh.read()

    text, n = re.subn(
        r'(<manifest\b[^>]*?\bpackage=")' + re.escape(src) + r'"',
        r"\g<1>" + tgt + '"',
        text,
        count=1,
    )
    print("manifest package attr rewritten:", n, flush=True)

    for attr in ("android:authorities", "android:taskAffinity"):
        text, k = re.subn(
            r'(' + attr + r'=")' + re.escape(src) + r'(?=[./"])',
            r"\g<1>" + tgt,
            text,
        )
        print("%s rewritten: %d" % (attr, k), flush=True)

    text, k = re.subn(
        r'(<(?:uses-)?permission\b[^>]*?\bandroid:name=")' + re.escape(src) + r'(?=[./"])',
        r"\g<1>" + tgt,
        text,
    )
    print("permission names rewritten:", k, flush=True)

    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


def patch_smali(root, src, tgt):
    pattern = re.compile(r'"' + re.escape(src) + r'(?=[./"])')
    touched = 0
    for base, _, files in os.walk(root):
        for name in files:
            if not name.endswith(".smali"):
                continue
            path = os.path.join(base, name)
            with open(path, encoding="utf-8", errors="surrogateescape") as fh:
                text = fh.read()
            if src not in text:
                continue
            new, n = pattern.subn('"' + tgt, text)
            if n:
                with open(path, "w", encoding="utf-8", errors="surrogateescape") as fh:
                    fh.write(new)
                touched += 1
    print("smali files patched:", touched, flush=True)


def main():
    if len(sys.argv) != 5:
        raise SystemExit(__doc__)
    src, srcpkg, tgtpkg, name = sys.argv[1:5]
    if not os.path.exists(src):
        raise SystemExit("missing source apk: " + src)

    ensure_keystore()
    work = "work_" + name
    shutil.rmtree(work, ignore_errors=True)
    sh("apktool d -f -o %s %s" % (work, src))
    patch_manifest(os.path.join(work, "AndroidManifest.xml"), srcpkg, tgtpkg)
    if PATCH_SMALI:
        patch_smali(work, srcpkg, tgtpkg)
    else:
        print("smali patch disabled", flush=True)
    sh("apktool b --use-aapt2 -o %s-unsigned.apk %s" % (name, work))
    sh("%s -f -p 4 %s-unsigned.apk %s-aligned.apk" % (ZIPALIGN, name, name))
    os.makedirs("out", exist_ok=True)
    sh(
        "%s sign --ks %s --ks-key-alias %s --ks-pass pass:%s --key-pass pass:%s "
        "--v1-signing-enabled true --v2-signing-enabled true --out out/%s.apk %s-aligned.apk"
        % (APKSIGNER, KEYSTORE, KS, KS_PASS, KS_PASS, name, name)
    )
    sh("%s verify --print-certs out/%s.apk" % (APKSIGNER, name))


if __name__ == "__main__":
    main()
