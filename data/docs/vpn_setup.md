# Northwind Labs Corporate VPN Setup and Access Guide

**Effective Date:** March 1, 2026  
**Department:** Information Technology (IT)  
**Support Contact:** IT Service Desk (`it-support@northwindlabs.com` / Hotline: +1-800-555-0199)  
**Slack Channel:** `#it-helpdesk`  
**Network Admin:** Dave Kowalski (Ext: 5521)

## 1. Overview and Requirements
To safeguard intellectual property and internal databases, all remote access to Northwind Labs private repositories, staging clusters, and intranet services must originate through the authorized Northwind Virtual Private Network (VPN).

- **Client Software:** Palo Alto GlobalProtect (minimum version 6.2.1 required).
- **Supported OS:** macOS Sonoma (14.0+) and Windows 11 Enterprise (23H2+).
- **Authentication:** Single Sign-On (SSO) integrated with Okta Verify multi-factor authentication (MFA).

## 2. Initial Installation and Configuration Steps
The GlobalProtect software comes pre-installed on all company-issued laptops via Kandji (macOS) or Microsoft Intune (Windows). If missing or reinstalling:
1. Open the **Company Portal** app (Windows) or **Self Service** (macOS).
2. Locate **GlobalProtect VPN Client** and click **Install**.
3. Launch GlobalProtect from the system tray or menu bar.
4. When prompted for the portal address, input `vpn.northwindlabs.com` (Primary Gateway for US East and Central) or `vpn-west.northwindlabs.com` (Secondary Gateway for US West).
5. Click **Connect**. A browser window will open for Northwind Okta authentication.
6. Enter your Northwind corporate credentials (`username@northwindlabs.com`) and complete the Okta Verify push challenge within 60 seconds.

## 3. Session Limits and Connection Rules
- **Maximum Session Duration:** VPN sessions expire automatically after 10 hours of continuous connectivity. A new login and MFA token are required once expired.
- **Idle Timeout:** The connection automatically terminates after 30 minutes of zero network activity.
- **Split Tunneling:** Internal subnets (`10.100.0.0/16` and `172.16.0.0/12`) route through the VPN tunnel. Public traffic (e.g., YouTube, general web browsing) routes via local internet.

## 4. Troubleshooting and Support
- **Error 504 / Gateway Timeout:** Verify your home internet is delivering at least 15 Mbps download speed and that UDP port 4501 is not blocked by your router.
- **MFA Challenge Expired:** Click retry in GlobalProtect to generate a fresh 6-digit one-time code or push notification.
- For unresolved connectivity issues, submit a ticket at `https://northwindlabs.atlassian.net/servicedesk` or call IT Hotline at +1-800-555-0199.

