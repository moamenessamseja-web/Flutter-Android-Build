#!/usr/bin/env python3
"""Create (once) or reuse the permanent Android Release keystore and provision one app repo.

Run from the root of the target app repository:
  GH_TOKEN=... python3 /path/to/Flutter-Android-Build/tools/create_release_keystore.py OWNER/APP
  GH_TOKEN=... python3 /path/to/Flutter-Android-Build/tools/create_release_keystore.py OWNER/ANOTHER_APP --keystore ~/.android-release-keys/moamen-release.p12

The first run creates the key outside the repository. Later apps must use the SAME keystore path.
The script uploads GitHub Actions secrets and writes tool/signer_sha256.txt locally; commit that file.
Keep two offline backups of the .p12 file. Never commit or upload it as a repository file.
"""
import argparse
import base64
import getpass
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import urllib.error
import urllib.request

ALIAS_DEFAULT = "moamen-release"
def run(command, *, env=None, capture=False):
    return subprocess.run(
        command,
        check=True,
        text=True,
        stdout=subprocess.PIPE if capture else None,
        stderr=subprocess.PIPE if capture else None,
        env=env,
    )


def api(repo, token, path, data=None, method="GET"):
    url = f"https://api.github.com/repos/{repo}/{path}"
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    body = json.dumps(data).encode() if data is not None else None
    request = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request) as response:
            raw = response.read()
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")
        raise RuntimeError(f"GitHub API {method} {path} failed ({exc.code}): {detail}") from exc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", help="GitHub repository in owner/name form")
    parser.add_argument("--keystore", help="existing/new PKCS12 path; default ~/.android-release-keys/moamen-release.p12")
    parser.add_argument("--alias", default=ALIAS_DEFAULT)
    parser.add_argument("--replace-pin", action="store_true", help="replace an existing different tool/signer_sha256.txt")
    args = parser.parse_args()

    if "/" not in args.repo or args.repo.count("/") != 1:
        parser.error("repo must be OWNER/NAME")
    token = os.environ.get("GH_TOKEN")
    if not token:
        sys.exit("GH_TOKEN is not set; provide a fine-grained token with Actions: write and Contents: read on the target repo")

    keystore = Path(args.keystore).expanduser() if args.keystore else Path.home() / ".android-release-keys" / "moamen-release.p12"
    keystore.parent.mkdir(parents=True, exist_ok=True)
    if keystore.resolve().is_relative_to(Path.cwd().resolve()):
        sys.exit("Refusing to place the private keystore inside the current repository; use a path under your home directory.")
    password = getpass.getpass("Release keystore password (will not be displayed): ")
    if len(password) < 16:
        sys.exit("Use a password of at least 16 characters.")
    confirm = getpass.getpass("Repeat password: ")
    if password != confirm:
        sys.exit("Passwords do not match.")

    env = os.environ.copy()
    env["KS_PASS"] = password
    if not keystore.exists():
        run([
            "keytool", "-genkeypair", "-noprompt",
            "-keystore", str(keystore), "-storetype", "PKCS12",
            "-storepass:env", "KS_PASS", "-keypass:env", "KS_PASS",
            "-alias", args.alias, "-keyalg", "RSA", "-keysize", "4096",
            "-validity", "10000",
            "-dname", "CN=Moamen Android Release,O=Moamen,C=EG",
        ], env=env)
        os.chmod(keystore, 0o600)
    else:
        run([
            "keytool", "-list", "-keystore", str(keystore),
            "-storetype", "PKCS12", "-storepass:env", "KS_PASS",
            "-alias", args.alias,
        ], env=env)

    cert = subprocess.run([
        "keytool", "-exportcert", "-keystore", str(keystore),
        "-storetype", "PKCS12", "-storepass:env", "KS_PASS",
        "-alias", args.alias,
    ], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env).stdout
    fingerprint = hashlib.sha256(cert).hexdigest()
    blob = base64.b64encode(keystore.read_bytes()).decode()
    pin = Path("tool/signer_sha256.txt")
    if pin.exists():
        existing = pin.read_text(encoding="utf-8").strip().lower().replace(":", "")
        if existing != fingerprint and not args.replace_pin:
            sys.exit("Existing tool/signer_sha256.txt differs. Review it; use --replace-pin only for an intentional key rotation.")

    try:
        from nacl import encoding, public
    except ImportError:
        sys.exit("Missing PyNaCl. Install it with: python3 -m pip install pynacl")

    public_key = api(args.repo, token, "actions/secrets/public-key")
    box = public.SealedBox(public.PublicKey(public_key["key"].encode(), encoding.Base64Encoder))
    values = (
        ("ANDROID_KEYSTORE_BASE64", blob),
        ("ANDROID_KEYSTORE_PASSWORD", password),
        ("ANDROID_KEY_ALIAS", args.alias),
        ("ANDROID_KEY_PASSWORD", password),
    )
    for name, value in values:
        encrypted = base64.b64encode(box.encrypt(value.encode())).decode()
        api(args.repo, token, f"actions/secrets/{name}", {
            "encrypted_value": encrypted,
            "key_id": public_key["key_id"],
        }, method="PUT")
        print(f"Configured GitHub Actions secret: {name}")

    pin = Path("tool/signer_sha256.txt")
    pin.parent.mkdir(parents=True, exist_ok=True)
    if pin.exists():
        existing = pin.read_text(encoding="utf-8").strip().lower().replace(":", "")
        if existing != fingerprint and not args.replace_pin:
            sys.exit("Existing tool/signer_sha256.txt differs. Review it; use --replace-pin only for an intentional key rotation.")
    pin.write_text(fingerprint + "\\n", encoding="utf-8")
    os.chmod(pin, 0o644)

    print(f"signer_sha256={fingerprint}")
    print(f"keystore_path={keystore}")
    print("Fingerprint written to tool/signer_sha256.txt. Commit that file; do NOT commit the keystore.")
    print("For every future app, rerun this script with the same --keystore path and that app's repo name.")


if __name__ == "__main__":
    main()
