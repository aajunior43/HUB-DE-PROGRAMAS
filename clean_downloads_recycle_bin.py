import argparse
import os
import shutil
import sys
from pathlib import Path
import ctypes

def downloads_path():
    base = os.environ.get("USERPROFILE") or str(Path.home())
    p = Path(base) / "Downloads"
    return p

def on_rm_error(func, path, exc_info):
    try:
        os.chmod(path, 0o700)
        func(path)
    except Exception:
        pass

def clean_directory_contents(dir_path: Path, dry_run: bool = False):
    if not dir_path.exists() or not dir_path.is_dir():
        return []
    deleted = []
    for entry in dir_path.iterdir():
        try:
            if dry_run:
                deleted.append(str(entry))
                continue
            if entry.is_dir():
                shutil.rmtree(entry, onerror=on_rm_error)
                deleted.append(str(entry))
            else:
                entry.unlink(missing_ok=True)
                deleted.append(str(entry))
        except Exception:
            pass
    return deleted

def empty_recycle_bin(dry_run: bool = False):
    if dry_run:
        return True
    SHERB_NOCONFIRMATION = 0x00000001
    SHERB_NOPROGRESSUI = 0x00000002
    SHERB_NOSOUND = 0x00000004
    try:
        res = ctypes.windll.shell32.SHEmptyRecycleBinW(None, None, SHERB_NOCONFIRMATION | SHERB_NOPROGRESSUI | SHERB_NOSOUND)
        return res == 0
    except Exception:
        return False

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    dpath = downloads_path()
    deleted = clean_directory_contents(dpath, dry_run=args.dry_run)
    recycle_ok = empty_recycle_bin(dry_run=args.dry_run)
    print("Downloads:")
    for item in deleted:
        print(item)
    print("Lixeira:")
    print("ok" if recycle_ok else "erro")
    if args.dry_run:
        print("execucao a seco")

if __name__ == "__main__":
    if sys.platform != "win32":
        print("Somente Windows")
        sys.exit(1)
    main()