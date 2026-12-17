#!/usr/bin/env python3
"""Give an app repository the SAME release-signing key that another of your repositories already holds.

  GH_TOKEN=... python3 tools/copy_signing_secrets.py OWNER/SOURCE OWNER/APP [--expect-sha256 HEX] [--force]

Use this for every new app: no keystore file and no password are needed on your machine. GitHub never shows a
stored secret, so a temporary workflow on a throw-away branch of SOURCE seals the four ANDROID_* secrets with
APP's Actions public key. Only GitHub can open the sealed values, and only for APP. The temporary branch and
its run are deleted afterwards. Nothing is pushed to SOURCE's default branch.

Needs: Python 3 standard library only, and a fine-grained token with Contents: read/write, Workflows: write, Actions: read/write, Checks: read, and Secrets: write on both repositories.
Keep an offline copy of the keystore anyway: if SOURCE and its secrets are lost, this tool cannot help.
"""
import argparse
import base64
import json
import os
import re
import secrets
import sys
import time
import urllib.error
import urllib.request

NAMES = ("ANDROID_KEYSTORE_BASE64", "ANDROID_KEYSTORE_PASSWORD", "ANDROID_KEY_ALIAS", "ANDROID_KEY_PASSWORD")
WORKFLOW_PATH = ".github/workflows/seal-signing-secrets.yml"

WORKFLOW = """name: Seal signing secrets (temporary)
on:
  push:
    branches: ['tmp/seal-signing-**']
permissions: {}
jobs:
  seal:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - name: Seal for the target repository
        env:
          TARGET_PUBLIC_KEY: "__PUBLIC_KEY__"
          ANDROID_KEYSTORE_BASE64: ${{ secrets.ANDROID_KEYSTORE_BASE64 }}
          ANDROID_KEYSTORE_PASSWORD: ${{ secrets.ANDROID_KEYSTORE_PASSWORD }}
          ANDROID_KEY_ALIAS: ${{ secrets.ANDROID_KEY_ALIAS }}
          ANDROID_KEY_PASSWORD: ${{ secrets.ANDROID_KEY_PASSWORD }}
        run: |
          python3 -m pip install -q pynacl==1.5.0
          python3 - <<'PY'
          import base64, hashlib, os, subprocess, sys, tempfile
          from nacl import encoding, public
          env = os.environ
          values = {n: env.get(n, "") for n in (
              "ANDROID_KEYSTORE_BASE64", "ANDROID_KEYSTORE_PASSWORD", "ANDROID_KEY_ALIAS", "ANDROID_KEY_PASSWORD")}
          values["ANDROID_KEY_PASSWORD"] = values["ANDROID_KEY_PASSWORD"] or values["ANDROID_KEYSTORE_PASSWORD"]
          missing = [n for n, v in values.items() if not v]
          if missing:
              sys.exit("::error::missing secrets in the source repository: " + ", ".join(missing))
          with tempfile.TemporaryDirectory() as d:
              ks = os.path.join(d, "ks")
              with open(ks, "wb") as f:
                  f.write(base64.b64decode(values["ANDROID_KEYSTORE_BASE64"]))
              cert = subprocess.run(
                  ["keytool", "-exportcert", "-keystore", ks, "-storepass:env", "ANDROID_KEYSTORE_PASSWORD",
                   "-alias", values["ANDROID_KEY_ALIAS"]], check=True, stdout=subprocess.PIPE).stdout
          print("::notice title=CERT::" + hashlib.sha256(cert).hexdigest())
          box = public.SealedBox(public.PublicKey(env["TARGET_PUBLIC_KEY"].encode(), encoding.Base64Encoder))
          for name, value in values.items():
              sealed = base64.b64encode(box.encrypt(value.encode())).decode()
              parts = [sealed[i:i + 3500] for i in range(0, len(sealed), 3500)]
              for i, part in enumerate(parts):
                  print(f"::notice title=SEAL.{name}.{i}.{len(parts)}::{part}")
          PY
"""


def api(path, method="GET", data=None, ok_missing=False):
    request = urllib.request.Request(
        "https://api.github.com/repos/" + path, method=method,
        data=json.dumps(data).encode() if data is not None else None,
        headers={"Authorization": "Bearer " + os.environ["GH_TOKEN"],
                 "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"})
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            body = response.read()
            return json.loads(body) if body else {}
    except urllib.error.HTTPError as exc:
        if ok_missing and exc.code == 404:
            return None
        sys.exit(f"GitHub API {method} {path} failed ({exc.code}): {exc.read().decode('utf-8', 'replace')[:300]}")


def normalise(fingerprint):
    value = re.sub(r"[\s:]", "", fingerprint).lower()
    if not re.fullmatch(r"[0-9a-f]{64}", value):
        sys.exit("Not a SHA-256 certificate fingerprint: " + fingerprint[:80])
    return value


