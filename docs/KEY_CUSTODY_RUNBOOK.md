# FrontierMobile Third-Party / HSM Sealed Holdout Key Custody & Rotation Runbook

> **Version:** `FrontierMobile v3.4.0`
> **Scope:** Operational protocol for sealing, unsealing, auditing, and rotating the primary official sealed leaderboards (`Scale-200 Private-200`, `Tier-3 Private-120`, and `Mirror-Priv8`) without co-locating cryptographic keys inside the repository.

---

## 1. Separation of Roles

| Role | Custody Scope | Permitted Operations | Prohibited Operations |
| :--- | :--- | :--- | :--- |
| **Key Custodian (Third-Party / HSM Admin)** | Holds master wrapping key in AWS KMS / HashiCorp Vault Transit / YubiKey PIV HSM (or Shamir 2-of-3 split across independent university/audit custodians). | Issues ephemeral unseal tokens (`FRONTIERMOBILE_SEAL_PASSPHRASE`) exclusively inside air-gapped blind evaluation runners; co-signs quarterly rotation entries. | Cannot modify benchmark verifiers or score submissions directly. |
| **Benchmark Maintainer** | Maintains public manifests, verifiers (`cbe52e500b010a7f`, `0ea651fba19b171b`), dynamic generator, and CI gates. | Runs `frontiermobile seal-audit`, publishes salted pair commitment roots in `benchmarks/sealed_holdout_registry.json`, executes quarterly rotation. | Cannot commit plaintext holdouts or key files into Git; every local unseal appends a hash-chained audit record. |
| **External Auditor / Community** | Public repository + `benchmarks/sealed_holdout_registry.json` + `benchmarks/custody_audit_log.jsonl`. | Runs `frontiermobile verify-custody` and `frontiermobile falsification-check` at `$0` API cost. | Never receives raw private holdout plaintexts. |

---

## 2. Cryptographic Scheme & Verifier Binding

- **Ciphertext Format (`FM3SEAL1`)**: `gzip` compression → `PBKDF2-HMAC-SHA256` (200,000 iterations, 128-bit salt) → `SHA256-CTR` stream encryption → Encrypt-then-MAC `HMAC-SHA256` over `(header || ciphertext)`.
- **Key Storage Rules**:
  1. **Zero Co-Located Keys:** `scripts/audit_git_leakage.py` enforces `0` key files inside the repository or `tasks_private_holdout/sealed_archives/`.
  2. **Production Custody (KMS / Vault / HSM):**
     ```bash
     # Example: Fetch ephemeral passphrase from AWS KMS / HashiCorp Vault into memory only
     export FRONTIERMOBILE_SEAL_PASSPHRASE="$(vault kv get -field=passphrase secret/frontiermobile/q1_2026)"
     python3 scripts/sealed_holdout_ops.py verify-seal
     ```
  3. **Local Development Fallback (Single-Maintainer Staging Only):** `~/.config/frontiermobile/seal.key` (`chmod 0600`), strictly outside the Git working tree.

---

## 3. Executable Procedures

### 3.1 Routine Sealed Evaluation Unseal (Hash-Chained Audit Log Required)
Every unseal operation MUST record operator identity, purpose, archive SHA-256, and frozen verifier digest into `benchmarks/custody_audit_log.jsonl`:
```bash
# 1. Verify custody chain integrity BEFORE unsealing
python3 scripts/sealed_holdout_ops.py verify-custody-chain

# 2. Audited unseal check (appends hash-chained record; never writes plaintext into Git-tracked dirs)
python3 scripts/sealed_holdout_ops.py unseal-audit \
  --archive tasks_private_holdout/sealed_archives/tier3_private120_Q1_2026.fm3seal \
  --operator "wei.chow@nus" \
  --reason "Official blind evaluation batch: Tier-3 Private-120 v3.4.0"

# 3. Verify zero repository leakage after evaluation completes
python3 scripts/audit_git_leakage.py
```

### 3.2 Scheduled 90-Day Quarterly Rotation (25% Replacement + 75% Anchor)
Executed on **Jan 1, Apr 1, Jul 1, Oct 1** (or immediately if `frontiermobile falsification-check` trips the Top-2 Saturation Gate or Contamination Gate):
1. Retire 25% of sealed pairs (50 pairs from `Scale-200 Private-200`; 30 pairs from `Tier-3 Private-120`), preserving 75% anchor pairs for longitudinal difficulty-drift calibration.
2. Generate disjoint replacement pairs via `frontiermobile generate-dynamic --seed <YYYYQQ> --n-pairs <N>` and verify 11/11 screening gates + 0% keyword-heuristic separation + 100% mutation kill score.
3. Re-seal under rotated quarter key, verify HMAC round-trip, publish new ciphertext SHA-256 and salted pair commitment root in `benchmarks/sealed_holdout_registry.json`, and append a `QUARTERLY_ROTATION` entry to `benchmarks/custody_audit_log.jsonl`.
4. Run `scripts/audit_git_leakage.py` and `scripts/check_falsification_gates.py` before tagging the release.

### 3.3 Emergency Leak / Contamination Retirement
If `frontiermobile probe-contamination` triggers `ΔROUGE-L >= 0.15 (t >= 2.0)` or any canary UUID match:
1. Run `frontiermobile retire` to append affected pair IDs to `benchmarks/retired_pairs_ledger.json`.
2. Replace retired pairs via `DynamicAuthorityGenerator` with a fresh cryptographic seed.
3. Log an `EMERGENCY_RETIREMENT` event in `benchmarks/custody_audit_log.jsonl` and rotate the wrapping key.
