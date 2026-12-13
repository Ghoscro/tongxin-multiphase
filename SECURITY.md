# Security Policy

## Scope

This repository (`Ghoscro/tongxin-multiphase`) contains:
- Bilingual philosophical discussion papers (`paper/`)
- Pure-Python reference protocol & unit tests (`src/`, `examples/`, `tests/`)
- Deterministic offline verification fixtures (`verify/`)
- Static offline/GitHub Pages reader site (`docs/`)

All shipped web pages enforce strict Content Security Policy (`default-src 'none'`), make zero remote API calls, and store no user telemetry.

## Reporting a Vulnerability or Protocol Flaw

We welcome two kinds of security reports:
1. **Software / Static-Site Security Issues** (e.g., XSS in `docs/`, unsafe deserialization, path traversal in verification scripts).
2. **Protocol / Counterexample Attacks** (e.g., bypassing `PrivateVaultBoundaryError`, breaking monotonicity in `ReleaseGate`, or constructing a minimal signal separating Cases 06 and 07 without privacy leakage).

- For public protocol counterexamples and design flaws, please open a **GitHub Issue** with a reproducible test case or conformance vector.
- For sensitive security disclosures, please use **GitHub Security Advisories** ("Report a vulnerability" under the Security tab of this repository).

Please do not submit real personal data or confidential third-party transcripts in issue reports; use synthetic fixtures only.
