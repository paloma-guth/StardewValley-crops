import json
import os
from json_clean import DataCleaner

raw_data_dir = os.path.join("data", "raw")
clean_data_dir = os.path.join("data", "clean")

files_to_clean = [
    {
        "input_path": os.path.join(raw_data_dir, "stardew_crops_data.json"),
        "output_path": os.path.join(clean_data_dir, "stardew_crops_data_clean.json"),
        "data_type": "crops"
    },
    {
        "input_path": os.path.join(raw_data_dir, "stardew_seeds_data.json"),
        "output_path": os.path.join(clean_data_dir, "stardew_seeds_data_clean.json"),
        "data_type": "seeds"
    },
    {
        "input_path": os.path.join(raw_data_dir, "stardew_artisan_goods_data.json"),
        "output_path": os.path.join(clean_data_dir, "stardew_artisan_goods_data_clean.json"),
        "data_type": "goods"
    },
    {
        "input_path": os.path.join(raw_data_dir, "stardew_artisan_tools_data.json"),
        "output_path": os.path.join(clean_data_dir, "stardew_artisan_tools_data_clean.json"),
        "data_type": "tools"
    }
]

# ---------- Cleaning Function ---------- #
def clean_and_save_file(input_path, output_path, data_type):
    """Load, clean, and save a JSON file."""
    print(f"🧹 Cleaning {data_type} from {input_path}...")
    
    # Check if input file exists
    if not os.path.exists(input_path):
        print(f"❌ File not found: {input_path}")
        return False
    
    try:
        # Load the JSON data
        with open(input_path, 'r', encoding='utf-8') as f:
            raw_data = json.load(f)
        
        print(f"📊 Loaded {len(raw_data)} items from {data_type}")
        
        # Initialize the cleaner
        cleaner = DataCleaner(raw_data)
        
        # Run the cleaning pipeline
        cleaned_data = cleaner.run_all(data_type)
        
        # Create output directory if it doesn't exist
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        # Save the cleaned data
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(cleaned_data, f, indent=2, ensure_ascii=False)
        
        print(f"✅ Successfully cleaned and saved {len(cleaned_data)} items to {output_path}")
        
        # Print a sample for inspection
        print("🔍 Sample of cleaned data:")
        first_key = next(iter(cleaned_data.keys()))
        sample = {first_key: cleaned_data[first_key]}
        print(json.dumps(sample, indent=2, ensure_ascii=False))
        print("-" * 50)
        
        return True
        
    except Exception as e:
        print(f"❌ Error cleaning {data_type}: {e}")
        return False

# ---------- Main Execution ---------- #
def main():
    print("🚀 Starting JSON cleaning process...")
    print("=" * 60)
    
    success_count = 0
    total_count = len(files_to_clean)
    
    for file_info in files_to_clean:
        success = clean_and_save_file(
            file_info["input_path"],
            file_info["output_path"],
            file_info["data_type"]
        )
        if success:
            success_count += 1
    
    print("=" * 60)
    print(f"🎉 Cleaning complete! {success_count}/{total_count} files processed successfully")
    
    if success_count < total_count:
        print("⚠️  Some files failed to process. Check the errors above.")

# ---------- Run the script ---------- #
if __name__ == "__main__":
    main()