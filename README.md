# Does the published nix socket module compile for iOS?

The [open libc demo PR](https://github.com/commitkin/demo-rust-libc/pull/1) shows a completed [production Commitkin check](https://github.com/commitkin/demo-rust-libc/pull/1/checks?check_run_id=150226294596). The parent passed. The candidate and its retry both failed at nix's SysControlAddr declaration with E0425. The release control then passed with nix 0.32.0 and libc 0.2.191. [Parent and retry compiler log](replay/production.log) · [Release control log](replay/controls.log) · [Check identity and source hashes](replay/production-check.json)

[Issue 5693](https://github.com/rust-lang/libc/issues/5693) reported a failure compiling nix 0.31.3 in a NymVPN build on November 3, 2026. This harness checks the same registry crate with its socket and ioctl features. The ioctl feature enables Apple's sys_control module, including the SysControlAddr declaration in nix's sys/socket/addr.rs. The producer is [a standalone reconstruction of the libc 0.2 backport](https://github.com/commitkin/demo-rust-libc/blob/main/REPLAY.md).

The host is Linux x86-64. Rust 1.100.1 and the aarch64-apple-ios standard library come from the pinned image and rustup. Commitkin's supported Rust command is `cargo test --test ios`. A named host test invokes `cargo check --locked --target aarch64-apple-ios -p nix` in a fresh target directory, with the same patch configuration the native runner used to select its libc package. The test checks the resolved iOS graph, dependency edge, registry nix identity, socket and ioctl features and libc path. Only the host harness executes. The target check type-checks Rust for ARM64 iOS without linking an app or running device code.

The parent, candidate and retry use the same consumer revision, lockfile, feature set, toolchain and runner image. The lock starts with registry libc 0.2.189, the version in the historical parent and candidate manifests. The runner selects its packaged source instead. It verifies the installed files and records a dependency fingerprint. The iOS check prints the resolved identities and checks that its lockfile stays byte-identical.

The separate [published controls workflow](.github/workflows/published-controls.yml) uses the same target and compiler and checks two frozen release graphs. The first pairs nix 0.31.3 with the exact reported libc 0.2.191 and requires the reported E0425 at SysControlAddr. The second pairs nix 0.32.0 (which includes [nix PR 2821](https://github.com/nix-rust/nix/pull/2821)) with the same libc 0.2.191 and requires a successful compile. This scope covers the nix socket module. Full NymVPN compatibility and iOS runtime behavior are outside its scope.

To run both release controls locally, build and run the same image:

```sh
docker build --platform linux/amd64 -t nix-ios - < replay/Dockerfile
docker run --platform linux/amd64 --rm -v "$PWD:/source:ro" nix-ios bash /source/replay/controls.sh
```

The harness is MIT licensed. Cargo downloads nix from crates.io unchanged. nix is MIT licensed (see [its license](replay/LICENSE-nix)); libc is MIT OR Apache-2.0.
