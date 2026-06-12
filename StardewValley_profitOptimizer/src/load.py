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
    """Removes special characters to ensure column names pass safely into MySQL later."""
    text = text.lower().strip()
    text = re.sub(r"[+%\(\)\s\-\']", "_", text)
    text = re.sub(r"__+", "_", text)
    return text.strip("_")

#crops
def load_crops() -> pd.DataFrame:
    raw = _load_raw("crops")
    rows = []

    for name, data in raw.items():
        if name == "null":
            continue

        row = {
            "name": name,
            "seed": data.get("seed"),
            "season": data.get("season", []),
            "xp": data.get("xp"),
            "growth_time": data.get("growth_day"),
            "regrows": data.get("regrowth", {}).get("regrows", False),
            "regrowth_days": data.get("regrowth", {}).get("days"),
            "bundle_text": data.get("bundles", {}).get("text"),
            "quest_items": data.get("quests", {}).get("items", []),
        }

        # Energy & Health Tiers
        energy_block = data.get("energy") or {}
        health_block = data.get("health") or {}

        for tier in ["normal", "silver", "gold", "iridium"]:
            row[f"energy_{tier}"] = (
                energy_block.get(tier) if isinstance(energy_block, dict) else None
            )
            row[f"health_{tier}"] = (
                health_block.get(tier) if isinstance(health_block, dict) else None
            )

        sell_blocks = data.get("sell_prices", {})
        for profession, crops_dict in sell_blocks.items():
            prof_clean = _clean_col_name(profession)
            if isinstance(crops_dict, dict):
                for crop_item, qualities in crops_dict.items():
                    if isinstance(qualities, dict):
                        for q, price in qualities.items():
                            row[f"sell_{prof_clean}_{q}"] = price


        artisan_blocks = data.get("artisan_sell_prices", {})
        for profession, products_dict in artisan_blocks.items():
            prof_clean = _clean_col_name(profession)
            if isinstance(products_dict, dict):
                for product_name, qualities in products_dict.items():
                    product_clean = _clean_col_name(product_name)
                    if isinstance(qualities, dict):
                        for q, price in qualities.items():
                            row[f"{prof_clean}_{product_clean}_{q}"] = price

        recipes = data.get("recipes", {})
        for recipe_name, recipe_data in recipes.items():
            recipe_clean = _clean_col_name(recipe_name)
            row[f"recipe_{recipe_clean}_sell_price"] = recipe_data.get(
                "sell_price"
            )


        reactions = data.get("villager_reactions", {})
        row["loved_by"] = reactions.get("love", [])
        row["liked_by"] = reactions.get("like", [])
        row["disliked_by"] = reactions.get("dislike", [])
        row["hated_by"] = reactions.get("hate", [])

        rows.append(row)

    return pd.DataFrame(rows)

#seeds
def load_seeds() -> pd.DataFrame:
    raw = _load_raw("seeds")
    rows = []

    for name, data in raw.items():
        prices = data.get("purchase_prices", {})

        def _parse_price(val):
            return val[0] if isinstance(val, list) else val

        row = {
            "name": name,
            "crop": data.get("crop"),
            "season": data.get("season", []),
            "growth_day": data.get("growth_day"),
            "description": data.get("description"),
            "price_general_store": _parse_price(prices.get("general_store")),
            "price_joja_mart": _parse_price(prices.get("joja_mart")),
            "price_night_market": _parse_price(
                prices.get("night_market(winter_17)")
            ),
        }

        tc_val = prices.get("traveling_cart")
        if isinstance(tc_val, list):
            row["price_traveling_cart_min"] = tc_val[0]
            row["price_traveling_cart_max"] = tc_val[1]
        else:
            row["price_traveling_cart_min"] = tc_val
            row["price_traveling_cart_max"] = tc_val

        reactions = data.get("villager_reactions", {})
        row["disliked_by"] = reactions.get("dislike", [])

        rows.append(row)

    df = pd.DataFrame(rows)
    price_cols = [
        "price_general_store",
        "price_joja_mart",
        "price_traveling_cart_min",
    ]
    df["best_seed_price"] = df[price_cols].min(axis=1)
    return df

