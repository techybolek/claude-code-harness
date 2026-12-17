---
name: wsl-firewall-diag
description: Diagnoses failing network commands (installs, pulls, curl, git, ssh) on this WSL-2 distro's default-DROP iptables firewall. Use when a network command gets "connection refused" instantly, stalls, times out, or can't connect — before retrying. Not for HTTP 4xx/5xx, auth or code errors.
---

# WSL-2 Firewall Diagnostic

This distro runs a default-DROP outbound firewall (iptables + ipset) fed by an allow-list. A network failure is most often a host that isn't on the list. Diagnose before retrying: a retry never changes the allow-list.

Claude has no sudo here. Every root step is a command for the user to run.

## Where it lives

- Live files (root-owned, world-readable): `/usr/local/sbin/init-firewall.sh`, `allowed-domains.list`, `allowed-ips.list`. Run by the oneshot `init-firewall.service` ("inactive (dead)" is normal).
- Source of truth: repo `~/PROJECTS/DISTRO_SETUP` (`techybolek/hardened-wsl-distro`, branch `master`); its `MANUAL.md` documents every rule. Edit the repo, never the live files; the user applies with `sudo ~/PROJECTS/DISTRO_SETUP/apply-firewall.sh` (copies changed files, reloads, prints the summary).
- Production hosts on the list are intentional. Don't flag them.

## How it behaves

- **Blocked traffic is REJECTed, not dropped**: TCP gets a reset, so the symptom is an instant `Connection refused` (curl exit 7, `ECONNREFUSED`), not a timeout. A slow timeout points elsewhere first: DNS, or a long-lived connection.
- **Three allow-lists (ipsets)**:
  - `allowed-domains`: any port. Untagged list entries.
  - `allowed-web`: tcp 22/80/443 only. Entries tagged `web` (shared CDNs, Azure, Akamai, Cloudflare, Vercel…), plus GitHub's meta ranges (web/api/git/packages; **not** `actions`) and Google-owned ranges (goog.json minus Google Cloud).
  - `allowed-mail`: tcp 465/587/993 only. Entries tagged `mail` (Yahoo IMAP/SMTP).
  - So a host can work on 443 and be refused on any other port.
- **Domains are resolved once per reload.** Hosts whose addresses rotate (CDNs, AWS pools) go stale between reloads. The fix is to pin the addresses or ranges in `allowed-ips.list`, not to retry.
- **Not allowed** (by design): AWS CloudFront and Global Accelerator, Google Cloud. Workarounds already in place:
  - Docker Hub pulls go through `mirror.gcr.io` (`~/.config/docker/daemon.json`).
  - Supabase images come from ghcr.io (`SUPABASE_INTERNAL_IMAGE_REGISTRY=ghcr.io` in `~/.bashrc`). Unset, the CLI tries public.ecr.aws and fails.
- **DNS** only to `100.100.100.100` (Tailscale), `10.255.255.254` (WSL), `199.247.155.53` (Tailscale split DNS) and `/etc/resolv.conf` servers. `dig @1.1.1.1` is refused on purpose.
- **Tailscale**: tailscaled's own packets (mark `0x80000`) and all inbound on `tailscale0` are allowed. Local programs reaching tailnet peers still go through the allow-list.
- **IPv6**: default deny, except link-local, Tailscale and DNS to the resolv.conf IPv6 servers. Logged as `fw-blocked6`.
- **Fails closed**: if the script errors mid-reload, every policy goes to DROP and only loopback works. The unit then shows `failed` (`journalctl -u init-firewall.service`).
- **The rules cover the whole WSL VM**: every distro and WSL's hidden system distro share one network stack, so blocks can come from processes not visible in this distro.

## Step 1 — Read the block log (fastest answer)

The user is in group `adm`, so no sudo is needed:

```bash
dmesg | grep fw-blocked | tail -20
```

Each line gives `DST=` (address), `DPT=` (port), `PROTO=` and `UID=`. A matching line for your command is proof of a block. No line means the cause is not this firewall (or the rate-limited log, 30/min, dropped it).

