
# Kathavan API - Reproducible Release Build

A Python-based catalogue API and web player shell for the Kathavan Audio application.

Kathavan Audio Pvt Ltd is a fictional company created for a Torodo internship task.

This project demonstrates how to create reliable and reproducible software releases across different operating systems.

## Project Overview

- **Language:** Python 3.9+
- **Dependencies:** Python standard library only
- **Release Version:** 2.15.0
- **Build Format:** TAR.GZ
- **CI/CD:** GitHub Actions
- **Platforms:** Windows and Linux

## Key Features

- Deterministic TAR and GZIP archive generation.
- Consistent archive timestamps and file ordering.
- SHA-256 release verification.
- Cross-platform line-ending normalization.
- POSIX-style paths in release manifests.
- Exclusion of temporary Python files and local development overrides.
- Automated reproducibility tests.
- Separate build records outside release artifacts.

## Reproducibility Results

| Verification | Result |
|---|---|
| Initial reproducibility check | DIFFERENT |
| Final reproducibility check | IDENTICAL |
| Automated tests | 11/11 PASSED |
| Local Windows build | VERIFIED |
| Cross-platform verification | IDENTICAL |

### Release Information

**Version:** 2.15.0

**Artifact:** `kathavan-api-2.15.0.tar.gz`

**SHA-256:**

```text
73e521389e9dd25b9903d94b5ada01a4966899c5638c508824b302e869168459
```

See `SHA256SUMS` for the release checksum.

## Run Locally

```powershell
cd src
py -m kathavan_api
```

Open the following URLs:

- http://127.0.0.1:8000/
- http://127.0.0.1:8000/healthz

## Run Automated Tests

From the project root:

```powershell
py -m unittest discover -s tests -v
```

## Build the Release Artifact

```powershell
py build.py
```

The release artifact is generated inside:

```text
dist/kathavan-api-2.15.0.tar.gz
```

Machine-specific build information is stored separately:

```text
dist/build-record.json
```

## Verify Reproducibility

Run the following command:

```powershell
py tools/verify_repro.py
```

Expected result:

```text
RESULT: IDENTICAL
```

## Verify Release Checksum

```powershell
Get-FileHash .\dist\kathavan-api-2.15.0.tar.gz -Algorithm SHA256
```

Compare the generated SHA-256 hash with `SHA256SUMS`.

## Project Documentation

| File | Description |
|---|---|
| `INVESTIGATION.md` | Investigation of the production 2.14.0 release |
| `REPRODUCIBILITY.md` | Build differences, fixes and verification instructions |
| `repro-before.txt` | Initial failing reproducibility check |
| `repro-after.txt` | Final successful reproducibility check |
| `SHA256SUMS` | Final release checksum |
| `.gitattributes` | Cross-platform line-ending configuration |
| `tests/test_build.py` | Automated reproducibility tests |

### Investigation Report

[View Investigation Report](./INVESTIGATION.md)

### Reproducibility Report

[View Reproducibility Report](./REPRODUCIBILITY.md)

## Build Verification Evidence

### Initial Build

The initial reproducibility test produced different SHA-256 hashes.

[View Initial Build Evidence](./repro-before.txt)

### Final Build

After applying the reproducibility fixes, independent builds produced identical SHA-256 hashes.

[View Final Build Evidence](./repro-after.txt)

## GitHub Actions

GitHub Actions is used to automate release verification across Windows and Linux environments.

The workflow builds the release, runs automated tests, and verifies cross-platform reproducibility.

[View Successful GitHub Actions Run](https://github.com/pathumnimsara/kathavan-api-repro/actions/runs/52530862379)

[View All GitHub Actions Workflows](https://github.com/pathumnimsara/kathavan-api-repro/actions)

## Repository

[GitHub Repository - Kathavan API](https://github.com/pathumnimsara/kathavan-api-repro)

---

**Project Goal:** Build reliable, verifiable and reproducible software releases across different operating systems.








