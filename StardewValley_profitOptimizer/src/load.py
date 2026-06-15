import json
import os
import re
import pandas as pd

data_dir = os.path.join(os.path.dirname(__file__), "..", "data")

files = {
    "crops": "/workspaces/StardewValley-crops/StardewValley_profitOptimizer/data/clean/stardew_crops_data_clean.json",
    "seeds": "/workspaces/StardewValley-crops/StardewValley_profitOptimizer/data/clean/stardew_seeds_data_clean.json",
    "artisan_goods": "/workspaces/StardewValley-crops/StardewValley_profitOptimizer/data/clean/stardew_artisan_goods_data_clean.json",
    "artisan_tools": "/workspaces/StardewValley-crops/StardewValley_profitOptimizer/data/clean/stardew_artisan_tools_data_clean.json",
}


def _load_raw(key: str) -> dict:
    path = os.path.join(data_dir, files[key])
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _clean_col_name(text: str) -> str:
    text = text.lower().strip()
    text = re.sub(r"[+%\(\)\s\-\']", "_", text)
    text = re.sub(r"__+", "_", text)
    return text.strip("_")

#crops
def load_crops() -> pd.DataFrame:
    raw = _load_raw("crops")
    
    base_rows = []
    price_rows = []

    for name, data in raw.items():
        if name == "null" or not data:
            continue

        # grape fix (error found while EDA)
        season_data = data.get("season", [])
        
        if name == "grape":
            standard_seasons = ["Spring", "Summer", "Fall", "Winter"]
            season_data = [
                match for match in standard_seasons 
                if any(match.lower() in str(item).lower() for item in season_data)
            ]

        # Base Crop 
        row = {
            "name": name,
            "seed": data.get("seed"),
            "season": season_data,
            "xp": data.get("xp"),
            "growth_time": data.get("growth_day"),
            "regrows": data.get("regrowth", {}).get("regrows", False),
            "regrowth_days": data.get("regrowth", {}).get("days"),
            "bundle_text": data.get("bundles", {}).get("text"),
            "quest_items": data.get("quests", {}).get("items", []),
        }

        # Energy & Health 
        energy_block = data.get("energy") or {}
        health_block = data.get("health") or {}
        for tier in ["normal", "silver", "gold", "iridium"]:
            row[f"energy_{tier}"] = energy_block.get(tier) if isinstance(energy_block, dict) else None
            row[f"health_{tier}"] = health_block.get(tier) if isinstance(health_block, dict) else None

        reactions = data.get("villager_reactions", {})
        row["loved_by"] = reactions.get("love", [])
        row["liked_by"] = reactions.get("like", [])
        row["disliked_by"] = reactions.get("dislike", [])
        row["hated_by"] = reactions.get("hate", [])
        
        base_rows.append(row)
        
        sell_blocks = data.get("sell_prices", {})
        for profession, crops_dict in sell_blocks.items():
            prof_clean = "Tiller (10%)" if "tiller" in profession.lower() else "None"
            if isinstance(crops_dict, dict):
                for _, qualities in crops_dict.items():
                    if isinstance(qualities, dict):
                        for q, price in qualities.items():
                            price_rows.append({
                                "name": name,
                                "profession": prof_clean,
                                "processing_type": "Raw",
                                "quality": q.capitalize(),
                                "sell_price": price
                            })

        artisan_blocks = data.get("artisan_sell_prices", {})
        for profession, products_dict in artisan_blocks.items():
            prof_clean = "Artisan (40%)" if "artisan" in profession.lower() else "None"
            if isinstance(products_dict, dict):
                for product_name, qualities in products_dict.items():
                    if isinstance(qualities, dict):
                        for q, price in qualities.items():
                            price_rows.append({
                                "name": name,
                                "profession": prof_clean,
                                "processing_type": product_name.replace("_", " ").title(),
                                "quality": q.capitalize(),
                                "sell_price": price
                            })

        recipes = data.get("recipes", {})
        for recipe_name, recipe_data in recipes.items():
            price = recipe_data.get("sell_price")
            if price is not None:
                price_rows.append({
                    "processing_type": "Recipe",
                    "quality": "Normal",
                    "sell_price": price,
                    "recipe_name": recipe_name.replace("_", " ").title(),
                    "recipe_ingredients": recipe_data.get("ingredients") 
                })

    df_base = pd.DataFrame(base_rows)
    df_prices = pd.DataFrame(price_rows)

    if df_prices.empty:
        return df_base

    df_final = pd.merge(df_base, df_prices, on="name", how="left")
    
    return df_final

