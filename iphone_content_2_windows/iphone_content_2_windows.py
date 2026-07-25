import sys
import os
import datetime
import subprocess
from pathlib import Path
from PIL import Image
from pillow_heif import register_heif_opener
from tqdm.auto import tqdm
import imageio_ffmpeg

# Register HEIF opener with Pillow
register_heif_opener()

class Logger:
    """Helper class to simultaneously print to console and write to a log file."""
    def __init__(self, log_path: Path):
        # Using utf-8 encoding is mandatory here to safely write emojis to a text file
        self.log_file = open(log_path, "a", encoding="utf-8")
        
        # Write a timestamp header for this run
        now = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        self.log_file.write(f"\n\n{'='*50}\n🚀 New Conversion Run: {now}\n{'='*50}\n")
        self.log_file.flush()
    
    def print(self, msg=""):
        print(msg)
        self.log_file.write(str(msg) + "\n")
        self.log_file.flush() # Force write to disk immediately
        
    def tqdm_write(self, msg=""):
        tqdm.write(msg)
        self.log_file.write(str(msg) + "\n")
        self.log_file.flush()
        
    def close(self):
        self.log_file.close()


def get_safe_output_path(input_path: Path, target_ext: str) -> tuple[Path, bool]:
    """
    Checks for file collisions. 
    Returns (safe_path, should_skip_because_already_converted)
    """
    base_output_path = input_path.with_suffix(target_ext)
    
    if not base_output_path.exists():
        return base_output_path, False
        
    input_mtime = input_path.stat().st_mtime
    
    # If the file exists and timestamps match (within 2 seconds for exFAT/FAT32 tolerance), 
    # we already converted this exact file
    if abs(base_output_path.stat().st_mtime - input_mtime) <= 2:
        return base_output_path, True
        
    # If timestamps differ, it's a completely different photo sharing the same name.
    # Auto-increment to find a safe name (e.g., IMG_7357_1.JPG)
    counter = 1
    while True:
        new_path = input_path.with_name(f"{input_path.stem}_{counter}{target_ext}")
        if not new_path.exists():
            return new_path, False
            
        if abs(new_path.stat().st_mtime - input_mtime) <= 2:
            return new_path, True
            
        counter += 1


def convert_to_jpg(input_path: Path, delete_original: bool, logger: Logger) -> tuple[bool, bool, bool]:
    """Converts a single HEIC file to JPG."""
    output_path, should_skip = get_safe_output_path(input_path, '.JPG')

    if should_skip:
        logger.tqdm_write(f"⏭️  Skipped (already converted): {output_path.name}")
        return False, False, True

    try:
        with Image.open(input_path) as img:
            img = img.convert("RGB")
            img.save(output_path, "JPEG", quality=95)

        # Sync timestamps so we can recognize our own conversions later
        os.utime(output_path, (input_path.stat().st_atime, input_path.stat().st_mtime))

        logger.tqdm_write(f"✅ Converted: {input_path.name} -> {output_path.name}")

        deletion_failed = False
        if delete_original:
            try:
                input_path.unlink()
                logger.tqdm_write(f"🗑️  Deleted original: {input_path.name}")
            except Exception as e:
                deletion_failed = True
                logger.tqdm_write(f"⚠️  Warning: Converted but failed to delete {input_path.name}: {e}")
        else:
            logger.tqdm_write(f"💾 Kept original: {input_path.name}")

        return True, deletion_failed, False

    except Exception as e:
        logger.tqdm_write(f"❌ Error converting {input_path.name}: {e}")
        return False, False, False


def convert_to_mp4(input_path: Path, delete_original: bool, logger: Logger) -> tuple[bool, bool, bool]:
    """Converts a single MOV file to MP4 using MoviePy's bundled FFmpeg."""
    output_path, should_skip = get_safe_output_path(input_path, '.mp4')

    if should_skip:
        logger.tqdm_write(f"⏭️  Skipped (already converted): {output_path.name}")
        return False, False, True

    try:
        # Get the path to the FFmpeg executable that MoviePy uses
        ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()

        cmd = [
            ffmpeg_exe,            
            '-y',                  
            '-i', str(input_path), 
            '-c:v', 'libx264',     
            '-preset', 'fast',
            '-crf', '23',
            '-c:a', 'aac',         
            '-threads', '4',
            '-map_metadata', '0',  
            '-pix_fmt', 'yuv420p', 
            str(output_path)
        ]
        
        # Execute FFmpeg directly
        process = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

        if process.returncode != 0:
            logger.tqdm_write(f"❌ FFmpeg Error on {input_path.name}:\n{process.stderr}")
            return False, False, False

        # Sync timestamps so we can recognize our own conversions later
        os.utime(output_path, (input_path.stat().st_atime, input_path.stat().st_mtime))

        logger.tqdm_write(f"✅ Converted: {input_path.name} -> {output_path.name}")

        deletion_failed = False
        if delete_original:
            try:
                input_path.unlink()
                logger.tqdm_write(f"🗑️  Deleted original: {input_path.name}")
            except Exception as e:
                deletion_failed = True
                logger.tqdm_write(f"⚠️  Warning: Converted but failed to delete {input_path.name}: {e}")
        else:
            logger.tqdm_write(f"💾 Kept original: {input_path.name}")

        return True, deletion_failed, False

    except Exception as e:
        logger.tqdm_write(f"❌ Python Error converting {input_path.name}: {e}")
        return False, False, False


