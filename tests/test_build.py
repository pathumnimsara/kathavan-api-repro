
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
VERSION = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
ARTIFACT_NAME = f"kathavan-api-{VERSION}.tar.gz"


def sha256(path):
    digest = hashlib.sha256()

    with open(path, "rb") as file:
        for chunk in iter(lambda: file.read(65536), b""):
            digest.update(chunk)

    return digest.hexdigest()


def prepare_build_folder(destination):
    """Copy only the files required to build a release."""
    destination.mkdir(parents=True)

    shutil.copy2(ROOT / "build.py", destination / "build.py")
    shutil.copy2(ROOT / "VERSION", destination / "VERSION")

    shutil.copytree(
        ROOT / "src" / "kathavan_api",
        destination / "src" / "kathavan_api",
        ignore=shutil.ignore_patterns(
            "__pycache__",
            "*.pyc",
            "local-overrides.json",
        ),
    )


def run_build(destination, source_epoch):
    env = os.environ.copy()
    env["SOURCE_DATE_EPOCH"] = str(source_epoch)

    result = subprocess.run(
        [sys.executable, "build.py"],
        cwd=destination,
        env=env,
        capture_output=True,
        text=True,
    )

    if result.returncode != 0:
        raise AssertionError(
            f"Build failed:\n{result.stdout}\n{result.stderr}"
        )

    artifact = destination / "dist" / ARTIFACT_NAME

    if not artifact.exists():
        raise AssertionError("Build artifact was not created")

    return artifact


class BuildTests(unittest.TestCase):

    def setUp(self):
        result = subprocess.run(
            ["git", "log", "-1", "--format=%ct", "HEAD"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=True,
        )
        self.source_epoch = int(result.stdout.strip())

        self.temp_dir = tempfile.TemporaryDirectory()
        self.temp_path = Path(self.temp_dir.name)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_two_builds_have_identical_hash(self):
        first_folder = self.temp_path / "build-a"
        second_folder = self.temp_path / "build-b"

        prepare_build_folder(first_folder)
        prepare_build_folder(second_folder)

        first_artifact = run_build(
            first_folder, self.source_epoch
        )
        second_artifact = run_build(
            second_folder, self.source_epoch
        )

        self.assertEqual(
            sha256(first_artifact),
            sha256(second_artifact),
            "Builds in different folders must be identical",
        )

    def test_artifact_contains_only_allowed_files(self):
        build_folder = self.temp_path / "build"
        prepare_build_folder(build_folder)

        artifact = run_build(build_folder, self.source_epoch)

        with tarfile.open(artifact, "r:gz") as archive:
            members = archive.getnames()

        prefix = f"kathavan-api-{VERSION}/"

        self.assertTrue(members)
        self.assertTrue(
            all(name.startswith(prefix) for name in members),
            "Every archive member must be inside one top-level folder",
        )

        relative_paths = {
            name[len(prefix):] for name in members
        }

        self.assertIn("VERSION", relative_paths)
        self.assertIn("BUILD-INFO.json", relative_paths)
        self.assertIn("MANIFEST.json", relative_paths)

        self.assertTrue(
            all(
                name in {
                    "VERSION",
                    "BUILD-INFO.json",
                    "MANIFEST.json",
                }
                or name.startswith("kathavan_api/")
                for name in relative_paths
            ),
            "Archive contains an unexpected file",
        )

    def test_manifest_paths_use_forward_slashes_and_match_files(self):
        build_folder = self.temp_path / "build"
        prepare_build_folder(build_folder)

        artifact = run_build(build_folder, self.source_epoch)

        with tarfile.open(artifact, "r:gz") as archive:
            prefix = f"kathavan-api-{VERSION}/"

            manifest_file = archive.extractfile(
                prefix + "MANIFEST.json"
            )
            manifest = json.load(manifest_file)

            actual_files = {
                name[len(prefix):]
                for name in archive.getnames()
                if name.startswith(prefix)
                and name[len(prefix):] not in {
                    "BUILD-INFO.json",
                    "MANIFEST.json",
                }
            }

        manifest_paths = set(manifest["files"])

        self.assertEqual(
            manifest_paths,
            actual_files,
            "MANIFEST paths must match the release files",
        )

        for path in manifest_paths:
            self.assertNotIn("\\", path)
            self.assertTrue(path.startswith("kathavan_api/") or path == "VERSION")


if __name__ == "__main__":
    unittest.main()
