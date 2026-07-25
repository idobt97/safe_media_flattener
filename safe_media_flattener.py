import os
import shutil
from pathlib import Path
from tqdm.auto import tqdm

def get_safe_target_path(src_file: Path, target_dir: Path) -> tuple[Path, bool]:
    """
    Determines a safe target path.
    Returns (safe_path, should_skip_because_already_copied)
    """
    base_name = src_file.name
    target_file = target_dir / base_name

    # If no file with this name exists, it's safe to copy
    if not target_file.exists():
        return target_file, False

    src_stat = src_file.stat()
    tgt_stat = target_file.stat()

    # If size and modification time match (within 2 seconds), it's the exact same file
    if src_stat.st_size == tgt_stat.st_size and abs(src_stat.st_mtime - tgt_stat.st_mtime) <= 2:
        return target_file, True

    # Collision: Different file sharing the same name. Find a safe incremented name.
    counter = 1
    while True:
        new_name = f"{src_file.stem}_{counter}{src_file.suffix}"
        new_target = target_dir / new_name
        
        if not new_target.exists():
            return new_target, False
            
        new_tgt_stat = new_target.stat()
        if src_stat.st_size == new_tgt_stat.st_size and abs(src_stat.st_mtime - new_tgt_stat.st_mtime) <= 2:
            return new_target, True
            
        counter += 1


def smart_media_organizer(source_folder_path: str, target_folder_path: Path):
    source_dir = Path(source_folder_path).resolve()
    target_dir = Path(target_folder_path).resolve()

    if not source_dir.exists() or not source_dir.is_dir():
        print(f"❌ Error: Invalid source directory: {source_dir}")
        return

    # Create the target directory if it doesn't exist
    target_dir.mkdir(parents=True, exist_ok=True)

    print(f"📁 Source: {source_dir}")
    print(f"🎯 Target: {target_dir}")
    print("-" * 50)
    print("🔍 Scanning for files...")

    # Grab all files in the source directory and subdirectories
    all_files = [p for p in source_dir.rglob("*") if p.is_file() and not p.name.startswith("._")]

    if not all_files:
        print("ℹ️ No files found in the source directory.")
        return

    print(f"Found {len(all_files)} files. Starting copy process...\n")

    copied_count = 0
    skipped_count = 0
    error_count = 0

    for file_path in tqdm(all_files, desc="Copying Media", unit="file"):
        try:
            target_path, should_skip = get_safe_target_path(file_path, target_dir)

            if should_skip:
                skipped_count += 1
                continue

            # Copy file and preserve metadata (timestamps, etc.)
            shutil.copy2(file_path, target_path)
            copied_count += 1

        except Exception as e:
            tqdm.write(f"⚠️ Error processing {file_path.name}: {e}")
            error_count += 1

    print("\n" + "=" * 50)
    print("✅ OPERATION COMPLETE")
    print(f"Successfully copied: {copied_count}")
    print(f"Skipped (already exist): {skipped_count}")
    if error_count > 0:
        print(f"Errors: {error_count}")
    print("=" * 50)


if __name__ == "__main__":
    # Settings
    source_directory = r"S:\Wifes phootos directory" # Change this to your source directory
    desktop_dir = Path.home() / 'Desktop' / 'all wifes photos'  # Change this to your desired target directory
    
    # Run the organizer
    smart_media_organizer(source_directory, desktop_dir)