#goods
def load_artisan_goods() -> pd.DataFrame:
    raw = _load_raw("artisan_goods")
    rows = []

    for name, data in raw.items():
        if name == "null":
            continue

        row = {
            "name": name,
            "source": data.get("source", []),
            "buffs": data.get("buff(s)"),
            "buff_duration": data.get("buff_duration"),
            "equipment": data.get("equipment"),
            "processing_min": data.get("processing_min"),
            "bundle_items": data.get("bundles", {}).get("items", []),
            "quests_text": data.get("quests", {}).get("text"),
        }


        sell_field = data.get("sell_price", {})
        if isinstance(sell_field, dict):
            row["formula_multiplier"] = sell_field.get("multiplier")
            row["formula_base_string"] = sell_field.get("base")
            row["formula_bonus"] = sell_field.get("bonus")
            row["formula_raw_string"] = sell_field.get("raw")
            row["sell_flat_price"] = None
        else:
            row["formula_multiplier"] = None
            row["formula_base_string"] = None
            row["formula_bonus"] = None
            row["formula_raw_string"] = None
            row["sell_flat_price"] = sell_field


        health_field = data.get("health", {})
        if isinstance(health_field, dict):
            row["health_multiplier"] = health_field.get("multiplier")
            row["health_base_string"] = health_field.get("base")
            row["health_normal_flat"] = health_field.get("normal")
        else:
            row["health_multiplier"] = None
            row["health_base_string"] = None
            row["health_normal_flat"] = health_field


        sell_prices_block = data.get("sell_prices", {})
        for profession, inner_dict in sell_prices_block.items():
            prof_clean = _clean_col_name(profession)
            if isinstance(inner_dict, dict):
                for q, p in inner_dict.items():
                    row[f"sell_{prof_clean}_{q}"] = (
                        p.get("normal") if isinstance(p, dict) else p
                    )


        aged_block = data.get("aged_price") or {}
        

        norm_qual = aged_block.get("normal_quality", {})
        if isinstance(norm_qual, dict):
            price_val = norm_qual.get("price")
            if isinstance(price_val, dict):
                row["aged_normal_multiplier"] = price_val.get("multiplier")
            else:
                row["aged_normal_multiplier"] = price_val if price_val else None
        else:
            row["aged_normal_multiplier"] = norm_qual if norm_qual else None


        for quality in ["silver_quality_x_1_25", "gold_quality_x_1_5", "iridium_quality_x_2"]:
            raw_key = quality.replace("_quality_", "_quality(").replace("_x_", "_") + ")"
            quality_clean = quality.replace("_quality", "").replace("_x", "")
            
            q_block = aged_block.get(raw_key) or {}
            if isinstance(q_block, dict):
                price_val = q_block.get("price")

                if isinstance(price_val, dict):
                    row[f"aged_{quality_clean}_multiplier"] = price_val.get("multiplier")
                else:
                    row[f"aged_{quality_clean}_multiplier"] = price_val if price_val else None
                
                row[f"aged_{quality_clean}_days"] = q_block.get("aged_days")
                row[f"aged_{quality_clean}_total_days"] = q_block.get("total_aged_days")
            else:
                row[f"aged_{quality_clean}_multiplier"] = q_block if q_block else None
                row[f"aged_{quality_clean}_days"] = None
                row[f"aged_{quality_clean}_total_days"] = None

        reactions = data.get("villager_reactions", {})
        row["loved_by"] = reactions.get("love", [])
        row["liked_by"] = reactions.get("like", [])
        row["disliked_by"] = reactions.get("dislike", [])
        row["hated_by"] = reactions.get("hate", [])

        rows.append(row)

    return pd.DataFrame(rows)

#tools
def load_artisan_tools() -> pd.DataFrame:
    raw = _load_raw("artisan_tools")
    rows = []

    for name, data in raw.items():
        level_required = None
        for src in data.get("recipe_source", []):
            if src.get("type") == "level" and src.get("skill") == "Farming":
                level_required = src.get("level")

        row = {
            "name": name,
            "source": data.get("source"),
            "active_seasons": data.get(
                "season", ["Spring", "Summer", "Fall", "Winter"]
            ),
            "sell_price": data.get("sell_price", 0),
            "farming_level_required": level_required,
        }


        ingredients = data.get("ingredients", {})
        for ing_name, qty in ingredients.items():
            row[f"material_{_clean_col_name(ing_name)}"] = qty

        rows.append(row)

    df = pd.DataFrame(rows)

    material_cols = [c for c in df.columns if c.startswith("material_")]
    df[material_cols] = df[material_cols].fillna(0).astype(int)

    return df.sort_values(
        "farming_level_required", na_position="last"
    ).reset_index(drop=True)


if __name__ == "__main__":
    # 1. Load DataFrames into memory
    crops_df = load_crops()
    seeds_df = load_seeds()
    goods_df = load_artisan_goods()
    tools_df = load_artisan_tools()

    print(f"Crops Frame Layout:         {crops_df.shape[0]} rows x {crops_df.shape[1]} columns")
    print(f"Seeds Frame Layout:         {seeds_df.shape[0]} rows x {seeds_df.shape[1]} columns")
    print(f"Artisan Goods Layout:       {goods_df.shape[0]} rows x {goods_df.shape[1]} columns")
    print(f"Artisan Tools Layout:       {tools_df.shape[0]} rows x {tools_df.shape[1]} columns")