#seeds
def load_seeds() -> pd.DataFrame:
    raw = _load_raw("seeds")
    base_rows = []
    purchase_rows = []

    for name, data in raw.items():
        if name == "null" or not data:
            continue

        row = {
            "seed_name": name,
            "crop": data.get("crop"),
            "season": data.get("season", []),
            "growth_day": data.get("growth_day"),
            "description": data.get("description"),
            "disliked_by": data.get("villager_reactions", {}).get("dislike", [])
        }
        base_rows.append(row)

        prices = data.get("purchase_prices", {})
        for vendor, val in prices.items():
            vendor_clean = vendor.replace("_", " ").title()
            
            if isinstance(val, list):
                purchase_rows.append({
                    "seed_name": name, "vendor": vendor_clean, "price_type": "Min", "purchase_price": val[0] 
                })
                if len(val) > 1:
                    purchase_rows.append({
                        "seed_name": name, "vendor": vendor_clean, "price_type": "Max", "purchase_price": val[1] 
                    })
            elif val is not None:
                purchase_rows.append({
                    "seed_name": name, "vendor": vendor_clean, "price_type": "Flat", "purchase_price": val if val>0 else None
                })

    df_base = pd.DataFrame(base_rows)
    df_purchases = pd.DataFrame(purchase_rows)
    
    if df_purchases.empty:
        return df_base
        
    df_final = pd.merge(df_base, df_purchases, on="seed_name", how="left")
    
    best_prices = df_purchases.groupby("seed_name")["purchase_price"].min().reset_index()
    best_prices.columns = ["seed_name", "best_seed_price"]
    
    return pd.merge(df_final, best_prices, on="seed_name", how="left")


# goods
def load_artisan_goods() -> pd.DataFrame:
    raw = _load_raw("artisan_goods")
    base_rows = []
    price_rows = []

    for name, data in raw.items():
        if name == "null" or not data:
            continue

        sell_field = data.get("sell_price", {})
        health_field = data.get("health", {})

        row = {
            "good_name": name,
            "source": data.get("source", []),
            "buffs": data.get("buff(s)"),
            "buff_duration": data.get("buff_duration"),
            "equipment": data.get("equipment"),
            "processing_min": data.get("processing_min"),
            "bundle_items": data.get("bundles", {}).get("items", []),
            "quests_text": data.get("quests", {}).get("text"),
            "health_multiplier": health_field.get("multiplier") if isinstance(health_field, dict) else None,
            "health_base_string": health_field.get("base") if isinstance(health_field, dict) else None,
        
        }

        reactions = data.get("villager_reactions", {})
        row["loved_by"] = reactions.get("love", [])
        row["liked_by"] = reactions.get("like", [])
        row["disliked_by"] = reactions.get("dislike", [])
        row["hated_by"] = reactions.get("hate", [])
        base_rows.append(row)

        sell_prices_block = data.get("sell_prices", {})
        
        if sell_prices_block:
            for profession, inner_dict in sell_prices_block.items():
                prof_clean = "Artisan (40%)" if "artisan" in profession.lower() else ("Rancher (20%)" if "rancher" in profession.lower() else "None")
                
                if isinstance(inner_dict, dict):
                    if "multiplier" in inner_dict:
                        price_rows.append({
                            "good_name": name, "profession": prof_clean, "is_aged_variant": False,
                            "quality": "Normal", "aged_days": 0, "sell_price": None,
                            "multiplier": inner_dict.get("multiplier"),
                            "base_string": inner_dict.get("base"),
                            "bonus": inner_dict.get("bonus"),
                            "raw_string": inner_dict.get("raw")
                        })
                    else:
                        for structural_key, quality_data in inner_dict.items():
                            if isinstance(quality_data, dict) and any(q in quality_data for q in ["normal", "silver", "gold", "iridium"]):
                                for true_quality, price_val in quality_data.items():
                                    if price_val is not None:
                                        price_rows.append({
                                            "good_name": name, "profession": prof_clean, "is_aged_variant": False,
                                            "quality": true_quality.capitalize(), "aged_days": 0, "sell_price": price_val,
                                            "multiplier": None, "base_string": None, "bonus": None, "raw_string": None
                                        })
                            else:
                                is_dict = isinstance(quality_data, dict)
                                price_rows.append({
                                    "good_name": name, "profession": prof_clean, "is_aged_variant": False,
                                    "quality": "Normal", "aged_days": 0, 
                                    "sell_price": None if is_dict else quality_data,
                                    "multiplier": quality_data.get("multiplier") if is_dict else None,
                                    "base_string": quality_data.get("base") if is_dict else None,
                                    "bonus": quality_data.get("bonus") if is_dict else None,
                                    "raw_string": quality_data.get("raw") if is_dict else None
                                })
                                
        else:
            is_dict = isinstance(sell_field, dict)
            if sell_field:  
                price_rows.append({
                    "good_name": name, "profession": "None", "is_aged_variant": False,
                    "quality": "Normal", "aged_days": 0, 
                    "sell_price": None if is_dict else sell_field,
                    "multiplier": sell_field.get("multiplier") if is_dict else None,
                    "base_string": sell_field.get("base") if is_dict else None,
                    "bonus": sell_field.get("bonus") if is_dict else None,
                    "raw_string": sell_field.get("raw") if is_dict else None
                })

        aged_block = data.get("aged_price") or {}
        if isinstance(aged_block, dict):
            for qual_key, qual_data in aged_block.items():
                qual_clean = re.sub(r"_quality.*", "", qual_key).replace("_", " ").title() if isinstance(qual_key, str) else qual_key
                
                if isinstance(qual_data, dict):
                    price_val = qual_data.get("price", {})
                    is_formula_dict = isinstance(price_val, dict)
                    
                    price_rows.append({
                        "good_name": name,
                        "profession": "None",
                        "is_aged_variant": True,
                        "quality": qual_clean if isinstance(qual_clean, str) and qual_clean.lower() in ["normal", "silver", "gold", "iridium"] else "Unknown",
                        "aged_days": qual_data.get("aged_days", 0),
                        "sell_price": None if is_formula_dict else price_val,
                        
                        "multiplier": price_val.get("multiplier") if is_formula_dict else None,
                        "base_string": price_val.get("base") if is_formula_dict else None,
                        "bonus": price_val.get("bonus") if is_formula_dict else None,
                        "raw_string": price_val.get("raw") if is_formula_dict else None
                    })

        aged_block = data.get("aged_price") or {}
        for qual_key, qual_data in aged_block.items():
            qual_clean = re.sub(r"_quality.*", "", qual_key).replace("_", " ").title() if isinstance(qual_key, str) else qual_key
            
            if isinstance(qual_data, dict):
                price_val = qual_data.get("price", {})
                
                price_rows.append({
                    "good_name": name,
                    "quality": qual_clean if isinstance(qual_clean, str) and qual_clean.lower() in ["normal", "silver", "gold", "iridium"] else "Unknown",
                    "aged_days": qual_data.get("aged_days"),
                    "sell_price": price_val 
                })

    df_base = pd.DataFrame(base_rows)
    df_prices = pd.DataFrame(price_rows)
    return pd.merge(df_base, df_prices, on="good_name", how="left") if not df_prices.empty else df_base


