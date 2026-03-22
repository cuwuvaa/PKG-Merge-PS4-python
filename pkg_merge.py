#!/usr/bin/env python3
from __future__ import annotations

import argparse
import shutil
from dataclasses import dataclass, field
from pathlib import Path

PKG_MAGIC = b"\x7fCNT"
BUFFER_SIZE = 1024 * 512


@dataclass
class PackageInfo:
    title_id: str
    root_file: Path | None = None
    parts: list[tuple[int, Path]] = field(default_factory=list)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Merge PS4 PKG parts into one file.")
    parser.add_argument("directory", type=Path, help="Folder containing PKG pieces")
    return parser.parse_args()


def has_pkg_magic(path: Path) -> bool:
    with path.open("rb") as handle:
        return handle.read(len(PKG_MAGIC)) == PKG_MAGIC


def collect_packages(directory: Path) -> dict[str, PackageInfo]:
    packages: dict[str, PackageInfo] = {}

    for file_path in directory.iterdir():
        file_name = file_path.name

        if file_path.suffix.lower() != ".pkg":
            print(f"[warn] '{file_name}' is not a PKG file. skipping...")
            continue

        if "-merged" in file_name:
            continue

        underscore_index = file_name.rfind("_")
        dot_index = file_name.find(".")
        if underscore_index == -1 or dot_index == -1 or underscore_index >= dot_index:
            print(f"[warn] '{file_name}' does not follow expected naming. skipping...")
            continue

        part_text = file_name[underscore_index + 1 : dot_index]
        title_id = file_name[:underscore_index]

        try:
            part_number = int(part_text)
        except ValueError:
            print(
                f"[warn] '{part_text}' is not a valid piece (fails integer conversion). skipping..."
            )
            continue

        package = packages.setdefault(title_id, PackageInfo(title_id=title_id))

        if has_pkg_magic(file_path):
            if package.root_file and package.root_file != file_path:
                print(
                    f"[warn] multiple root PKG files for {title_id}. using '{package.root_file.name}'."
                )
            else:
                package.root_file = file_path
                print(f"[success] found root PKG file for {title_id}")
            continue

        package.parts.append((part_number, file_path))
        print(f"[success] found piece {part_number} for PKG file {title_id}")

    return packages


def merge_packages(packages: dict[str, PackageInfo]) -> None:
    for title_id, package in packages.items():
        if not package.root_file:
            if package.parts:
                print(f"[warn] no root PKG file for {title_id}. skipping merge...")
            continue

        parts = sorted(package.parts, key=lambda part: part[0])
        pieces = len(parts)
        piece_label = "piece" if pieces == 1 else "pieces"
        print(f"[work] beginning to merge {pieces} {piece_label} for package {title_id}...")

        merged_file_name = f"{title_id}-merged.pkg"
        merged_path = package.root_file.parent / merged_file_name

        if merged_path.exists():
            merged_path.unlink()

        print("\t[work] copying root package file to new file...", end="")
        shutil.copyfile(package.root_file, merged_path)
        print("done")

        with merged_path.open("ab") as merged_file:
            for part_number, part_path in parts:
                total_size = part_path.stat().st_size
                if total_size == 0:
                    print(
                        f"\t[warn] part {part_number} for {title_id} is empty. skipping..."
                    )
                    continue

                copied = 0
                with part_path.open("rb") as part_file:
                    while True:
                        chunk = part_file.read(BUFFER_SIZE)
                        if not chunk:
                            break
                        merged_file.write(chunk)
                        copied += len(chunk)
                        percentage = (copied / total_size) * 100
                        print(
                            f"\r\t[work] merged {copied}/{total_size} bytes ({percentage:.0f}%) "
                            f"for part {part_number}...",
                            end="",
                            flush=True,
                        )
                print("done")


def main() -> int:
    args = parse_args()
    directory = args.directory

    if not directory.is_dir():
        print(f"[error] argument '{directory}' is not a directory")
        return 1

    packages = collect_packages(directory)
    merge_packages(packages)
    print("\n[success] completed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
