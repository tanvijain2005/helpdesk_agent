# Information Security & Password Policy

## Password Standards

All employees must adhere to the following password rules for corporate SSO and internal accounts:

- **Minimum Length:** 14 characters.
- **Complexity:** Must include at least 1 uppercase letter, 1 lowercase letter, 1 number, and 1 special symbol (`!@#$%^&*`).
- **History:** Cannot reuse any of the last 6 previous passwords.
- **Expiration:** Passwords do not expire automatically unless a breach or suspicious login attempt is detected by the Security Operations Center (SOC).
- **Password Manager:** All employees are provisioned a **1Password Enterprise** vault. Storing passwords in plaintext, spreadsheets, or browser auto-fill is strictly prohibited.

---

## Multi-Factor Authentication (MFA / 2FA)

MFA is mandatory for all TechFlow systems.

### Primary MFA Method
- **Okta Verify** with Push Notifications and Number Matching is the primary approved method.
- Biometric verification (Touch ID or Windows Hello) is enabled by default on enrolled company laptops.

### Backup MFA & Lost Devices
- If you lose your phone or cannot access your 2FA app:
  1. Do NOT ask coworkers to bypass MFA.
  2. Call the emergency IT Support line at `+1 (555) 019-8321` or join the Zoom Virtual IT Help Desk (available 9 AM - 6 PM EST).
  3. IT will verify your identity via a video call and employee ID check before issuing a 24-hour temporary bypass code.

---

## Incident Reporting & Lost Devices

### Lost or Stolen Equipment
If your laptop or company-issued smartphone is lost or stolen:
1. **Immediately notify IT Security** by emailing `security-incident@techflow.internal` or calling `+1 (555) 019-8321` (monitored 24/7/365).
2. IT will initiate a remote device wipe via MDM (Jamf/InTune) within 15 minutes.
3. File a local police report if theft occurred, and send a copy of the report number to `security@techflow.internal`.

### Phishing and Suspicious Emails
- Never click links or download attachments from unexpected senders.
- Report suspicious emails using the **"Report Phishing" button** directly inside Google Workspace / Outlook.
- If you accidentally entered your credentials on a suspicious link, change your password immediately and alert the security team on Slack in `#security-emergency`.