# tools
def load_artisan_tools() -> pd.DataFrame:
    raw = _load_raw("artisan_tools")
    base_rows = []
    material_rows = []

    for name, data in raw.items():
        if name == "null" or not data:
            continue

        level_required = None
        for src in data.get("recipe_source", []):
            if src.get("type") == "level" and src.get("skill") == "Farming":
                level_required = src.get("level")

        base_rows.append({
            "tool_name": name,
            "source": data.get("source"),
            "active_seasons": data.get("season", ["Spring", "Summer", "Fall", "Winter"]),
            "sell_price": data.get("sell_price", 0),
            "farming_level_required": level_required,
        })

        ingredients = data.get("ingredients", {})
        for ing_name, qty in ingredients.items():
            material_rows.append({
                "tool_name": name,
                "material_name": ing_name.replace("_", " ").title(),
                "quantity_required": int(qty)
            })

    df_base = pd.DataFrame(base_rows)
    df_mats = pd.DataFrame(material_rows)
    
    if df_mats.empty:
        return df_base.sort_values("farming_level_required", na_position="last").reset_index(drop=True)

    df_final = pd.merge(df_base, df_mats, on="tool_name", how="left")
    return df_final.sort_values("farming_level_required", na_position="last").reset_index(drop=True)

if __name__ == "__main__":
    crops_df = load_crops()
    seeds_df = load_seeds()
    goods_df = load_artisan_goods()
    tools_df = load_artisan_tools()

    print(f"Crops Frame Layout:         {crops_df.shape[0]} rows x {crops_df.shape[1]} columns")
    print(f"Seeds Frame Layout:         {seeds_df.shape[0]} rows x {seeds_df.shape[1]} columns")
    print(f"Artisan Goods Layout:       {goods_df.shape[0]} rows x {goods_df.shape[1]} columns")
    print(f"Artisan Tools Layout:       {tools_df.shape[0]} rows x {tools_df.shape[1]} columns")

    print("\nSample Columns in Clean Crops Frame:")
    print([c for c in crops_df.columns if "sell" in c or "day" in c])