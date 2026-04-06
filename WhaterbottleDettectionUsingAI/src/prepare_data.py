import os
import shutil
from glob import glob
import argparse

def organize_data(raw_dir, processed_dir):
    """
    Organizes raw images into class-specific folders for training.
    Assumes filenames contain class identifiers.
    """
    os.makedirs(processed_dir, exist_ok=True)
    
    # Mapping based on the specific prefixes in the uploaded dataset
    mapping = {
        "good": "Good",
        "debris": "Crack",
        "no_cap": "Lid_Issue",
        "loose_cap": "Lid_Issue",
        "damaged_label": "Dent",
        "underfilled": "Dent",
        "wrong_bottle": "Dent"
    }
    
    print(f"Scanning {raw_dir} for images...")
    # Find all images in the raw directory (including splits)
    image_paths = []
    for ext in ['*.jpg', '*.jpeg', '*.png']:
        image_paths.extend(glob(os.path.join(raw_dir, "**", ext), recursive=True))
    
    count = 0
    for img_path in image_paths:
        filename = os.path.basename(img_path).lower()
        for prefix, folder in mapping.items():
            if filename.startswith(prefix):
                dest_folder = os.path.join(processed_dir, folder)
                os.makedirs(dest_folder, exist_ok=True)
                # Use a unique name to avoid collisions if same filename exists in train/val
                unique_name = f"{os.path.basename(os.path.dirname(img_path))}_{os.path.basename(img_path)}"
                shutil.copy(img_path, os.path.join(dest_folder, unique_name))
                count += 1
                break
                
    print(f"✅ Organized {count} images into {processed_dir}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Prepare dataset for classification.")
    parser.add_argument("--raw", default="data/raw", help="Path to raw dataset")
    parser.add_argument("--processed", default="data/processed", help="Path to processed dataset")
    args = parser.parse_args()
    
    organize_data(args.raw, args.processed)
