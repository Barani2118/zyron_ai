"""Safe ZIP extraction: blocks path tricks (zip-slip), links and zip bombs."""
import stat
import zipfile
from pathlib import Path


class UnsafeZip(Exception):
    pass


def safe_extract(zip_path, dest, max_files=3000, max_total_mb=150):
    dest = Path(dest).resolve()
    dest.mkdir(parents=True, exist_ok=True)
    limit = max_total_mb * 1024 * 1024
    total = 0
    with zipfile.ZipFile(zip_path) as archive:
        members = archive.infolist()
        if len(members) > max_files:
            raise UnsafeZip(f"The ZIP has more than {max_files} files.")
        for info in members:
            name = info.filename
            if name.startswith(("/", "\\")) or ":" in name.split("/")[0]:
                raise UnsafeZip(f"Unsafe path in the ZIP: {name}")
            if stat.S_ISLNK(info.external_attr >> 16):
                raise UnsafeZip(f"Links inside a ZIP are not allowed: {name}")
            target = (dest / name).resolve()
            if target != dest and not target.is_relative_to(dest):
                raise UnsafeZip(f"Unsafe path in the ZIP: {name}")
            if info.is_dir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(info) as source, open(target, "wb") as out:
                while chunk := source.read(1024 * 64):
                    total += len(chunk)
                    if total > limit:
                        raise UnsafeZip(f"The ZIP expands to more than {max_total_mb} MB.")
                    out.write(chunk)
    return dest
