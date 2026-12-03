# Production Merlin on OCI

The public entry point is an HTTPS address that opens the existing Merlin Studio and prompts for a password. The studio stays bound to loopback on the machine that runs it. The gateway serves the existing chat, conversation history, and available Studio tools from that instance.

## Choose the connection on the existing OCI VM

| Where Studio runs | Gateway upstream | Studio port |
| --- | --- | --- |
| On the gateway VM | `MERLIN_UPSTREAM_PORT=8771` | `MERLIN_STUDIO_PORT=8771` |
| On another machine | `MERLIN_UPSTREAM_PORT=18771` | `MERLIN_STUDIO_PORT=8771` |

Use the real Studio port if it differs. On the Studio host, confirm `curl -fsS -o /dev/null http://127.0.0.1:8771/studio/` succeeds. Its HTTP host check expects the Studio port even when the proxy connects to a different local relay port.

## Enable the relay for a separate Studio host

1. On OCI, create a dedicated unprivileged `merlin-tunnel` account. Install `sshd-merlin-relay.conf` as an included OpenSSH configuration fragment, normally under `/etc/ssh/sshd_config.d/`. The fragment allows public-key authentication and only remote forwarding to `127.0.0.1:18771` for this account. It disallows shell sessions. Validate with `sshd -t` and check the effective configuration for that user before reloading the server. Preserve the current administrator session while making the change.
2. On the Studio host, create a service account of the same name and a dedicated Ed25519 key for this link. Put only the public key in the OCI account’s `authorized_keys`. Set up the client’s `known_hosts` using the OCI server host key verified through a trusted console. Keep private keys and passwords on the hosts.
3. Install the filled `ssh_config.example` as `/etc/merlin-oci-tunnel/ssh_config` and adjust the identity path and the Studio port if needed. Give the Studio service account read access to the files and require mode `0600` on the identity file. Run the unit’s SSH command in the foreground as the service account for the first check. Then install and enable `merlin-oci-tunnel.service` on the Studio host. OpenSSH 9.9 or newer supports the selected hybrid key exchange. Use up-to-date builds on both endpoints.
4. Keep port 18771 private. On OCI, confirm that port 18771 listens on loopback and returns the Studio page when you request it with the Studio host header. Limit reachability of the SSH listener to the Studio host or its private network where feasible.

## Publish the gateway

1. Point a hostname you control at the gateway’s public address. Keep the existing OCI deployment and reuse current resources. Permit incoming TCP 443 through OCI and the host firewall. Standard Caddy certificate provisioning may use TCP 80 as well. Choose a compatible certificate configuration if keeping port 80 closed. Studio, the model and the core ports stay off the public interface.
2. Use a Caddy build with `x25519mlkem768` support. The package was validated with Caddy 2.10.2. At a private host terminal run `caddy hash-password`, enter the password you wish to use, and place the returned hash in a root-owned mode `0600` environment file for the service.
3. Set `MERLIN_HOST` to the DNS name, `MERLIN_PASSWORD_HASH` to the hash, and set the ports from the table. The login name defaults to `merlin`. Set `MERLIN_USER` to change it. Store the password in your password manager. Use the included site config as a dedicated hostname block, preserving any existing sites. Validate with `caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile` using the service environment before starting or reloading Caddy.
4. From a separate network, open the hostname over HTTPS. Inspect the certificate, verify that anonymous requests to both `/studio/` and `/api/status` are challenged, and check that the actual model reply appears incrementally after signing in. Verify that disabling the relay on a separate-host deployment closes access to Studio through the gateway. The gateway should still require authentication while the relay is down.

## Titan and transport

The current Titan source specifies and tests an envelope structure. The traffic in this deployment uses standard cryptography. The browser negotiates TLS 1.3, with hybrid X25519 and ML-KEM-768 for supported clients and classical TLS 1.3 groups for compatibility. The optional cross-host SSH link requires hybrid X25519 and ML-KEM-768 and uses pinned host authentication. OCI terminates browser TLS and can see the application traffic.

The live Merlin connector completed a text readiness request. `Verification.json` records the separate local TLS, password and incremental response checks. The local test used a TCP relay fixture for the split-port path. The SSH configuration parsed successfully. End-to-end SSH and the public OCI URL need live deployment to be verified.

[Caddy TLS settings](https://caddyserver.com/docs/caddyfile/directives/tls) · [OpenSSH release notes](https://www.openssh.com/releasenotes.html) · [OCI instance access](https://docs.oracle.com/en-us/iaas/Content/Compute/Tasks/connect-to-linux-instance.htm)
