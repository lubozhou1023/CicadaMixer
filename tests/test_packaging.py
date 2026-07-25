from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import build_exe
from cicada_mixer.app import application_root


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class PackagingTests(unittest.TestCase):
    def test_build_manifest_has_all_media(self) -> None:
        media = build_exe.validate_project()
        self.assertEqual(17, len(media))
        self.assertTrue(all(path.is_file() for path in media))

    def test_pyinstaller_command_is_onedir_and_windowed(self) -> None:
        command = build_exe.pyinstaller_command()
        self.assertIn("--onedir", command)
        self.assertIn("--windowed", command)
        self.assertNotIn("--onefile", command)
        hidden_index = command.index("--hidden-import")
        self.assertEqual("_cffi_backend", command[hidden_index + 1])
        self.assertEqual(str(PROJECT_ROOT / "run.py"), command[-1])

    def test_cffi_is_a_direct_pinned_requirement(self) -> None:
        requirements = (PROJECT_ROOT / "requirements.txt").read_text(
            encoding="utf-8"
        )
        self.assertRegex(requirements, r"(?m)^cffi==[0-9.]+$")

    def test_native_extension_verification_accepts_required_pyds(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            internal = Path(directory) / "_internal"
            internal.mkdir()
            (internal / "_cffi_backend.cp314-win_amd64.pyd").touch()
            (internal / "_miniaudio.cp314-win_amd64.pyd").touch()
            build_exe.verify_native_extensions(Path(directory))

    def test_native_extension_verification_rejects_missing_cffi(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            internal = Path(directory) / "_internal"
            internal.mkdir()
            (internal / "_miniaudio.cp314-win_amd64.pyd").touch()
            with self.assertRaisesRegex(
                build_exe.BuildError, "_cffi_backend"
            ):
                build_exe.verify_native_extensions(Path(directory))

    def test_source_application_root_is_project(self) -> None:
        self.assertEqual(PROJECT_ROOT, application_root())

    def test_frozen_application_root_is_executable_directory(self) -> None:
        fake_executable = str(PROJECT_ROOT / "dist" / "CicadaMixer.exe")
        with (
            patch.object(sys, "frozen", True, create=True),
            patch.object(sys, "executable", fake_executable),
        ):
            self.assertEqual(
                Path(fake_executable).parent.resolve(),
                application_root(),
            )


if __name__ == "__main__":
    unittest.main()
