"""Generate the download table for GitHub Releases and update README.md."""

from __future__ import annotations

import argparse
import re
from pathlib import Path

REPO_URL = "https://github.com/alim0820/projectile-motion-simulator"
START_MARKER = "<!-- DOWNLOAD_TABLE_START -->"
END_MARKER = "<!-- DOWNLOAD_TABLE_END -->"


def build_download_table(tag: str) -> str:
    """Build a Markdown download table pointing to the given release tag (or 'latest')."""
    if tag == "latest":
        base = f"{REPO_URL}/releases/latest/download"
        version_note = "**Latest Release**"
    else:
        base = f"{REPO_URL}/releases/download/{tag}"
        version_note = f"**Release `{tag}`**"

    rows = [
        ("Windows", "x64 (AMD64)", "Installer (`.exe`)", f"[ProjectileMotionStudio-windows-x64-setup.exe]({base}/ProjectileMotionStudio-windows-x64-setup.exe)"),
        ("Windows", "x64 (AMD64)", "Portable (`.exe`)", f"[ProjectileMotionStudio-windows-x64-portable.exe]({base}/ProjectileMotionStudio-windows-x64-portable.exe)"),
        ("Windows", "ARM64", "Installer (`.exe`)", f"[ProjectileMotionStudio-windows-arm64-setup.exe]({base}/ProjectileMotionStudio-windows-arm64-setup.exe)"),
        ("Windows", "ARM64", "Portable (`.exe`)", f"[ProjectileMotionStudio-windows-arm64-portable.exe]({base}/ProjectileMotionStudio-windows-arm64-portable.exe)"),
        ("Linux (Debian / Ubuntu / Mint)", "x64 (`amd64`)", "Installer (`.deb`)", f"[ProjectileMotionStudio-linux-amd64.deb]({base}/ProjectileMotionStudio-linux-amd64.deb)"),
        ("Linux (Debian / Ubuntu / Mint)", "ARM64 (`arm64`)", "Installer (`.deb`)", f"[ProjectileMotionStudio-linux-arm64.deb]({base}/ProjectileMotionStudio-linux-arm64.deb)"),
        ("Linux (Fedora / RHEL / openSUSE)", "x64 (`x86_64`)", "Installer (`.rpm`)", f"[ProjectileMotionStudio-linux-amd64.rpm]({base}/ProjectileMotionStudio-linux-amd64.rpm)"),
        ("Linux (Fedora / RHEL / openSUSE)", "ARM64 (`aarch64`)", "Installer (`.rpm`)", f"[ProjectileMotionStudio-linux-arm64.rpm]({base}/ProjectileMotionStudio-linux-arm64.rpm)"),
        ("Linux (Arch / Manjaro)", "x64 (`x86_64`)", "Installer (`.pkg.tar.zst`)", f"[ProjectileMotionStudio-linux-amd64.pkg.tar.zst]({base}/ProjectileMotionStudio-linux-amd64.pkg.tar.zst)"),
        ("Linux (Arch / Manjaro)", "ARM64 (`aarch64`)", "Installer (`.pkg.tar.zst`)", f"[ProjectileMotionStudio-linux-arm64.pkg.tar.zst]({base}/ProjectileMotionStudio-linux-arm64.pkg.tar.zst)"),
        ("Linux (Universal)", "x64 (`amd64`)", "Portable (`.tar.gz`)", f"[ProjectileMotionStudio-linux-amd64-portable.tar.gz]({base}/ProjectileMotionStudio-linux-amd64-portable.tar.gz)"),
        ("Linux (Universal)", "ARM64 (`arm64`)", "Portable (`.tar.gz`)", f"[ProjectileMotionStudio-linux-arm64-portable.tar.gz]({base}/ProjectileMotionStudio-linux-arm64-portable.tar.gz)"),
        ("macOS", "Apple Silicon (`arm64`)", "Installer (`.dmg`)", f"[ProjectileMotionStudio-macos-arm64.dmg]({base}/ProjectileMotionStudio-macos-arm64.dmg)"),
        ("macOS", "Apple Silicon (`arm64`)", "Portable (`.zip`)", f"[ProjectileMotionStudio-macos-arm64-portable.zip]({base}/ProjectileMotionStudio-macos-arm64-portable.zip)"),
        ("macOS", "Intel (`x64`)", "Installer (`.dmg`)", f"[ProjectileMotionStudio-macos-x64.dmg]({base}/ProjectileMotionStudio-macos-x64.dmg)"),
        ("macOS", "Intel (`x64`)", "Portable (`.zip`)", f"[ProjectileMotionStudio-macos-x64-portable.zip]({base}/ProjectileMotionStudio-macos-x64-portable.zip)"),
    ]

    lines = [
        f"{version_note} — Choose the build matching your operating system, CPU architecture, and package type:",
        "",
        "| Operating System | Architecture | Type | Download |",
        "| --- | --- | --- | --- |",
    ]
    for os_name, arch, pkg_type, link in rows:
        lines.append(f"| {os_name} | {arch} | {pkg_type} | {link} |")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Update README download table and emit release notes.")
    parser.add_argument("--tag", default="latest", help="Release tag (e.g., v1.0.5 or 'latest').")
    parser.add_argument("--readme", default="README.md", help="Path to README.md.")
    parser.add_argument("--release-notes", default="", help="Optional output path for release notes markdown.")
    args = parser.parse_args()

    table = build_download_table(args.tag)

    readme_path = Path(args.readme)
    content = readme_path.read_text(encoding="utf-8")
    pattern = re.compile(
        rf"{re.escape(START_MARKER)}.*?{re.escape(END_MARKER)}",
        flags=re.DOTALL,
    )
    replacement = f"{START_MARKER}\n{table}\n{END_MARKER}"
    if not pattern.search(content):
        raise ValueError(f"Markers {START_MARKER} / {END_MARKER} not found in {readme_path}")

    readme_path.write_text(pattern.sub(replacement, content), encoding="utf-8")

    if args.release_notes:
        notes = (
            f"# Projectile Motion Studio {args.tag}\n\n"
            f"Automated cross-platform Nuitka onefile & installer builds.\n\n"
            f"{table}\n"
        )
        Path(args.release_notes).write_text(notes, encoding="utf-8")


if __name__ == "__main__":
    main()
