"""Generate a verified Shields.io download table from release assets and update README.md."""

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


def _unavailable_badge() -> str:
    return f"![Unavailable]({_badge('Unavailable', '475569')})"


def expected_asset_filenames() -> list[str]:
    """Return the complete list of expected release asset filenames across all platforms."""
    return [
        "ProjectileMotionStudio-windows-x64-setup.exe",
        "ProjectileMotionStudio-windows-x64-portable.exe",
        "ProjectileMotionStudio-windows-arm64-setup.exe",
        "ProjectileMotionStudio-windows-arm64-portable.exe",
        "ProjectileMotionStudio-linux-amd64.deb",
        "ProjectileMotionStudio-linux-amd64.rpm",
        "ProjectileMotionStudio-linux-amd64.pkg.tar.zst",
        "ProjectileMotionStudio-linux-amd64-portable.tar.gz",
        "ProjectileMotionStudio-linux-arm64.deb",
        "ProjectileMotionStudio-linux-arm64.rpm",
        "ProjectileMotionStudio-linux-arm64.pkg.tar.zst",
        "ProjectileMotionStudio-linux-arm64-portable.tar.gz",
        "ProjectileMotionStudio-macos-arm64.dmg",
        "ProjectileMotionStudio-macos-arm64-portable.zip",
        "ProjectileMotionStudio-macos-x64.dmg",
        "ProjectileMotionStudio-macos-x64-portable.zip",
    ]


def build_download_table(tag: str, available_assets: set[str] | None = None) -> str:
    """
    Build a clean, badge-based Markdown download table for the given release tag.
    When `available_assets` is provided, only files actually present in the release
    are linked; missing assets are marked unavailable rather than advertising broken links.
    """
    if tag == "latest":
        base = f"{REPO_URL}/releases/latest/download"
        version_note = "**Latest Release** — Pick your OS and CPU architecture:"
    else:
        base = f"{REPO_URL}/releases/download/{tag}"
        version_note = f"**Release `{tag}`** — Pick your OS and CPU architecture:"

    def _cell(text: str, color: str, filename: str, logo: str = "") -> str:
        if available_assets is not None and filename not in available_assets:
            return _unavailable_badge()
        return _link_badge(text, color, f"{base}/{filename}", logo=logo)

    win = f"![Windows]({_badge('Windows', '0078D6', 'windows')})"
    ubuntu = f"![Ubuntu / Debian]({_badge('Ubuntu_%2F_Debian', 'E95420', 'ubuntu')})"
    fedora = f"![Fedora / RHEL]({_badge('Fedora_%2F_RHEL', '51A2DA', 'fedora')})"
    arch = f"![Arch / Manjaro]({_badge('Arch_%2F_Manjaro', '1793D1', 'archlinux')})"
    macos = f"![macOS]({_badge('macOS', '000000', 'apple')})"

    rows = [
        (win, "`x64` (AMD64)", _cell("Installer_.exe", "2563EB", "ProjectileMotionStudio-windows-x64-setup.exe", "windows"), _cell("Portable_.exe", "059669", "ProjectileMotionStudio-windows-x64-portable.exe")),
        (win, "`ARM64`", _cell("Installer_.exe", "2563EB", "ProjectileMotionStudio-windows-arm64-setup.exe", "windows"), _cell("Portable_.exe", "059669", "ProjectileMotionStudio-windows-arm64-portable.exe")),
        (ubuntu, "`x64` (amd64)", _cell("Package_.deb", "D70A53", "ProjectileMotionStudio-linux-amd64.deb", "debian"), _cell("Portable_.tar.gz", "059669", "ProjectileMotionStudio-linux-amd64-portable.tar.gz", "linux")),
        (ubuntu, "`ARM64` (arm64)", _cell("Package_.deb", "D70A53", "ProjectileMotionStudio-linux-arm64.deb", "debian"), _cell("Portable_.tar.gz", "059669", "ProjectileMotionStudio-linux-arm64-portable.tar.gz", "linux")),
        (fedora, "`x64` (x86_64)", _cell("Package_.rpm", "294172", "ProjectileMotionStudio-linux-amd64.rpm", "redhat"), _cell("Portable_.tar.gz", "059669", "ProjectileMotionStudio-linux-amd64-portable.tar.gz", "linux")),
        (fedora, "`ARM64` (aarch64)", _cell("Package_.rpm", "294172", "ProjectileMotionStudio-linux-arm64.rpm", "redhat"), _cell("Portable_.tar.gz", "059669", "ProjectileMotionStudio-linux-arm64-portable.tar.gz", "linux")),
        (arch, "`x64` (x86_64)", _cell("Package_.pkg.tar.zst", "1793D1", "ProjectileMotionStudio-linux-amd64.pkg.tar.zst", "archlinux"), _cell("Portable_.tar.gz", "059669", "ProjectileMotionStudio-linux-amd64-portable.tar.gz", "linux")),
        (arch, "`ARM64` (aarch64)", _cell("Package_.pkg.tar.zst", "1793D1", "ProjectileMotionStudio-linux-arm64.pkg.tar.zst", "archlinux"), _cell("Portable_.tar.gz", "059669", "ProjectileMotionStudio-linux-arm64-portable.tar.gz", "linux")),
        (macos, "`Apple Silicon` (arm64)", _cell("Installer_.dmg", "2563EB", "ProjectileMotionStudio-macos-arm64.dmg", "apple"), _cell("Portable_.zip", "059669", "ProjectileMotionStudio-macos-arm64-portable.zip")),
        (macos, "`Intel` (x64)", _cell("Installer_.dmg", "2563EB", "ProjectileMotionStudio-macos-x64.dmg", "apple"), _cell("Portable_.zip", "059669", "ProjectileMotionStudio-macos-x64-portable.zip")),
    ]

    lines = [
        version_note,
        "",
        "| Platform | Architecture | Installer | Portable |",
        "| --- | --- | --- | --- |",
    ]
    for platform, cpu_arch, installer, portable in rows:
        lines.append(f"| {platform} | {cpu_arch} | {installer} | {portable} |")

    if available_assets is not None and "SHA256SUMS.txt" in available_assets:
        lines.append("")
        lines.append(f"Checksums: [`SHA256SUMS.txt`]({base}/SHA256SUMS.txt)")

    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Update README download table and emit release notes.")
    parser.add_argument("--tag", default="latest", help="Release tag (e.g., v1.0.5 or 'latest').")
    parser.add_argument("--readme", default="README.md", help="Path to README.md.")
    parser.add_argument("--release-notes", default="", help="Optional output path for release notes markdown.")
    parser.add_argument("--assets-dir", default="", help="Directory containing built release assets to verify.")
    parser.add_argument("--strict", action="store_true", help="Fail if any expected platform asset is missing.")
    args = parser.parse_args()

    available: set[str] | None = None
    if args.assets_dir:
        assets_path = Path(args.assets_dir)
        available = {p.name for p in assets_path.iterdir() if p.is_file()}
        missing = [name for name in expected_asset_filenames() if name not in available]
        if args.strict and missing:
            raise FileNotFoundError(
                "Missing required release assets:\n  - " + "\n  - ".join(missing)
            )

    table = build_download_table(args.tag, available_assets=available)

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