def main(default_folder: str | None = None, delete_originals: bool = True, delete_aae: bool = True):
    if len(sys.argv) > 1:
        folder_str = sys.argv[1]
    elif default_folder is not None:
        folder_str = default_folder
    else:
        print("❌ Error: No directory specified.")
        return
    
    target_dir = Path(folder_str).resolve()

    if not target_dir.is_dir():
        print(f"❌ Error: The directory '{target_dir}' does not exist.")
        return

    # Initialize logger now that we know the target directory is valid
    log_path = target_dir / "conversion_log.txt"
    logger = Logger(log_path)

    logger.print(f"🔍 Scanning directory: {target_dir}")
    logger.print("This will process files in this folder and all subfolders...")

    media_files = [
        p for p in target_dir.rglob("*") 
        if p.is_file() 
        and p.suffix.lower() in ('.heic', '.heif', '.mov') 
        and not p.name.startswith("._")
    ]

    if not media_files:
        logger.print("ℹ️ No .heic, .heif, or .mov files found in the specified directory.")
    else:
        logger.print(f"📁 Found {len(media_files)} media file(s) to process.")
        logger.print(f"Original files will be {'deleted' if delete_originals else 'kept'} after conversion.")
        logger.print("-" * 50)

        successful = 0
        failed_conversions: list[Path] = []
        failed_deletions: list[Path] = []
        skipped_files: list[Path] = []

        for file_path in tqdm(media_files, desc="Converting", unit="file"):
            ext = file_path.suffix.lower()
            
            if ext in ('.heic', '.heif'):
                converted, deletion_failed, skipped = convert_to_jpg(file_path, delete_originals, logger)
            elif ext == '.mov':
                converted, deletion_failed, skipped = convert_to_mp4(file_path, delete_originals, logger)
                
            if skipped:
                skipped_files.append(file_path)
            elif converted:
                successful += 1
                if deletion_failed:
                    failed_deletions.append(file_path)
            else:
                failed_conversions.append(file_path)

        logger.print("-" * 50)
        logger.print("🎉 Conversion Complete!")
        logger.print(f"Successfully processed: {successful} / {len(media_files)} files.")
        
        if failed_conversions:
            logger.print("\n❌ Failed to convert the following files:")
            for p in failed_conversions:
                logger.print(f" - {p}")
        if failed_deletions:
            logger.print("\n⚠️ Converted but failed to delete the following originals:")
            for p in failed_deletions:
                logger.print(f" - {p}")
        if skipped_files:
            logger.print("\n⏭️ Skipped (already existed):")
            for p in skipped_files:
                logger.print(f" - {p}")

    # --- Cleanup .AAE files ---
    if delete_aae:
        logger.print("\n" + "-" * 50)
        logger.print("🔍 Scanning for .AAE sidecar files to remove...")
        
        aae_files = [
            p for p in target_dir.rglob("*") 
            if p.is_file() 
            and p.suffix.lower() == '.aae' 
            and not p.name.startswith("._")
        ]
        
        if aae_files:
            aae_deleted = 0
            for aae in aae_files:
                try:
                    aae.unlink()
                    aae_deleted += 1
                except Exception as e:
                    logger.print(f"⚠️ Failed to delete AAE {aae.name}: {e}")
            
            logger.print(f"🧹 Removed {aae_deleted} / {len(aae_files)} .AAE files.")
        else:
            logger.print("ℹ️ No .AAE files found.")

    logger.print(f"\n📄 A detailed log of this run has been saved to: {log_path}")
    logger.close()


if __name__ == "__main__":
    default_folder = r'S:\Yarden photos after jpg conversion' 
    delete_originals = True
    delete_aae_files = True  # <-- Set this to False if you ever want to keep .AAE files
    
    main(default_folder, delete_originals, delete_aae_files)