```bash
curl -sS --connect-timeout 5 -o /dev/null -w "%{http_code} ip=%{remote_ip}\n" https://<host>/   # 000 = blocked/unreachable
dig +short <host>                                                                                 # follow CNAMEs and redirects: the 2nd/3rd hop is often the blocked one
curl -sSLI --connect-timeout 5 --max-time 12 -o /dev/null -w "final=%{url_effective} ip=%{remote_ip}\n" https://<host>/
```

## Step 2 — Which program made the blocked connection?

- **UID=1000** (your user): match the block's time to a process start: `ps -u $USER -o pid,lstart,args --sort=start_time | tail`. Rejected sockets live for microseconds, so `ss` rarely catches them.
- **UID=0, or a process you can't see**: the kernel trace names any program in the VM. Needs sudo, so the user runs it (5 min, prints as it happens):

  ```bash
  sudo bash -c 'T=/sys/kernel/tracing; E=$T/events/sock/inet_sock_set_state
  echo "dport == 443 && newstate == 2" > $E/filter; echo 1 > $E/enable
  trap "echo 0 > $E/enable; echo 0 > $E/filter" EXIT
  timeout 300 cat $T/trace_pipe | grep --line-buffered "daddr=<prefix>"'
  ```

  Long commands wrap in the user's terminal and break; give them as a script file. The program name is the first field (`<...>` means it was not yet recorded; later lines show it). The PIDs are VM-wide, so `ps` here won't find them.

## Step 3 — Fix

1. Edit `~/PROJECTS/DISTRO_SETUP/allowed-domains.list` or `allowed-ips.list`. Tag with `web` unless the host needs other ports; prefer a hostname, and pin `/24`s or addresses when it rotates. Commit in that repo.
2. The user runs `sudo ~/PROJECTS/DISTRO_SETUP/apply-firewall.sh`.
3. Verify on the real target: the live file matches the repo (`cmp`), the reload summary in `journalctl -u init-firewall.service`, the original command works, and no new `fw-blocked` lines.
4. Hit counts per entry: `sudo ipset list allowed-web | grep -E "packets [1-9]"` (they reset on every reload).

Or avoid the network step: an allow-listed equivalent (API instead of a blob download, ghcr.io instead of ECR), or carry on and say what is unverified.

## Known cases (verified 2026-12-17)

| Symptom | Cause | Resolution |
|---|---|---|
| `git` over SSH to Azure DevOps refused | `ssh.dev.azure.com` rotates within `20.37.158.0/24` | Pinned the /24 (any port) |
| Docker Hub pull fails | Blobs live on CloudFront (blocked) | `mirror.gcr.io` registry mirror |
| `supabase start` image pull fails | public.ecr.aws → Global Accelerator + CloudFront | `SUPABASE_INTERNAL_IMAGE_REGISTRY=ghcr.io` |
| `az ... artifact download` (artifacttool) refused to `135.130.x` / `57.150.x` | Pipeline files sit on shared Azure Storage | Not allowed (any tenant's storage); use the Azure DevOps REST API |
| UID=0 bursts to AWS (52.61.x, 96.127.x, 54.67.x, 139.40.151.x) every few minutes | CrowdStrike `falcon-sensor` in WSL's hidden system distro probing every cloud | US-2 and EU-1 (`*.cloudsink.net`) allowed and pinned; bursts to the other clouds are expected. Bursts to US-2/EU-1 addresses mean the pinned ones went stale |
| Root port-80 blocks to Tailscale relay addresses around a reload | tailscaled probing during the reload window | Harmless |

## Not this firewall

| Observation | Likely cause |
|---|---|
| HTTP 401/403/429 or any real status code | Auth or rate limit: the connection worked |
| NXDOMAIN | Wrong hostname |
| Connects fast, then the app hangs | App-level issue |
| Refused, but no `fw-blocked` line for that address | Remote service refused, or nothing listening |
