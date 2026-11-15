# IT Equipment & Software Installation Policy

## Standard Hardware Provisioning

TechFlow equips all full-time employees with standardized hardware based on their job role.

### Laptop Specifications
- **Engineering & Product:** 16-inch MacBook Pro (Apple Silicon M3 Pro, 36GB RAM, 1TB SSD) or Dell XPS 15 (Intel Core i7/i9, 32GB RAM, 1TB SSD).
- **Operations, Sales, HR & Finance:** 14-inch MacBook Air (M3, 16GB RAM, 512GB SSD) or Lenovo ThinkPad X1 Carbon (16GB RAM, 512GB SSD).

### Peripherals Package
Every employee is entitled to:
- One 27-inch 4K external monitor (Dell UltraSharp).
- External keyboard and wireless mouse (Logitech MX Master series or Apple Magic Keyboard/Trackpad).
- USB-C multiport hub / dock.
- Noise-canceling headset (Jabra Evolve2 65).

### Refresh Cycle
- Standard laptops are refreshed every **36 months (3 years)**.
- Employees will receive an automated email from IT 60 days before their refresh date to select their replacement machine.
- Old devices must be returned using the prepaid shipping box provided within 14 days of receiving the new device.

---

## Software Installation & Admin Rights

### Pre-Approved Software Catalog
Employees can self-install pre-approved software without administrative approval via **TechFlow Self-Service** (Mac) or **Company Portal** (Windows).

Pre-approved applications include:
- Browsers: Google Chrome, Mozilla Firefox, Brave
- Productivity: Slack, Zoom, Notion, Microsoft Office 365, Miro
- Development: VS Code, JetBrains Toolbox, Docker Desktop, Postman, Git
- Utilities: Raycast, 1Password, Rectangle

### Requesting New or Paid Software
To request software not listed in the catalog:
1. Submit an IT ticket via the portal: `portal.techflow.internal/requests/software`.
2. Provide business justification and specify number of licenses needed.
3. Software costing under $500/year requires Manager approval.
4. Software costing over $500/year requires Director approval and Security Review.

### Local Administrator Rights
For security compliance (SOC 2 Type II), standard accounts do NOT have permanent root/admin access.
- Temporary admin rights can be requested for 4-hour windows via the CLI tool: `techflow-admin request --reason "install local driver"`.
- All elevated commands are logged for compliance audits.