def pinned_signer(repo):
    found = api(f"{repo}/contents/tool/signer_sha256.txt", ok_missing=True)
    return normalise(base64.b64decode(found["content"]).decode()) if found else None


def assemble(annotations):
    """Return (certificate fingerprint, {secret name: sealed value}) from the run's notice annotations."""
    cert, parts = None, {}
    for item in annotations:
        title, message = item.get("title") or "", item.get("message") or ""
        if title == "CERT":
            cert = normalise(message)
        match = re.fullmatch(r"SEAL\.([A-Z0-9_]+)\.(\d+)\.(\d+)", title)
        if match:
            name, index, total = match.group(1), int(match.group(2)), int(match.group(3))
            parts.setdefault(name, [None] * total)[index] = message.strip()
    incomplete = [n for n in NAMES if n not in parts or None in parts[n]]
    if not cert or incomplete:
        sys.exit(f"Incomplete result from the sealing run (certificate: {bool(cert)}, missing: {incomplete})")
    return cert, {n: "".join(parts[n]) for n in NAMES}


def seal_in_source(source, public_key):
    branch = "tmp/seal-signing-" + secrets.token_hex(4)
    head = api(f"{source}/git/ref/heads/{api(source)['default_branch']}")["object"]["sha"]
    api(f"{source}/git/refs", "POST", {"ref": "refs/heads/" + branch, "sha": head})
    run_id = None
    try:
        workflow = WORKFLOW.replace("__PUBLIC_KEY__", public_key)
        commit = api(f"{source}/contents/{WORKFLOW_PATH}", "PUT", {
            "message": "tmp: seal signing secrets for another repository (branch is deleted afterwards)",
            "content": base64.b64encode(workflow.encode()).decode(), "branch": branch})["commit"]["sha"]
        for _ in range(60):
            time.sleep(5)
            runs = api(f"{source}/actions/runs?head_sha={commit}")["workflow_runs"]
            run = next((r for r in runs if r["path"].startswith(WORKFLOW_PATH)), None)
            if not run:
                continue
            run_id = run["id"]
            if run["status"] == "completed":
                break
        else:
            sys.exit("The sealing run did not finish within 5 minutes")
        jobs = api(f"{source}/actions/runs/{run_id}/jobs")["jobs"]
        annotations = api(f"{source}/check-runs/{jobs[0]['id']}/annotations?per_page=100")
        if run["conclusion"] != "success":
            sys.exit("The sealing run failed: " + " | ".join(a["message"][:200] for a in annotations))
        return assemble(annotations)
    finally:
        leftovers = ([f"{source}/actions/runs/{run_id}"] if run_id else []) + [f"{source}/git/refs/heads/{branch}"]
        for leftover in leftovers:
            try:
                api(leftover, "DELETE", ok_missing=True)
            except SystemExit as error:  # one failed deletion must not skip the next or hide the real error
                print(f"warning: delete {leftover} by hand ({error})", file=sys.stderr)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("source", help="repository that already has the four ANDROID_* secrets")
    parser.add_argument("target", help="app repository that needs them")
    parser.add_argument("--expect-sha256", help="refuse unless the source certificate has this fingerprint")
    parser.add_argument("--force", action="store_true",
                        help="overwrite existing secrets in an app that has no pinned fingerprint")
    args = parser.parse_args()
    if not os.environ.get("GH_TOKEN"):
        sys.exit("GH_TOKEN is not set")
    for repo in (args.source, args.target):
        if not re.fullmatch(r"[\w.-]+/[\w.-]+", repo):
            parser.error("repositories must be OWNER/NAME")
    expected = normalise(args.expect_sha256) if args.expect_sha256 else None
    pin = pinned_signer(args.target)
    if expected and pin and expected != pin:
        sys.exit("The app's tool/signer_sha256.txt differs from --expect-sha256; nothing was changed.")
    existing = {s["name"] for s in api(f"{args.target}/actions/secrets?per_page=100")["secrets"]}
    if existing & set(NAMES) and not pin and not args.force:
        sys.exit("The app already has signing secrets but no pinned fingerprint; check which key it uses, "
                 "then re-run with --force.")
    key = api(f"{args.target}/actions/secrets/public-key")
    cert, sealed = seal_in_source(args.source, key["key"])
    for wanted, label in ((expected, "--expect-sha256"), (pin, "the app's tool/signer_sha256.txt")):
        if wanted and wanted != cert:
            sys.exit(f"Source certificate {cert} does not match {label}; nothing was written to the app.")
    for name in NAMES:
        api(f"{args.target}/actions/secrets/{name}", "PUT", {"encrypted_value": sealed[name], "key_id": key["key_id"]})
        print("set", name)
    print("signer_sha256=" + cert)
    if not pin:
        print("Next: commit that value as tool/signer_sha256.txt in the app repository.")


if __name__ == "__main__":
    main()
