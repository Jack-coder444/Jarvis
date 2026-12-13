# JARVIS CORE — free cloud desktop path

## What exists now

The dashboard includes an optional Playwright browser session hosted inside the current GitHub Codespace. It is headless, temporary, and currently supports explicit navigation plus read-only page text and screenshots. It is **not** a persistent virtual computer, and it does not sign in, click buttons, submit forms, download files, or make purchases.

Install it in the Codespace:

```bash
bash scripts/install_browser.sh
```

Then restart the dashboard:

```bash
uvicorn dashboard.app:app --host 0.0.0.0 --port 8000
```

Keep the forwarded port private. The browser endpoints are:
- `GET /api/browser/status`
- `POST /api/browser/open` with JSON `{"url":"https://example.com"}`
- `POST /api/browser/close`

The browser rejects local/private IP destinations and checks requests, but this is still a prototype. Do not use it for sensitive accounts or private data.

> **Architecture note:** Kasm's current installer supports ARM64 as well as AMD64, but not every published desktop image is available for both architectures. Check Kasm's image support matrix before selecting an ARM VM. Its published minimum host requirement is 2 CPU cores, 4 GB RAM and 75 GB SSD; a default desktop session can need roughly another 2.7 GB RAM and 2 cores. A small free VM may therefore be too constrained for a comfortable desktop. See [Kasm system requirements](https://docs.kasm.com/docs/latest/explanations/system-requirements) and [default image architecture support](https://docs.kasm.com/docs/develop/how-to/workspaces-sessions/container-workspace/custom-images).

## Codespaces visual desktop (lightweight prototype)

A lightweight Linux desktop can also run alongside JARVIS in the Codespace using the included Docker Compose service. It contains XFCE, Chromium and noVNC, with a persistent browser profile volume. This gives you a real remote Linux desktop in a browser tab rather than only the assistant's dashboard.

Start it from the Codespace terminal with `bash scripts/start_desktop.sh`. The script checks Docker Compose, generates a private VNC password in the ignored `.env` file if needed, and builds the desktop container. Open forwarded port **6080** and enter the VNC password. Keep that port private. The Chromium DevTools endpoint is mapped to host loopback only; JARVIS connects to it through `JARVIS_BROWSER_CDP_URL=http://127.0.0.1:9222`. Restart the JARVIS dashboard after setting this variable.

The desktop's browser profile persists in a Docker volume. Treat it as a separate, low-trust browsing profile: do not sign into banking, primary email, password managers or other sensitive accounts. The current JARVIS browser integration can navigate, inspect pages, open ordinary HTTP/HTTPS links and fill labelled text/search/URL fields. It blocks common consequential link labels and sensitive field labels, and it never submits forms. It does not support downloads or unrestricted OS-level control. These restrictions are guardrails, not a guarantee that every website action is harmless.

**Important limitations:** This desktop runs inside the Codespace, so it stops when the Codespace stops or reaches its maximum lifetime. Codespaces also consumes included compute quota while active. It is a convenient free-first development desktop, not an always-on VM. For persistent use, provision a separate cloud VM and follow the Kasm section below.

## Persistent desktop: Oracle Always Free + Kasm Community Edition

This is a separate, later deployment. It is not automatically created by this repository.

Oracle's published Always Free allowance currently includes up to 2 OCPU and 12 GB RAM on Ampere A1, plus 200 GB total block-volume storage. Availability depends on the chosen home region and capacity. Oracle can reclaim idle Always Free compute instances. Check the official limits before provisioning:
- https://www.oracle.com/cloud/free/
- https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm

Kasm Workspaces Community Edition is free for eligible personal/non-commercial use and supports browser and Linux desktop workspaces. Its current published minimum server requirements are 2 CPU cores, 4 GB RAM and 75 GB SSD. A default desktop workspace can consume a substantial part of that capacity. Confirm the current terms and architecture compatibility:
- https://kasm.com/community-edition
- https://docs.kasm.com/docs/latest/explanations/system-requirements

### Provisioning checklist

1. Create an Oracle Cloud account yourself and select a home region. Do not share your password, payment card or recovery codes with JARVIS.
2. Create an Ubuntu 24.04 ARM VM using the Always Free Ampere A1 shape, staying within the free OCPU, memory and storage limits.
3. Allocate enough boot volume for Kasm's published requirements. Oracle's minimum boot volume and free storage constraints can affect the final sizing.
4. Configure SSH access using your own key. Do not expose SSH to the whole internet; restrict it to your IP where practical.
5. Apply OS updates and install Kasm Community Edition by following its current official installation guide. Do not run an installer copied from an unofficial source.
6. Configure HTTPS, strong unique credentials and multi-factor authentication. Do not expose Kasm's administrative interface without HTTPS and access controls.
7. Create a separate browser workspace for JARVIS tasks. Do not sign it into personal email, banking, shopping or social accounts.
8. Keep the VM firewall restrictive. Only expose the ports required by Kasm and your chosen secure access method.
9. Back up important files separately. A free VM is not a backup service and may be reclaimed or become unavailable.

### Current integration status

JARVIS does not yet control a remote Kasm desktop. The current Playwright browser is a separate, limited prototype. A future integration should use a dedicated authenticated service, a narrow command API, per-action approval, an audit log, and a visible stop control. Never expose the VM's SSH key, Kasm admin password, or cloud API credentials to the language model or browser frontend.

## Free-tier caveats

- "Always Free" is subject to published resource limits and availability.
- Oracle may reclaim idle free compute instances.
- Kasm Community Edition has eligibility and non-commercial-use terms.
- Codespaces is a development environment with monthly included usage, not an always-on production host.
- Free AI API tiers can have quotas and data-use terms. Do not send passwords, payment details or confidential files to free-tier models.
