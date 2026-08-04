import os
import shutil
import hashlib
import logging
import subprocess
from pathlib import Path
from collections import defaultdict

def is_git_related(path):
    """Check if a path is git-related (contains 'git' or 'GIT' in any part of the path)"""
    path_str = str(path).lower()
    path_parts = Path(path_str).parts
    return any('git' in part.lower() for part in path_parts)

def hash_file(path, chunk_size=8192):
    hasher = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(chunk_size), b''):
            hasher.update(chunk)
    return hasher.hexdigest()

def auto_rename(destination, file_hash):
    return destination.with_name(f"{destination.stem}_{file_hash[:8]}{destination.suffix}")

# Logging setup
logging.basicConfig(filename='organize_log.txt', level=logging.INFO, format='%(message)s')

file_types = {
    "Documents": ["csv", "doc", "docx", "xls", "xlsx", "txt", "sh", "ps1", "ppt", "pptx", "pdf", "pps", "rtf", "odt", "ods", "odp", "md", "tex", "epub", "mobi"],
    "Videos": ["mp4", "mkv", "mov", "avi", "webm", "flv", "ts", "mpeg", "mpg", "3gp", "ogv", "asf", "rm", "wav", "m4v","webm"],
    "Music": ["mp3", "wav", "flac", "aac", "m4a", "ogg", "wma", "opus", "aiff", "alac", "ape", "mka"],
    "Pictures": ["jpg", "jpeg", "png", "bmp", "gif", "tiff", "webp", "svg", "heic", "raw", "nef"],
    "Archives": ["zip", "tar", "gz", "rar", "7z", "bz2", "xz", "iso", "tar.gz", "tar.bz2", "tar.xz"]
}

def sanitize_name(name):
    return ''.join(c if c.isalnum() or c in ['_', '-', '.'] else '_' for c in name).replace(' ', '_')

def safe_rglob(path, pattern):
    """Yield Path objects matching pattern, skipping unreadable directories."""
    try:
        yield from path.rglob(pattern)
    except (OSError, PermissionError) as e:
        logging.warning(f"Could not access {path}: {e}")
        return

def organize_directory(base, target_base=None):
    """
    Organizes files in the given directory into categorized subfolders.
    """
    import sys
    import time
    base = Path(base).expanduser().resolve()
    if target_base is None:
        target_base = base
    else:
        target_base = Path(target_base).expanduser().resolve()
    # Gather all files to process first (excluding Git-related files)
    all_files = []
    for category, extensions in file_types.items():
        for ext in extensions:
            for file_path in safe_rglob(base, f'*.{ext}'):
                if file_path.is_file() and not is_git_related(file_path):
                    all_files.append(file_path)
    total_files = len(all_files)
    if total_files == 0:
        print(f"No files to organize in {base}.")
        return

    start_time = time.time()
    processed = 0
    spinner = ['|', '/', '-', '\\']
    spin_idx = 0

    def print_status():
        elapsed = time.time() - start_time
        avg_time = elapsed / processed if processed else 0.01
        est_total = avg_time * total_files
        est_left = est_total - elapsed
        mins, secs = divmod(int(est_left), 60)
        percent = processed / total_files * 100
        sys.stdout.write(f"\r{spinner[spin_idx % 4]} Processed {processed}/{total_files} files | {percent:.1f}% | ETA: {mins:02d}:{secs:02d} ")
        sys.stdout.flush()

    for category, extensions in file_types.items():
        target_root = target_base / category
        target_root.mkdir(parents=True, exist_ok=True)
        for ext in extensions:
            subfolder = target_root / ext
            subfolder.mkdir(parents=True, exist_ok=True)
            for path in safe_rglob(base, f'*.{ext}'):
                if not path.is_file():
                    continue
                if is_git_related(path):
                    continue
                sanitized = sanitize_name(path.name)
                file_hash = hash_file(path)
                destination = subfolder / sanitized
                if destination.exists():
                    # If files are identical, remove the source
                    if hash_file(destination) == file_hash:
                        logging.info(f"Duplicate removed: {path}")
                        path.unlink()
                    else:
                        # Decide which file to keep: latest mtime, or if equal, largest size
                        src_mtime = path.stat().st_mtime
                        dst_mtime = destination.stat().st_mtime
                        src_size = path.stat().st_size
                        dst_size = destination.stat().st_size
                        # If source is newer, or same mtime but larger, replace destination
                        if (src_mtime > dst_mtime) or (src_mtime == dst_mtime and src_size > dst_size):
                            try:
                                shutil.move(str(path), str(destination))
                                logging.info(f"Replaced with newer/larger: {path} → {destination}")
                            except Exception as e:
                                logging.error(f"Failed to replace {destination} with {path}: {e}")
                        else:
                            # Otherwise, keep destination, optionally rename source
                            renamed = auto_rename(destination, file_hash)
                            try:
                                shutil.move(str(path), str(renamed))
                                logging.info(f"Kept existing, renamed incoming: {path} → {renamed}")
                            except Exception as e:
                                logging.error(f"Failed to move {path} to {renamed}: {e}")
                else:
                    try:
                        shutil.move(str(path), str(destination))
                        logging.info(f"Moved: {path} → {destination}")
                    except Exception as e:
                        logging.error(f"Failed to move {path} to {destination}: {e}")
                        continue
                processed += 1
                spin_idx += 1
                print_status()

    # Remove empty folders from base (bottom-up)
    try:
        for folder in sorted(base.rglob('*'), key=lambda p: len(str(p)), reverse=True):
            if (folder.is_dir() and folder != base and 
                not any(folder.iterdir()) and 
                not is_git_related(folder)):
                folder.rmdir()
                logging.info(f"Removed empty folder: {folder}")
    except Exception as e:
        logging.warning(f"Could not remove some empty folders: {e}")
    elapsed = time.time() - start_time
    sys.stdout.write(f"\rDone! Processed {processed}/{total_files} files in {int(elapsed//60):02d}:{int(elapsed%60):02d}           \n")
    sys.stdout.flush()

