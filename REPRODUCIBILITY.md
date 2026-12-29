\# Reproducible Release Build



\## 1. Final Release



\- Version: 2.15.0

\- Artifact: `kathavan-api-2.15.0.tar.gz`

\- SHA-256:



`73e521389e9dd25b9903d94b5ada01a4966899c5638c508824b302e869168459`



Two independent builds produced identical SHA-256 hashes using different directories, time zones and Python hash seeds.



\## 2. Sources of Differences and Fixes



| Source of difference | Evidence in repro-before.txt | Fix |

|---|---|---|

| Gzip timestamp | Line 24 | Set gzip mtime to zero and omit the original filename. |

| Archive member ordering | Line 25 | Sort archive members before creating the archive. |

| File timestamps and PAX metadata | Line 26 | Normalize timestamps using SOURCE\_DATE\_EPOCH and deterministic metadata. |

| Different file sizes | Line 27 | Normalize generated files and exclude unnecessary files. |

| Generated build metadata | Line 29 | Remove machine-specific and time-dependent values from release metadata. |

| MANIFEST differences | Line 30 | Generate the manifest from staged files using normalized paths and hashes. |

| Python bytecode | Lines 31–36 | Exclude .pyc files and \_\_pycache\_\_ directories. |

| Local development override | Lines 15–16 | Exclude config/local-overrides.json. |

| Text line-ending differences | Cross-platform verification | Normalize text to LF and configure .gitattributes. |

| Archive path differences | Cross-platform verification | Use POSIX forward-slash paths in the manifest. |



\## 3. Release Build Rules



1\. One top-level directory: `kathavan-api-2.15.0/`.

2\. Include only VERSION, BUILD-INFO.json, MANIFEST.json and kathavan\_api/.

3\. Use SOURCE\_DATE\_EPOCH or the source Git commit timestamp.

4\. Use forward slashes in MANIFEST paths.

5\. Normalize text files to LF.

6\. Run the tidy step to remove trailing whitespace and add a final newline.

7\. Write machine-specific build details to `dist/build-record.json`, outside the archive.



\## 4. Automated Tests



Run:



```powershell

py -m unittest discover -s tests -v

```



The tests verify identical builds, allowed artifact contents, and valid POSIX manifest paths.



Latest local result: \*\*11 tests passed.\*\*



\## 5. How to Check a Release



Build:



```powershell

py build.py

```



Verify reproducibility:



```powershell

py tools/verify\_repro.py

```



Run tests:



```powershell

py -m unittest discover -s tests -v

```



Check SHA-256:



```powershell

Get-FileHash .\\dist\\kathavan-api-2.15.0.tar.gz -Algorithm SHA256

```



Compare the result with `SHA256SUMS`.



\## 6. Evidence Files



\- `INVESTIGATION.md` – production release investigation.

\- `repro-before.txt` – original failing reproducibility check.

\- `repro-after.txt` – successful reproducibility check.

\- `SHA256SUMS` – final release checksum.

\- `.gitattributes` – line-ending configuration.

\- `tests/test\_build.py` – reproducibility tests.



\## 7. Continuous Integration



GitHub Actions is configured to build and compare release artifacts on Windows and Linux.



Workflow runs: https://github.com/pathumnimsara/kathavan-api-repro/actions

