
#!/usr/bin/env python3
"""Build a reproducible kathavan-api release artefact."""

import gzip
import hashlib
import io
import json
import os
import shutil
import tarfile

ROOT = os.path.dirname(os.path.abspath(__file__))
DIST = os.path.join(ROOT, "dist")
STAGING = os.path.join(ROOT, "build", "staging")

SKIP_DIRS = {
    ".git",
    ".github",
    "dist",
    "build",
    ".repro-tmp",
    "__pycache__",
    ".venv",
    "venv",
    ".idea",
    ".vscode",
}

SKIP_FILES = {
    ".gitignore",
    "local-overrides.json",
}

TIDY_EXTENSIONS = {".html", ".css", ".js"}


def read_version():
    with open(os.path.join(ROOT, "VERSION"), encoding="utf-8") as f:
        return f.read().strip()


def syntax_check():
    """Check Python syntax without generating .pyc files."""
    src_dir = os.path.join(ROOT, "src")

    for dirpath, dirnames, filenames in os.walk(src_dir):
        dirnames[:] = sorted(
            d for d in dirnames if d not in SKIP_DIRS
        )

        for name in sorted(filenames):
            if name.endswith(".py"):
                path = os.path.join(dirpath, name)

                with open(path, "rb") as f:
                    source = f.read()

                compile(source, path, "exec")


def collect_files():
    """Collect release files using normalized POSIX paths."""
    found = []

    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = sorted(
            d for d in dirnames if d not in SKIP_DIRS
        )

        for name in sorted(filenames):
            if name in SKIP_FILES:
                continue

            if name.endswith(".pyc"):
                continue

            if name.endswith(".py") and "__pycache__" in dirpath:
                continue

            absolute_path = os.path.join(dirpath, name)

            # Always use forward slashes in release paths.
            rel = os.path.relpath(
                absolute_path, ROOT
            ).replace("\\", "/")

            found.append(rel)

    return sorted(found)


def stage(files):
    """Stage files with normalized text line endings."""
    if os.path.exists(STAGING):
        shutil.rmtree(STAGING)

    for rel in files:
        src = os.path.join(ROOT, *rel.split("/"))
        dst = os.path.join(STAGING, *rel.split("/"))

        os.makedirs(os.path.dirname(dst), exist_ok=True)

        with open(src, "rb") as f:
            raw = f.read()

        try:
            content = raw.decode("utf-8")
        except UnicodeDecodeError:
            content = None

        if content is not None and b"\0" not in raw:
            # Normalize all text files to LF.
            content = content.replace("\r\n", "\n").replace("\r", "\n")

            # Clean web file trailing whitespace.
            if os.path.splitext(rel)[1] in TIDY_EXTENSIONS:
                content = "\n".join(
                    line.rstrip() for line in content.splitlines()
                ) + "\n"

            with open(
                dst, "w", encoding="utf-8", newline="\n"
            ) as fout:
                fout.write(content)

        else:
            shutil.copyfile(src, dst)


def sha256_of(path):
    h = hashlib.sha256()

    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)

    return h.hexdigest()


def write_metadata(version, files):
    """Write deterministic build metadata and manifest."""
    info = {
        "name": "kathavan-api",
        "version": version,
        "reproducible": True,
    }

    with open(
        os.path.join(STAGING, "BUILD-INFO.json"),
        "w",
        encoding="utf-8",
        newline="\n",
    ) as f:
        json.dump(info, f, indent=2, sort_keys=True)
        f.write("\n")

    manifest = {
        "files": {
            rel: sha256_of(
                os.path.join(STAGING, *rel.split("/"))
            )
            for rel in sorted(files)
        }
    }

    with open(
        os.path.join(STAGING, "MANIFEST.json"),
        "w",
        encoding="utf-8",
        newline="\n",
    ) as f:
        json.dump(manifest, f, indent=2, sort_keys=True)
        f.write("\n")


def make_tarball(version, files):
    """Create a deterministic tar.gz release."""
    os.makedirs(DIST, exist_ok=True)

    prefix = f"kathavan-api-{version}"
    out = os.path.join(DIST, prefix + ".tar.gz")

    buffer = io.BytesIO()

    with tarfile.open(
        fileobj=buffer,
        mode="w",
        format=tarfile.USTAR_FORMAT,
    ) as tar:

        release_files = sorted(
            files + ["BUILD-INFO.json", "MANIFEST.json"]
        )

        for rel in release_files:
            path = os.path.join(STAGING, *rel.split("/"))

            with open(path, "rb") as f:
                content = f.read()

            info = tarfile.TarInfo(
                name=f"{prefix}/{rel}"
            )

            info.size = len(content)
            info.mtime = 0
            info.uid = 0
            info.gid = 0
            info.uname = ""
            info.gname = ""
            info.mode = 0o644

            tar.addfile(info, io.BytesIO(content))

    with open(out, "wb") as raw:
        with gzip.GzipFile(
            filename="",
            mode="wb",
            fileobj=raw,
            mtime=0,
            compresslevel=9,
        ) as gz:
            gz.write(buffer.getvalue())

    return out


def main():
    version = read_version()

    syntax_check()

    files = collect_files()

    stage(files)

    write_metadata(version, files)

    out = make_tarball(version, files)

    print(f"built {os.path.relpath(out, ROOT)}")
    print(f"sha256 {sha256_of(out)}")


if __name__ == "__main__":
    main()

