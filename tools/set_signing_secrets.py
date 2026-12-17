#!/usr/bin/env python3
"""Give one app repository the release-signing secrets. Run once per new app.

  GH_TOKEN=... KS_PASS=... python3 tools/set_signing_secrets.py owner/repo upload-keystore.p12 [--dry-run]

Needs openssl and `pip install pynacl`. Prints the certificate SHA-256 to put in tool/signer_sha256.txt.
"""
import base64, hashlib, json, os, re, subprocess, sys, urllib.request

args = [a for a in sys.argv[1:] if a != "--dry-run"]
dry = "--dry-run" in sys.argv
if len(args) != 2:
    sys.exit(__doc__)
repo, path = args
if not os.environ.get("KS_PASS"):
    sys.exit("KS_PASS is not set")

p = subprocess.run(["openssl", "pkcs12", "-in", path, "-passin", "env:KS_PASS", "-nokeys", "-clcerts"],
                   capture_output=True, text=True)
if p.returncode:
    sys.exit("Cannot open the keystore (wrong password or not PKCS12)")
alias = re.search(r"friendlyName: (.+)", p.stdout)
pem = re.search(r"-----BEGIN CERTIFICATE-----(.+?)-----END CERTIFICATE-----", p.stdout, re.S)
if not alias or not pem:
    sys.exit("No alias/certificate found in the keystore")
alias = alias.group(1).strip()
sha = hashlib.sha256(base64.b64decode(pem.group(1))).hexdigest()
print(f"alias={alias}\nsigner_sha256={sha}")
if dry:
    sys.exit(0)

from nacl import encoding, public

def api(url, data=None, method="GET"):
    req = urllib.request.Request(f"https://api.github.com/repos/{repo}/actions/secrets/{url}", method=method,
                                 data=json.dumps(data).encode() if data else None,
                                 headers={"Authorization": "Bearer " + os.environ["GH_TOKEN"],
                                          "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req) as r:
        body = r.read()
        return json.loads(body) if body else {}

key = api("public-key")
box = public.SealedBox(public.PublicKey(key["key"].encode(), encoding.Base64Encoder))
with open(path, "rb") as f:
    blob = base64.b64encode(f.read()).decode()
for name, value in (("ANDROID_KEYSTORE_BASE64", blob), ("ANDROID_KEYSTORE_PASSWORD", os.environ["KS_PASS"]),
                    ("ANDROID_KEY_ALIAS", alias), ("ANDROID_KEY_PASSWORD", os.environ["KS_PASS"])):
    enc = base64.b64encode(box.encrypt(value.encode())).decode()
    api(name, {"encrypted_value": enc, "key_id": key["key_id"]}, "PUT")
    print("set", name)
