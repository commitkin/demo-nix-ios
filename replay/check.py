"""Verify the selected target graph, then compile the unmodified registry nix crate for iOS."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import tomllib

parser = argparse.ArgumentParser()
parser.add_argument("--commitkin", action="store_true")
args = parser.parse_args()
target = "aarch64-apple-ios"
cargo = ["cargo", "--config", "/tmp/commitkin-patch.toml"] if args.commitkin else ["cargo"]
graph = json.loads(subprocess.check_output(cargo + ["metadata", "--locked", "--format-version=1",
                                                    "--filter-platform", target]))
packages = graph["packages"]
nix, = (p for p in packages if p["name"] == "nix")
libc, = (p for p in packages if p["name"] == "libc")
node, = (n for n in graph["resolve"]["nodes"] if n["id"] == nix["id"])
assert any(d["name"] == "libc" and d["pkg"] == libc["id"] for d in node["deps"])
assert {"socket", "ioctl"}.issubset(node["features"])
reg = "registry+https://github.com/rust-lang/crates.io-index"
assert nix["source"] == reg
if args.commitkin:
    assert libc["manifest_path"] == "/tmp/commitkin-crate/Cargo.toml" and libc["source"] is None
else:
    assert libc["source"] == reg
lock_bytes = Path("Cargo.lock").read_bytes()
lock = tomllib.loads(lock_bytes.decode())
command = cargo + ["check", "--locked", "--target", target, "-p", "nix", "--message-format=json"]
print(" ".join(command), flush=True)
with tempfile.TemporaryDirectory() as output:
    run = subprocess.run(command, stdout=subprocess.PIPE, text=True, env={**os.environ, "CARGO_TARGET_DIR": output})
    errors = []
    for line in run.stdout.splitlines():
        msg = json.loads(line)
        if msg.get("reason") == "compiler-message" and msg["message"]["level"] == "error":
            detail = msg["message"]
            primary = next((span for span in detail["spans"] if span["is_primary"]), None)
            if primary:
                code = (detail["code"] or {}).get("code", "")
                source = "\n".join(part["text"].strip() for part in primary["text"])
                location = f"{primary['file_name']}:{primary['line_start']}:{primary['column_start']}"
                errors.append((location, f"error[{code}]: {detail['message']}\n{location}\n{source}"))
            else:
                errors.append(("", detail["rendered"]))
    for _, error in sorted(errors):
        print(error)
for p in [nix, libc]:
    entry, = (e for e in lock["package"] if (e["name"], e["version"]) == (p["name"], p["version"]))
    print(p["name"], p["version"], p["manifest_path"], entry.get("checksum", "local producer"))
print("nix features", sorted(node["features"]))
print("Cargo.lock sha256", hashlib.sha256(lock_bytes).hexdigest())
print(subprocess.check_output(["rustc", "-vV"], text=True).strip())
assert Path("Cargo.lock").read_bytes() == lock_bytes
sys.exit(run.returncode)
