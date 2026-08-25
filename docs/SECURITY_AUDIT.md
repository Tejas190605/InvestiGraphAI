# InvestiGraph AI — Security & Threat Modeling Audit

## Executive Summary

InvestiGraph AI is built on strict data isolation, role-based access control (RBAC), indirect parameterization, evidence provenance, and neutral, non-accusatory findings. This document records the results of empirical security validation across Phases 1–12.

---

## 1. Security Controls & Evaluation Matrix

| Domain | Control Description | Status | Verification Method |
|--------|---------------------|--------|---------------------|
| **IDOR Protection** | Every API route enforces case membership (`CaseMember`) or `ADMIN` role. | **PASS** | Automated Pytest (`test_security_audit.py`) |
| **RBAC Enforcement** | Write/mutation routes require `ADMIN` or `ANALYST`/`LEAD`. `VIEWER` is read-only. | **PASS** | Automated Pytest (`test_security_audit.py`) |
| **Prompt Injection Defense** | Untrusted evidence text instructions cannot trigger tools or confirm findings. | **PASS** | Automated Pytest (`test_prompt_injection_defense`) |
| **Citation Security** | Citations referencing entities from other cases or missing IDs are rejected. | **PASS** | Automated Pytest (`test_citation_spoofing_defense`) |
| **Path Traversal Protection** | Filenames with `../` or `..\` are sanitized to safe UUID storage paths. | **PASS** | Automated Pytest (`test_evidence.py`) |
| **Error Leakage Prevention** | Exception handlers return safe JSON envelopes (`{code, message, request_id}`). | **PASS** | Automated Pytest (`test_security_audit.py`) |
| **Secrets Masking** | Health diagnostics endpoints omit passwords, tokens, and connection strings. | **PASS** | Automated Pytest (`test_health_and_diagnostics_security`) |

---

## 2. Evidence Grounding & Neutrality Policy

1. **Non-Accusatory Language Filter**: The `FindingValidator` service explicitly rejects accusatory terms (`GUILTY`, `CRIMINAL`, `FRAUD_CONFIRMED`, `MALICIOUS`, `THREAT_ACTOR`, `PERPETRATOR`, `CULPRIT`). Severity tiers represent analytical focus, never legal guilt.
2. **Human-In-The-Loop Confirmation**: AI models generate `DRAFT` findings only. Only an authorized human investigator can confirm or reject findings.
