#!/usr/bin/env python3
"""Sign the Approved list, so Flash knows it is this one.

Flash only takes catalog.json when catalog.json.sig beside it is a good
Ed25519 signature of its exact bytes, by a key Flash ships with. Signing
also raises "serial" by one, and Flash never goes back to a list with a
lower serial than one it has taken, so an old list can't be replayed.

    python3 sign.py keygen   make your signing key (once), and print the
                             line Flash needs to trust it
    python3 sign.py          sign catalog.json after changing it
    python3 sign.py check    whether catalog.json.sig is good

The key is kept at ~/.flash-catalog/signing.key (or FLASH_CATALOG_KEY),
outside this folder, readable only by you. Never commit it. With the
hook turned on (git config core.hooksPath hooks), committing a changed
catalog.json signs it by itself.

Needs the cryptography package (pip install cryptography), which Flash
already uses.
"""

import base64
import json
import os
import re
import sys
from pathlib import Path

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)

HERE = Path(__file__).resolve().parent
CATALOG = HERE / "catalog.json"
SIGNATURE = HERE / "catalog.json.sig"
# The public keys, for "check" here; Flash keeps its own copy.
KEYS = HERE / "keys.txt"
KEY = Path(os.environ.get("FLASH_CATALOG_KEY")
           or Path.home() / ".flash-catalog" / "signing.key")


def public_line(private: Ed25519PrivateKey) -> str:
    raw = private.public_key().public_bytes(
        serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    return base64.b64encode(raw).decode()


def load_key() -> Ed25519PrivateKey:
    try:
        raw = base64.b64decode(KEY.read_text().strip(), validate=True)
    except (OSError, ValueError):
        sys.exit(f"No signing key at {KEY}. Make one with: "
                 "python3 sign.py keygen")
    return Ed25519PrivateKey.from_private_bytes(raw)


def keygen() -> None:
    if KEY.exists():
        sys.exit(f"There is already a key at {KEY}; it was left as it is.")
    private = Ed25519PrivateKey.generate()
    raw = private.private_bytes(serialization.Encoding.Raw,
                                serialization.PrivateFormat.Raw,
                                serialization.NoEncryption())
    KEY.parent.mkdir(parents=True, exist_ok=True)
    os.chmod(KEY.parent, 0o700)
    fd = os.open(KEY, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w") as out:
        out.write(base64.b64encode(raw).decode() + "\n")
    line = public_line(private)
    with KEYS.open("a") as out:
        out.write(line + "\n")
    print(f"Your signing key is at {KEY}. Keep it there, and keep a copy "
          "somewhere safe: a lost key means a new one, and a new Flash.")
    print("Its public half, added to keys.txt here. Flash trusts it once "
          "this line is in flash/web/store/catalog-keys.txt:")
    print()
    print(line)


def trusted() -> list:
    try:
        lines = KEYS.read_text().splitlines()
    except OSError:
        return []
    keys = []
    for line in lines:
        line = line.split("#", 1)[0].strip()
        if line:
            keys.append(Ed25519PublicKey.from_public_bytes(
                base64.b64decode(line, validate=True)))
    return keys


def good(body: bytes, keys: list) -> bool:
    try:
        signature = base64.b64decode(SIGNATURE.read_text().strip(),
                                     validate=True)
    except (OSError, ValueError):
        return False
    for key in keys:
        try:
            key.verify(signature, body)
            return True
        except InvalidSignature:
            continue
    return False


def sign() -> None:
    private = load_key()
    text = CATALOG.read_text(encoding="utf-8")
    data = json.loads(text)  # a broken file is never signed
    mine = [private.public_key()]
    if not good(text.encode(), mine):
        # Changed since it was last signed: one more than before.
        serial = data.get("serial", 0) + 1
        found = re.search(r'("serial"\s*:\s*)(\d+)', text)
        if found:
            text = text[:found.start(2)] + str(serial) + text[found.end(2):]
        else:
            text = text.replace("{", f'{{\n  "serial": {serial},', 1)
        json.loads(text)
        CATALOG.write_text(text, encoding="utf-8")
    body = CATALOG.read_bytes()
    SIGNATURE.write_text(base64.b64encode(private.sign(body)).decode()
                         + "\n")
    print(f"Signed catalog.json, serial {json.loads(body)['serial']}.")


def check() -> None:
    keys = trusted()
    if not keys:
        print("No public key in keys.txt yet: run python3 sign.py keygen.")
        return
    if not good(CATALOG.read_bytes(), keys):
        sys.exit("catalog.json.sig doesn't match catalog.json: run "
                 "python3 sign.py and commit both.")
    print("catalog.json.sig is good.")


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "sign"
    {"keygen": keygen, "sign": sign, "check": check}.get(
        what, lambda: sys.exit(__doc__))()
