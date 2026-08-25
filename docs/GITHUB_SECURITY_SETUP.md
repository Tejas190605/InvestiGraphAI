# InvestiGraph AI — GitHub Security & Vulnerability Protection Setup Guide

This guide details recommended GitHub security configurations, automated secret scanning, Dependabot alerts, code scanning, and vulnerability reporting procedures for **InvestiGraph AI**.

---

## 1. Vulnerability Reporting Policy (`SECURITY.md`)

InvestiGraph AI takes security seriously. Security concerns, authorization issues, IDOR risks, or dependency vulnerabilities should be reported directly to the repository maintainers rather than opened as public issues.

### Security Boundaries & Assumed Controls

- **Authentication & RBAC:** JWT authentication enforcing Argon2id password hashing and `ADMIN`, `ANALYST`, `VIEWER` roles.
- **Multi-Tenant Case Isolation:** All backend queries enforce case scoping (`WHERE case_id = :case_id`).
- **AI Tool Safety:** AI copilot queries operate under strict read-only parameterized limits.
- **Evidence Integrity:** Incoming files are hashed via **SHA-256** to prevent tampering.

---

## 2. GitHub Native Security Features

To enable full security automation in GitHub repository settings:

### A. Dependabot Vulnerability & Version Alerts
1. Navigate to **Settings** → **Code security and analysis**.
2. Enable **Dependabot alerts** and **Dependabot security updates**.
3. Enable **Dependabot version updates** by maintaining `.github/dependabot.yml`.

### B. Secret Scanning & Push Protection
1. Navigate to **Settings** → **Code security and analysis**.
2. Enable **Secret scanning** to detect accidentally committed tokens, API keys, or private keys.
3. Enable **Push protection** to block commits containing detected secrets before push.

### C. CodeQL Code Scanning (SAST)
1. Navigate to **Security** → **Code scanning**.
2. Enable **CodeQL analysis** for Python and TypeScript/JavaScript to run static application security testing on pull requests.

---

## 3. Recommended `.github/dependabot.yml` Configuration

```yaml
version: 2
updates:
  - package-ecosystem: "pip"
    directory: "/backend"
    schedule:
      interval: "weekly"
  - package-ecosystem: "npm"
    directory: "/frontend"
    schedule:
      interval: "weekly"
  - package-ecosystem: "github-actions"
    directory: "/"
    schedule:
      interval: "weekly"
```
