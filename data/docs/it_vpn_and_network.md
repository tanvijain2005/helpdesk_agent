# IT Support: VPN & Network Access Guide

## Overview
This document outlines standard operating procedures for connecting to the corporate network and troubleshooting connectivity issues at TechFlow Inc.

## Corporate VPN Setup

All employees working remotely must connect to the corporate network via the **TechFlow SecureConnect VPN**.

### Requirements
- Corporate laptop with the latest OS security updates.
- TechFlow SSO credentials with active 2-Factor Authentication (Okta Verify).
- SecureConnect Client version 5.2 or higher.

### Step-by-Step Connection Guide
1. Launch **TechFlow SecureConnect** from your applications folder or system tray.
2. Enter the VPN gateway server address: `vpn.techflow.internal`.
3. Click **Connect**.
4. When prompted, enter your corporate email (`username@techflow.internal`) and your SSO password.
5. Approve the push notification sent to your **Okta Verify** mobile app.
6. Once connected, the status icon will turn green and display "Connected to TechFlow Internal".

### Split Tunneling Policy
TechFlow uses split-tunneling. Only internal resources (Jira, GitLab, internal databases, staging environments) route through the VPN. Public internet traffic (YouTube, Spotify, personal browsing) bypasses the VPN tunnel to preserve corporate bandwidth.

---

## Office Wi-Fi Access

When working from any TechFlow office location, use the secure enterprise Wi-Fi:

- **Network Name (SSID):** `TechFlow-Corporate`
- **Security:** WPA3 Enterprise (802.1X / EAP-TLS)
- **Authentication:** Automatic via your device management profile (Jamf for macOS, InTune for Windows).
- **Guest Wi-Fi:** Visitors can connect to `TechFlow-Guest`. Password rotates monthly; ask the office receptionist or check Slack channel `#office-guests`.

---

## Network Troubleshooting

If you cannot connect to internal tools or the VPN:
1. **Restart Wi-Fi:** Toggle Wi-Fi off, wait 10 seconds, and turn it back on.
2. **Flush DNS Cache:**
   - **macOS:** Open Terminal and run: `sudo dscacheutil -flushcache; sudo killall -HUP mDNSResponder`
   - **Windows:** Open Command Prompt and run: `ipconfig /flushdns`
3. **Check Status Page:** Check `status.techflow.internal` (accessible on public web) to verify if the VPN gateways are undergoing maintenance.
4. **Contact IT Helpdesk:** If problems persist, post in `#it-helpdesk` on Slack or email `helpdesk@techflow.internal` with your error screenshot and IP address.

