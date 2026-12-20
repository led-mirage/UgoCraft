from pathlib import Path
import unittest


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class DistributionFilesTests(unittest.TestCase):
    def test_third_party_notices_reference_distributed_components(self) -> None:
        notices = (PROJECT_ROOT / "THIRD_PARTY_NOTICES.md").read_text(encoding="utf-8")

        for component in (
            "CPython",
            "OpenSSL",
            "pywebview",
            "pythonnet",
            "Microsoft Edge WebView2 SDK",
        ):
            self.assertIn(component, notices)

        self.assertIn("FFmpeg and ffprobe are not included", notices)

    def test_required_license_files_are_present(self) -> None:
        required_files = (
            "Python-3.14.11.txt",
            "OpenSSL-3.5.10.txt",
            "pywebview-6.2.1.txt",
            "pythonnet-3.2.1.txt",
            "Microsoft-WebView2-1.0.3856.49.txt",
        )

        for relative_path in required_files:
            self.assertTrue((PROJECT_ROOT / "licenses" / relative_path).is_file())

    def test_build_script_packages_license_materials(self) -> None:
        script = (PROJECT_ROOT / "scripts" / "build-exe.ps1").read_text(encoding="utf-8")

        self.assertIn("ugocraft-cli.spec", script)
        self.assertIn("UgoCraftCLI.exe", script)
        self.assertIn("README.txt", script)
        self.assertIn("THIRD_PARTY_NOTICES.md", script)
        self.assertIn("Copy-Item -LiteralPath $licensesPath", script)
        self.assertIn("Compress-Archive", script)
        self.assertIn("if (-not $BundleFFmpeg)", script)

    def test_cli_spec_builds_console_executable(self) -> None:
        spec = (PROJECT_ROOT / "packaging" / "ugocraft-cli.spec").read_text(
            encoding="utf-8"
        )

        self.assertIn('name="UgoCraftCLI"', spec)
        self.assertIn("console=True", spec)
        self.assertIn('excludes=["webview"', spec)

    def test_release_readme_is_for_binary_users(self) -> None:
        readme = (PROJECT_ROOT / "packaging" / "README.txt").read_text(
            encoding="utf-8"
        )

        self.assertIn("UgoCraft.exe", readme)
        self.assertIn("UgoCraftCLI.exe", readme)
        self.assertIn("ffmpeg.exe", readme)
        self.assertIn("セキュリティソフトによる警告", readme)
        self.assertIn("公式GitHub Releases", readme)
        self.assertNotIn("python -m venv", readme)