def main_organize_and_sync():
    print("This script will organize both the target and local directories before syncing.")
    target_dir = input("Enter the path of the TARGET directory (one side of sync): ").strip()
    source_dir = input("Enter the path of the SOURCE directory (other side of sync): ").strip()
    print(f"\nOrganizing target directory: {target_dir}")
    organize_directory(target_dir)
    print(f"\nOrganizing source directory: {source_dir}")
    organize_directory(source_dir)

    # First sync: target -> source
    print(f"\nSyncing files from {target_dir} to {source_dir} using rsync...")
    cmd1 = [
        'rsync', '-av', '--update', '--progress',
        f"{os.path.abspath(target_dir)}/",
        f"{os.path.abspath(source_dir)}/"
    ]
    result1 = subprocess.run(cmd1, capture_output=True, text=True)
    if result1.returncode == 0:
        print("First rsync (target to source) completed successfully.")
    else:
        print(f"First rsync failed: {result1.stderr}")

    # Second sync: source -> target
    print(f"\nSyncing files from {source_dir} to {target_dir} using rsync...")
    cmd2 = [
        'rsync', '-av', '--update', '--progress',
        f"{os.path.abspath(source_dir)}/",
        f"{os.path.abspath(target_dir)}/"
    ]
    result2 = subprocess.run(cmd2, capture_output=True, text=True)
    if result2.returncode == 0:
        print("Second rsync (source to target) completed successfully.")
    else:
        print(f"Second rsync failed: {result2.stderr}")

    # Final cleanup: remove any empty directories created or left behind
    def remove_empty_dirs(root_paths):
        """Recursively remove empty directories under each path in root_paths.

        Safety:
        - Never remove the provided root path itself.
        - Skip git-related dirs.
        - Only remove directories that are empty (no files or subdirs).
        """
        for root in root_paths:
            try:
                root = Path(root).expanduser().resolve()
            except Exception:
                continue
            # Walk bottom-up: remove deepest dirs first
            for dirpath in sorted(root.rglob('*'), key=lambda p: len(str(p)), reverse=True):
                try:
                    if not dirpath.is_dir():
                        continue
                    # don't remove the root itself
                    if dirpath == root:
                        continue
                    # skip git-related
                    if is_git_related(dirpath):
                        continue
                    # only remove if empty
                    try:
                        next(dirpath.iterdir())
                        # has contents
                        continue
                    except StopIteration:
                        pass
                    dirpath.rmdir()
                    logging.info(f"Removed empty folder: {dirpath}")
                except Exception as e:
                    logging.debug(f"Could not remove {dirpath}: {e}")

    # Call cleanup on both source and target (and current working dir just in case)
    try:
        remove_empty_dirs([target_dir, source_dir, os.getcwd()])
        print("Empty folders removed where possible.")
    except Exception as e:
        logging.warning(f"Error during final empty-folder cleanup: {e}")


if __name__ == "__main__":
    main_organize_and_sync()

