"""The release zip: the committed plugin files plus the icon masks on disk.

    python tools/make_zip.py        -> releases/qgis_studio_themes-<version>.zip

Commit first (it packs HEAD) and run tools/build_masks.py after the last
change to an icon module: only the masks of this code go in.
"""
import io
import re
import subprocess
import sys
import tarfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KEEP = ("LICENSE", "fonts", "icon.png", "icon.svg", "icons", "metadata.txt", "themes", "i18n")


def main():
    version = re.search(r"^version=(.+)$", (ROOT / "metadata.txt").read_text(encoding="utf-8"), re.M).group(1).strip()
    masks = sorted((ROOT / "masks").rglob("*.png"))
    folders = {mask.parent.relative_to(ROOT / "masks").parts[0] for mask in masks}
    if len(folders) != 1:
        sys.exit(f"masks/ should hold one folder (tools/build_masks.py), found: {sorted(folders)}")
    out = ROOT / "releases" / f"qgis_studio_themes-{version}.zip"
    head = subprocess.run(["git", "-C", str(ROOT), "archive", "HEAD"], check=True, capture_output=True).stdout
    count = 0
    with tarfile.open(fileobj=io.BytesIO(head)) as tar, \
            zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for member in sorted(tar.getmembers(), key=lambda m: m.name):
            top = member.name.split("/")[0]
            if member.isfile() and (top in KEEP or "/" not in member.name and member.name.endswith(".py")):
                archive.writestr(f"qgis_studio_themes/{member.name}", tar.extractfile(member).read())
                count += 1
        for mask in masks:
            archive.write(mask, f"qgis_studio_themes/{mask.relative_to(ROOT).as_posix()}")
            count += 1
    print(out, count, "files,", out.stat().st_size, "bytes; masks:", folders.pop())


if __name__ == "__main__":
    main()
