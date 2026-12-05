"""Generate a user-friendly Shields.io download table for GitHub Releases and README.md."""

from __future__ import annotations

import argparse
import re
from pathlib import Path

REPO_URL = "https://github.com/alim0820/projectile-motion-simulator"
START_MARKER = "<!-- DOWNLOAD_TABLE_START -->"
END_MARKER = "<!-- DOWNLOAD_TABLE_END -->"


def _badge(label: str, color: str, logo: str = "", logo_color: str = "white") -> str:
    """Build a Shields.io static badge image URL."""
    url = f"https://img.shields.io/badge/{label}-{color}?style=flat-square"
    if logo:
        url += f"&logo={logo}&logoColor={logo_color}"
    return url


def _link_badge(text: str, color: str, href: str, logo: str = "") -> str:
    """Build a clickable Markdown Shields.io badge."""
    img = _badge(text, color, logo=logo)
    return f"[![{text}]({img})]({href})"


def build_download_table(tag: str) -> str:
    """Build a clean, badge-based Markdown download table for the given release tag."""
    if tag == "latest":
        base = f"{REPO_URL}/releases/latest/download"
        version_note = "**Latest Release** — Pick your OS and CPU architecture:"
    else:
        base = f"{REPO_URL}/releases/download/{tag}"
        version_note = f"**Release `{tag}`** — Pick your OS and CPU architecture:"

    win = f"![Windows]({_badge('Windows', '0078D6', 'windows')})"
    ubuntu = f"![Ubuntu / Debian]({_badge('Ubuntu_%2F_Debian', 'E95420', 'ubuntu')})"
    fedora = f"![Fedora / RHEL]({_badge('Fedora_%2F_RHEL', '51A2DA', 'fedora')})"
    arch = f"![Arch / Manjaro]({_badge('Arch_%2F_Manjaro', '1793D1', 'archlinux')})"
    macos = f"![macOS]({_badge('macOS', '000000', 'apple')})"

    rows = [
        (
            win,
            "`x64` (AMD64)",
            _link_badge("Installer_.exe", "2563EB", f"{base}/ProjectileMotionStudio-windows-x64-setup.exe", "windows"),
            _link_badge("Portable_.exe", "059669", f"{base}/ProjectileMotionStudio-windows-x64-portable.exe"),
        ),
        (
            win,
            "`ARM64`",
            _link_badge("Installer_.exe", "2563EB", f"{base}/ProjectileMotionStudio-windows-arm64-setup.exe", "windows"),
            _link_badge("Portable_.exe", "059669", f"{base}/ProjectileMotionStudio-windows-arm64-portable.exe"),
        ),
        (
            ubuntu,
            "`x64` (amd64)",
            _link_badge("Package_.deb", "D70A53", f"{base}/ProjectileMotionStudio-linux-amd64.deb", "debian"),
            _link_badge("Portable_.tar.gz", "059669", f"{base}/ProjectileMotionStudio-linux-amd64-portable.tar.gz", "linux"),
        ),
        (
            ubuntu,
            "`ARM64` (arm64)",
            _link_badge("Package_.deb", "D70A53", f"{base}/ProjectileMotionStudio-linux-arm64.deb", "debian"),
            _link_badge("Portable_.tar.gz", "059669", f"{base}/ProjectileMotionStudio-linux-arm64-portable.tar.gz", "linux"),
        ),
        (
            fedora,
            "`x64` (x86_64)",
            _link_badge("Package_.rpm", "294172", f"{base}/ProjectileMotionStudio-linux-amd64.rpm", "redhat"),
            _link_badge("Portable_.tar.gz", "059669", f"{base}/ProjectileMotionStudio-linux-amd64-portable.tar.gz", "linux"),
        ),
        (
            fedora,
            "`ARM64` (aarch64)",
            _link_badge("Package_.rpm", "294172", f"{base}/ProjectileMotionStudio-linux-arm64.rpm", "redhat"),
            _link_badge("Portable_.tar.gz", "059669", f"{base}/ProjectileMotionStudio-linux-arm64-portable.tar.gz", "linux"),
        ),
        (
            arch,
            "`x64` (x86_64)",
            _link_badge("Package_.pkg.tar.zst", "1793D1", f"{base}/ProjectileMotionStudio-linux-amd64.pkg.tar.zst", "archlinux"),
            _link_badge("Portable_.tar.gz", "059669", f"{base}/ProjectileMotionStudio-linux-amd64-portable.tar.gz", "linux"),
        ),
        (
            arch,
            "`ARM64` (aarch64)",
            _link_badge("Package_.pkg.tar.zst", "1793D1", f"{base}/ProjectileMotionStudio-linux-arm64.pkg.tar.zst", "archlinux"),
            _link_badge("Portable_.tar.gz", "059669", f"{base}/ProjectileMotionStudio-linux-arm64-portable.tar.gz", "linux"),
        ),
        (
            macos,
            "`Apple Silicon` (arm64)",
            _link_badge("Installer_.dmg", "2563EB", f"{base}/ProjectileMotionStudio-macos-arm64.dmg", "apple"),
            _link_badge("Portable_.zip", "059669", f"{base}/ProjectileMotionStudio-macos-arm64-portable.zip"),
        ),
        (
            macos,
            "`Intel` (x64)",
            _link_badge("Installer_.dmg", "2563EB", f"{base}/ProjectileMotionStudio-macos-x64.dmg", "apple"),
            _link_badge("Portable_.zip", "059669", f"{base}/ProjectileMotionStudio-macos-x64-portable.zip"),
        ),
    ]

    lines = [
        version_note,
        "",
        "| Platform | Architecture | Installer | Portable |",
        "| --- | --- | --- | --- |",
    ]
    for platform, cpu_arch, installer, portable in rows:
        lines.append(f"| {platform} | {cpu_arch} | {installer} | {portable} |")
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
