# InvestiGraph AI — Local Development & Contribution Guide

This document details the local setup, virtual environment management, database migrations, and testing workflows for **InvestiGraph AI**.

---

## 1. Prerequisites

- **Python:** `3.12.x` (check with `python --version`)
- **Node.js:** `22.x` (check with `node --version`)
- **Package Manager:** `pnpm` (install with `npm install -g pnpm`)
- **Database:** PostgreSQL 16 running locally on `localhost:5432`

---

## 2. Local Backend Setup

1. **Navigate & Create Virtual Environment:**
   ```bash
   cd backend
   python -m venv .venv
   ```

2. **Activate Virtual Environment:**
   - **Windows PowerShell:**
     ```powershell
     .\.venv\Scripts\Activate.ps1
     ```
   - **Linux / macOS:**
     ```bash
     source .venv/bin/activate
     ```

3. **Install Dependencies:**
   ```bash
   python -m pip install --upgrade pip
   python -m pip install -e ".[dev]"
   ```

4. **Run Database Migrations:**
   ```bash
   alembic upgrade head
   ```

5. **Seed Synthetic Demo Case (`CASE-DEMO-001`):**
   ```bash
   python -m app.cli.demo_data --reset
   ```

6. **Start Backend Server:**
   ```bash
   uvicorn app.main:app --reload --port 8000
   ```

---

## 3. Local Frontend Setup

1. **Navigate & Install Dependencies:**
   ```bash
   cd frontend
   pnpm install
   ```

2. **Start Frontend Dev Server:**
   ```bash
   pnpm dev
   ```

3. **Open Workbench:** Navigate to `http://localhost:3000/login` in your browser.

---

## 4. Verification & Testing Commands

Execute all tests locally before committing changes:

```bash
# 1. Run Backend Pytest Suite (106 tests passed)
cd backend
python -m pytest

# 2. Run Frontend TypeScript Typecheck
cd frontend
pnpm typecheck

# 3. Run Frontend Production Build
cd frontend
pnpm build

# 4. Check Code Formatting Hygiene
git diff --check
```

---

## 5. One-Command Synthetic Demo Verification

To reset data, run backend tests, and perform frontend typechecks in one command:

- **Windows PowerShell:**
  ```powershell
  .\scripts\demo.ps1
  ```
- **Linux / macOS:**
  ```bash
  ./scripts/demo.sh
  ```
