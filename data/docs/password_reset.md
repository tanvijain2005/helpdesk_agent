# Northwind Labs Password Reset and Identity Management Policy

**Effective Date:** January 15, 2026  
**Department:** Information Technology (IT) & Cyber Security  
**Contact:** Identity & Access Management (`iam-security@northwindlabs.com` / Slack: `#iam-support`)  
**Security Lead:** Priya Sharma (Ext: 5543)  
**Emergency Helpdesk:** +1-800-555-0199

## 1. Password Complexity Standards
All Northwind Labs domain accounts, Google Workspace profiles, and internal production systems must strictly adhere to our corporate credential standards. Passwords must satisfy all following criteria:
- Minimum length of 14 characters.
- Must contain at least one uppercase letter (A-Z), one lowercase letter (a-z), one numeric digit (0-9), and one non-alphanumeric symbol (`!@#$%^&*()_+-=`).
- Cannot contain the user's first name, last name, or username.
- Cannot match any of the employee's last 6 previously used passwords.
- Mandatory expiration occurs every 90 calendar days. Automated email reminders are dispatched 14 days, 7 days, and 24 hours prior to expiration.

## 2. Self-Service Password Reset (SSPR)
If your password has expired or you have forgotten your credentials:
1. Navigate to the self-service portal at `https://identity.northwindlabs.com/reset`.
2. Enter your Northwind corporate email address (`first.last@northwindlabs.com`).
3. Select your verification method:
   - Option A: Push notification sent to your pre-enrolled Okta Verify mobile application.
   - Option B: 6-digit SMS verification code delivered to your registered corporate mobile phone (valid for 5 minutes).
4. Enter the verification code, then enter and confirm your new compliant password.
5. Once confirmed, allow 60 to 90 seconds for Active Directory replication across global identity providers.

## 3. Account Lockout and Security Escalations
- An account is automatically locked after 5 consecutive failed authentication attempts within a rolling 15-minute window.
- If you suspect an unauthorized credential compromise, immediately trigger a security alert by pinging `#security-incident` on Slack or calling the Emergency Helpdesk at +1-800-555-0199.
- For manual identity verification over the phone, staff must provide their 7-digit Employee ID and confirm their direct manager's full name.

