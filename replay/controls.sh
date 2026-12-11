#!/usr/bin/env bash
set -eu
mkdir -p /tmp/replay/tests
cd /tmp/replay
cp /source/tests/ios.rs tests/
for version in 0.31.3 0.32.0; do
  sed "s/=0.31.3/=$version/" /source/Cargo.toml > Cargo.toml
  cp "/source/replay/nix-$version.lock" Cargo.lock
  cargo fetch --locked
  echo "Checking published nix $version and published libc 0.2.191"
  if python3 /source/replay/check.py > check.log 2>&1; then status=0; else status=$?; fi
  cat check.log
  if [[ "$version" == 0.31.3 ]]; then
    test "$status" = 101
    grep -F 'error[E0425]: cannot find type `sockaddr_ctl` in crate `libc`' check.log
    grep -F 'pub struct SysControlAddr(pub(in super::super) libc::sockaddr_ctl);' check.log
  else
    test "$status" = 0
  fi
done
