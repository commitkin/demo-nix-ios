use std::process::Command;

#[test]
fn published_nix_socket_compiles_for_ios() {
    // This host-side test links nix and its selected libc. The separate Cargo
    // invocation checks that same dependency graph for the actual iOS target.
    assert_eq!(nix::sys::socket::AddressFamily::Unix as i32, nix::libc::AF_UNIX);
    let result = Command::new("python3")
        .args(["replay/check.py", "--commitkin"])
        .output()
        .expect("start the iOS compiler check");
    assert!(result.status.success(), "{}", String::from_utf8_lossy(&result.stdout));
}
