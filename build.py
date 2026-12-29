
#!/usr/bin/env python3
"""Build a reproducible kathavan-api release artefact."""

import gzip
import hashlib
import io
import json
import os
import platform
import shutil
import subprocess
import sys
import tarfile
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.abspath(__file__))
DIST = os.path.join(ROOT, "dist")
STAGING = os.path.join(ROOT, "build", "staging")

SOURCE_DIR = os.path.join(ROOT, "src", "kathavan_api")

SKIP_DIRS = {
    "__pycache__",
    ".git",
    ".venv",
    "venv",
}

SKIP_FILES = {
    "local-overrides.json",
}

TIDY_EXTENSIONS = {".html", ".css", ".js"}


def read_version():
    path = os.path.join(ROOT, "VERSION")
    with open(path, encoding="utf-8") as f:
        return f.read().strip()


def get_source_date():
    """Use SOURCE_DATE_EPOCH or the current Git commit timestamp."""
    value = os.environ.get("SOURCE_DATE_EPOCH")

    if value:
        try:
            return int(value)
        except ValueError:
            raise ValueError("SOURCE_DATE_EPOCH must be an integer")

    result = subprocess.run(
        ["git", "log", "-1", "--format=%ct", "HEAD"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )

    if result.returncode != 0 or not result.stdout.strip():
        raise RuntimeError(
            "Cannot determine source date. "
            "Set SOURCE_DATE_EPOCH or build from a Git repository."
        )

    return int(result.stdout.strip())


def syntax_check():
    """Check Python syntax without creating pyc files."""
    for dirpath, dirnames, filenames in os.walk(SOURCE_DIR):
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
    """Collect only the application package and VERSION."""
    if not os.path.isdir(SOURCE_DIR):
        raise FileNotFoundError(
            f"Application source directory not found: {SOURCE_DIR}"
        )

    found = ["VERSION"]

    for dirpath, dirnames, filenames in os.walk(SOURCE_DIR):
        dirnames[:] = sorted(
            d for d in dirnames if d not in SKIP_DIRS
        )

        for name in sorted(filenames):
            if name in SKIP_FILES:
                continue

            if name.endswith(".pyc"):
                continue

            absolute_path = os.path.join(dirpath, name)

            relative = os.path.relpath(
                absolute_path, SOURCE_DIR
            ).replace("\\", "/")

            found.append("kathavan_api/" + relative)

    return sorted(found)


def source_path(rel):
    """Convert a normalized release path to its source path."""
    if rel == "VERSION":
        return os.path.join(ROOT, "VERSION")

    if not rel.startswith("kathavan_api/"):
        raise ValueError(f"Unexpected release path: {rel}")

    relative = rel[len("kathavan_api/"):]
    return os.path.join(SOURCE_DIR, *relative.split("/"))


def stage(files):
    """Stage files and normalize text line endings."""
    if os.path.exists(STAGING):
        shutil.rmtree(STAGING)

    os.makedirs(STAGING, exist_ok=True)

    for rel in files:
        src = source_path(rel)
        dst = os.path.join(STAGING, *rel.split("/"))

        os.makedirs(os.path.dirname(dst), exist_ok=True)

        with open(src, "rb") as f:
            raw = f.read()

        try:
            content = raw.decode("utf-8")
        except UnicodeDecodeError:
            content = None

        if content is not None and b"\0" not in raw:
            content = content.replace("\r\n", "\n")
            content = content.replace("\r", "\n")

            if os.path.splitext(rel)[1] in TIDY_EXTENSIONS:
                content = "\n".join(
                    line.rstrip() for line in content.splitlines()
                ) + "\n"

            with open(
                dst, "w", encoding="utf-8", newline="\n"
            ) as f:
                f.write(content)
        else:
            shutil.copyfile(src, dst)


def sha256_of(path):
    digest = hashlib.sha256()

    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            digest.update(chunk)

    return digest.hexdigest()


def write_metadata(version, files, source_epoch):
    """Write deterministic metadata and manifest."""
    source_date = datetime.fromtimestamp(
        source_epoch, timezone.utc
    ).isoformat()

    info = {
        "name": "kathavan-api",
        "version": version,
        "reproducible": True,
        "source_date_epoch": source_epoch,
        "source_date": source_date,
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


def make_tarball(version, files, source_epoch):
    """Create a deterministic tar.gz release."""
    os.makedirs(DIST, exist_ok=True)

    prefix = f"kathavan-api-{version}"
    output = os.path.join(DIST, prefix + ".tar.gz")

    release_files = sorted(
        files + ["BUILD-INFO.json", "MANIFEST.json"]
    )

    buffer = io.BytesIO()

    with tarfile.open(
        fileobj=buffer,
        mode="w",
        format=tarfile.USTAR_FORMAT,
    ) as tar:

        for rel in release_files:
            path = os.path.join(STAGING, *rel.split("/"))

            with open(path, "rb") as f:
                content = f.read()

            info = tarfile.TarInfo(
                name=f"{prefix}/{rel}"
            )

            info.size = len(content)
            info.mtime = source_epoch
            info.uid = 0
            info.gid = 0
            info.uname = ""
            info.gname = ""
            info.mode = 0o644

            tar.addfile(info, io.BytesIO(content))

    with open(output, "wb") as raw:
        with gzip.GzipFile(
            filename="",
            mode="wb",
            fileobj=raw,
            mtime=0,
            compresslevel=9,
        ) as gz:
            gz.write(buffer.getvalue())

    return output


def write_build_record(version, source_epoch, artifact):
    """Write machine-specific build details outside the artefact."""
    record = {
        "name": "kathavan-api",
        "version": version,
        "artifact": os.path.basename(artifact),
        "artifact_sha256": sha256_of(artifact),
        "source_date_epoch": source_epoch,
        "built_at": datetime.now(timezone.utc).isoformat(),
        "python_version": sys.version,
        "platform": platform.platform(),
        "git_commit": subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=ROOT,
            capture_output=True,
            text=True,
        ).stdout.strip() or None,
    }

    os.makedirs(DIST, exist_ok=True)

    with open(
        os.path.join(DIST, "build-record.json"),
        "w",
        encoding="utf-8",
        newline="\n",
    ) as f:
        json.dump(record, f, indent=2, sort_keys=True)
        f.write("\n")


def main():
    version = read_version()
    source_epoch = get_source_date()

    syntax_check()

    files = collect_files()

    stage(files)

    write_metadata(version, files, source_epoch)

    artifact = make_tarball(version, files, source_epoch)

    write_build_record(version, source_epoch, artifact)

    print(f"built {os.path.relpath(artifact, ROOT)}")
    print(f"sha256 {sha256_of(artifact)}")
    print(f"source_date_epoch {source_epoch}")
    print("build record dist/build-record.json")


if __name__ == "__main__":
    main()
