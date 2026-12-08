"""File Organizer - tidy a cluttered folder (e.g. Downloads) automatically.

Usage
    python file_organizer.py                      # organize ~/Downloads
    python file_organizer.py "D:/Some/Folder"     # organize another folder
    python file_organizer.py --dry-run            # preview only, move nothing
    python file_organizer.py --watch 60           # re-check every 60 seconds

What it does
- Looks at each file's extension and moves it into a category subfolder:
  Documents, Images, Videos, Archives, Code (plus Audio, Others)
- Creates category folders only when they are needed
- Never overwrites: if a name already exists, the file becomes name (1).ext, etc.
- Skips subfolders, hidden files, unfinished downloads and this script itself
- Catches permission / in-use / OS errors and keeps going
- Writes every action to organizer.log inside the target folder
"""

import argparse
import logging
import shutil
import sys
import time
from pathlib import Path

CATEGORIES = {
    "Documents": {".pdf", ".doc", ".docx", ".txt", ".rtf", ".odt", ".xls",
                  ".xlsx", ".csv", ".ppt", ".pptx", ".md", ".epub"},
    "Images": {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".svg", ".webp",
               ".tiff", ".ico", ".heic"},
    "Videos": {".mp4", ".mkv", ".avi", ".mov", ".wmv", ".flv", ".webm", ".m4v"},
    "Archives": {".zip", ".rar", ".7z", ".tar", ".gz", ".bz2", ".xz", ".iso"},
    "Code": {".py", ".js", ".ts", ".java", ".c", ".cpp", ".h", ".cs", ".html",
             ".css", ".json", ".xml", ".sql", ".sh", ".bat", ".php", ".go",
             ".rb", ".ipynb"},
    "Audio": {".mp3", ".wav", ".flac", ".aac", ".ogg", ".m4a"},
}
OTHERS = "Others"

# Files that are still downloading / temporary - leave them alone
SKIP_SUFFIXES = {".crdownload", ".part", ".tmp", ".download", ".partial"}

LOG_NAME = "organizer.log"


def category_for(path: Path) -> str:
    ext = path.suffix.lower()
    for category, extensions in CATEGORIES.items():
        if ext in extensions:
            return category
    return OTHERS


def unique_destination(dest: Path) -> Path:
    """Return a path that doesn't exist yet: file.txt -> file (1).txt -> file (2).txt"""
    if not dest.exists():
        return dest
    counter = 1
    while True:
        candidate = dest.with_name(f"{dest.stem} ({counter}){dest.suffix}")
        if not candidate.exists():
            return candidate
        counter += 1


def should_skip(path: Path, script_path: Path) -> bool:
    if not path.is_file() or path.is_symlink():
        return True                      # folders, symlinks
    if path.name.startswith("."):
        return True                      # hidden files
    if path.suffix.lower() in SKIP_SUFFIXES:
        return True                      # unfinished downloads
    if path.name == LOG_NAME or path.resolve() == script_path:
        return True                      # our own log / script
    return False


def organize(folder: Path, dry_run: bool = False) -> dict:
    stats = {"moved": 0, "skipped": 0, "errors": 0}
    script_path = Path(__file__).resolve()

    try:
        entries = list(folder.iterdir())
    except PermissionError:
        logging.error("No permission to read folder: %s", folder)
        stats["errors"] += 1
        return stats

    for item in entries:
        try:
            if should_skip(item, script_path):
                stats["skipped"] += 1
                continue

            category = category_for(item)
            target_dir = folder / category
            destination = unique_destination(target_dir / item.name)

            if dry_run:
                logging.info("[DRY RUN] %s -> %s", item.name,
                             destination.relative_to(folder))
            else:
                target_dir.mkdir(exist_ok=True)       # create folder on demand
                shutil.move(str(item), str(destination))
                logging.info("Moved %s -> %s", item.name,
                             destination.relative_to(folder))
            stats["moved"] += 1

        except PermissionError:
            logging.warning("Permission denied (skipped): %s", item.name)
            stats["errors"] += 1
        except FileNotFoundError:
            logging.warning("File disappeared before it could be moved: %s",
                            item.name)
            stats["errors"] += 1
        except OSError as exc:                         # in use, disk full, etc.
            logging.warning("Could not move %s: %s", item.name, exc)
            stats["errors"] += 1

    return stats


def setup_logging(folder: Path, dry_run: bool):
    handlers = [logging.StreamHandler(sys.stdout)]
    if not dry_run:
        try:
            handlers.append(logging.FileHandler(folder / LOG_NAME,
                                                encoding="utf-8"))
        except OSError:
            pass                                       # can't write log; console only
    logging.basicConfig(level=logging.INFO, handlers=handlers, force=True,
                        format="%(asctime)s  %(levelname)-7s %(message)s",
                        datefmt="%H:%M:%S")


def main():
    parser = argparse.ArgumentParser(description="Organize a cluttered folder.")
    parser.add_argument("folder", nargs="?", default=str(Path.home() / "Downloads"),
                        help="folder to organize (default: ~/Downloads)")
    parser.add_argument("--dry-run", action="store_true",
                        help="show what would happen without moving anything")
    parser.add_argument("--watch", type=int, metavar="SECONDS",
                        help="keep running and re-organize every N seconds")
    args = parser.parse_args()

    folder = Path(args.folder).expanduser().resolve()
    if not folder.is_dir():
        print(f"Error: '{folder}' is not a folder.")
        sys.exit(1)

    setup_logging(folder, args.dry_run)
    logging.info("Organizing: %s%s", folder, "  (dry run)" if args.dry_run else "")

    try:
        while True:
            stats = organize(folder, args.dry_run)
            logging.info("Done - moved: %d, skipped: %d, errors: %d",
                         stats["moved"], stats["skipped"], stats["errors"])
            if not args.watch:
                break
            time.sleep(args.watch)
    except KeyboardInterrupt:
        logging.info("Stopped by user.")


if __name__ == "__main__":
    main()
