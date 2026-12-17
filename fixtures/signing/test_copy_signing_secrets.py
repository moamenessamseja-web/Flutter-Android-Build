#!/usr/bin/env python3
"""Offline test of tools/copy_signing_secrets.py: runs the workflow's sealing script on a throw-away keystore,
opens the sealed values with a throw-away private key and checks they are byte-for-byte the originals.
Needs keytool and PyNaCl."""
import base64, importlib.util, os, subprocess, sys, tempfile, textwrap, types
from pathlib import Path
from nacl import encoding, public

tool = Path(__file__).resolve().parents[2] / "tools" / "copy_signing_secrets.py"
spec = importlib.util.spec_from_file_location("copy_signing_secrets", tool)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

script = textwrap.dedent(m.WORKFLOW.split("python3 - <<'PY'\n", 1)[1].rsplit("\n          PY", 1)[0])
private = public.PrivateKey.generate()
public_b64 = private.public_key.encode(encoding.Base64Encoder).decode()

with tempfile.TemporaryDirectory() as d:
    ks = os.path.join(d, "t.p12")
    password = "throw-away-password-123"
    subprocess.run(["keytool", "-genkeypair", "-keystore", ks, "-storetype", "PKCS12", "-storepass", password,
                    "-alias", "test", "-keyalg", "RSA", "-keysize", "4096", "-validity", "30",
                    "-dname", "CN=test"], check=True, capture_output=True)
    originals = {"ANDROID_KEYSTORE_BASE64": base64.b64encode(Path(ks).read_bytes()).decode(),
                 "ANDROID_KEYSTORE_PASSWORD": password, "ANDROID_KEY_ALIAS": "test",
                 "ANDROID_KEY_PASSWORD": ""}  # empty: must fall back to the store password
    env = dict(os.environ, TARGET_PUBLIC_KEY=public_b64, **originals)
    out = subprocess.run([sys.executable, "-c", script], env=env, check=True, capture_output=True, text=True).stdout
    pem = subprocess.run(["keytool", "-list", "-v", "-keystore", ks, "-storepass", password],
                         check=True, capture_output=True, text=True).stdout

notices = []
for line in out.splitlines():
    assert line.startswith("::notice title="), line
    title, message = line[len("::notice title="):].split("::", 1)
    notices.append({"title": title, "message": message})
assert len(notices) <= 10, "GitHub keeps only 10 notices per step"
cert, sealed = m.assemble(notices)
assert m.normalise(pem.split("SHA256: ")[1].split()[0]) == cert, "fingerprint differs from keytool -list"
box = public.SealedBox(private)
opened = {n: box.decrypt(base64.b64decode(v)).decode() for n, v in sealed.items()}
assert opened == dict(originals, ANDROID_KEY_PASSWORD=password)
assert all(v not in out for v in (password, originals["ANDROID_KEYSTORE_BASE64"])), "plaintext in the log"

# A truncated result must be refused, never partially uploaded.
try:
    m.assemble(notices[:-1])
except SystemExit:
    pass
else:
    raise AssertionError("an incomplete result was accepted")
print(f"copy_signing_secrets: OK ({len(notices)} notices)")
