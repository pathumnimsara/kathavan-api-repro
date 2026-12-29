# Task 2: Reproducible Release Build

## 1. Production release identification

**Upload 2 is the release deployed to production.**

The production SHA-256 inventory contains 31 release files that match Upload 2. The file-by-file comparison showed that Upload 2 matches production for all 31 files.

Evidence:
- `evidence/RELEASE-2.14.0-THREAD.md` records the CI bot upload at 18:51.
- The production inventory is saved in `evidence/prod-api-01_release-2.14.0.sha256`.
- The production inventory includes `.deployed`, a deployment marker found on the production server.
- Upload 2 matches all 31 files in the production inventory.
- Upload 1 does not match the production inventory.

The release discussion also says that staging was redeployed using the CI upload.

## 2. Why staging showed debug=true

Upload 1 contains `config/local-overrides.json`, which includes:

- `"debug": true`
- `"page_size": 5`
- A local CDN URL: `http://127.0.0.1:9000/audio`

This is a local development configuration and must not be shipped.

In `src/kathavan_api/config.py`:
- Line 12 sets the default `debug` value to `False`.
- Lines 19–27 search for `config/local-overrides.json`.
- Line 35 loads the override values into the settings.
- Lines 38–39 also allow the `KATHAVAN_DEBUG=1` environment variable to enable debug mode.

Therefore, Upload 1's local override file explains how staging could show `debug: true`. The release discussion confirms that production showed `false`. The available evidence does not establish whether an environment variable was also set on staging.

## 3. Reproducibility problem

The two original 2.14.0 uploads had the same filename and version but different SHA-256 hashes.

The initial reproducibility check also reported different output from two builds of the same source.

The differences included:
- Different gzip timestamps.
- Different archive member ordering.
- Different file modification timestamps, including PAX timestamp metadata.
- Different file sizes.
- Generated build metadata such as build IDs, build times and source paths.
- Different MANIFEST paths and content.
- Python `.pyc` bytecode files.
- Local override files that should not be included in a release.
- Text line-ending differences between operating systems.
- Archive path separator differences.

## 4. Why reproducible builds matter

A reproducible build means that the same source code and build inputs produce exactly the same release bytes.

This allows the team to verify a release using its SHA-256 checksum. It also makes it easier to prove that the artifact deployed to production came from the expected source code.

For release 2.15.0, the build process should produce identical artifacts on Windows and Linux.
