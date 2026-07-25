# safe_photo_flattener

safe_photo_flattener is a small utility that flattens a directory tree by copying all files from a source folder (and its subfolders) into a single target folder, preserving file metadata and avoiding accidental overwrites.

## Features
- Copies all files recursively from the source to a single target folder.
- Preserves metadata (timestamps) using `shutil.copy2`.
- Skips exact duplicates determined by file size and modification time (within 2 seconds).
- Handles filename collisions by appending an incrementing suffix (e.g., `_1`).
- Progress bar via `tqdm` and a final summary of copied, skipped, and errored files.

## Requirements
- Python 3.8+
- `tqdm`

You can install the requirements with pip:

```bash
pip install -r requirements.txt
```

Or install the single dependency directly:

```bash
pip install tqdm
```

## Usage
1. Open `safe_photo_flattener.py` and edit the `source_directory` and `desktop_dir` (target) variables near the bottom of the file to point to your source photos and desired target folder.
2. Run the script:

```bash
python safe_photo_flattener.py
```

The script will scan the source, copy files to the target folder, and print a summary when finished.

## Configuration options (quick)
- Change the `source_directory` variable to your source path.
- Change `desktop_dir` to set a different destination.
- Exclude files by modifying the filter in the `all_files` list comprehension (currently skips names starting with `._`).

## Behavior and limitations
- Duplicate detection is based only on file size and modification time; files with identical content but different mtimes or sizes will be treated as distinct.
- The tool flattens folders into a single directory; it does not organize by date or album.
- No dry-run mode by default.

## Suggested improvements
- Add SHA256 or MD5 hashing for content-based deduplication (optional flag).
- Add a CLI (argparse) to set source/target, dry-run, hashing, and naming strategy.
- Optionally group files into subfolders by date or camera/album metadata.

## Files
- `safe_photo_flattener.py` — main script
- `requirements.txt` — dependency list

## License & Author
Use as you like. Update the script to fit your workflow.
