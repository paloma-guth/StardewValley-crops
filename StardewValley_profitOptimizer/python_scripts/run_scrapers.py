import os
import json
import csv

from crops_scraper import StardewCropScraper
from seeds_scraper import StardewSeedScraper
from artisan_scraper import ArtisanGoodScraper, ArtisanToolScraper

#Remember to be in the root directory

def load_unique_items(csv_path, column, filter_fn=None):
    with open(csv_path, "r", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        items = {row[column] for row in reader if not filter_fn or filter_fn(row[column])}
    return sorted(items)


def load_json(json_path):
    if os.path.exists(json_path):
        with open(json_path, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_json(json_path, data):
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def process_items(items, scraper_class, data_dict, label):
    for name in items:
        scraper = scraper_class(name)
        data = scraper.scrape()
        data_dict[name] = data
        print(f"Scraped data for {label}: {name}")


# File paths
paths = {
    "crops": {
        "csv": os.path.join("data", "raw", "Crops_and_seasons.csv"),
        "json": os.path.join("data", "raw", "stardew_crops_data.json"),
        "column": "crop",
        "filter": None,
        "scraper": StardewCropScraper,
        "label": "crop"
    },
    "seeds": {
        "csv": os.path.join("data", "raw", "Seeds_and_seasons.csv"),
        "json": os.path.join("data", "raw", "stardew_seeds_data.json"),
        "column": "crop",
        "filter": lambda name: name.endswith("Seeds") or name.endswith("Starter"),
        "scraper": StardewSeedScraper,
        "label": "seed"
    },
    "goods": {
        "csv": os.path.join("data", "raw", "Artisan_goods.csv"),
        "json": os.path.join("data", "raw", "stardew_artisan_goods_data.json"),
        "column": "product",
        "filter": None,
        "scraper": ArtisanGoodScraper,
        "label": "artisan goods"
    },
    "tools": {
        "csv": os.path.join("data", "raw", "Artisan_goods.csv"),
        "json": os.path.join("data", "raw", "stardew_artisan_tools_data.json"),
        "column": "equipment",
        "filter": lambda name: name != "Misc",
        "scraper": ArtisanToolScraper,
        "label": "artisan tools"
    }
}

# Processing
for key, config in paths.items():
    items = load_unique_items(config["csv"], config["column"], config["filter"])
    data_dict = load_json(config["json"])
    process_items(items, config["scraper"], data_dict, config["label"])
    save_json(config["json"], data_dict)
