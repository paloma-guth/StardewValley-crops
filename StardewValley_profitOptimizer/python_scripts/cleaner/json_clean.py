import json
import os
import re
from typing import List, Dict, Any, Union


class DataCleaner:
    def __init__(self, data: Dict[str, Any]):
        self.data = data

    @staticmethod
    def parse_duration(duration_str: str) -> int:
        '''For buff duration, processing time'''
        duration_str = duration_str.lower()
        
        day_match = re.findall(r'(\d+)\s*(d|day|days)', duration_str)
        if day_match:
            days = max(int(match[0]) for match in day_match) #Mention in data - max
            return days * 24 * 60

        hour_match = re.findall(r'(\d+)\s*(h|hour|hours)', duration_str)
        if hour_match:
            hours = int(hour_match[0][0])
            return hours * 60

        minute_match = re.findall(r'(\d+)\s*m', duration_str)
        minutes = int(minute_match[0]) if minute_match else 0

        second_match = re.findall(r'(\d+)\s*s', duration_str)
        seconds = int(second_match[0]) if second_match else 0

        return int(minutes + (seconds / 60))
    
    @staticmethod
    def _to_snake_case(key):
        if not isinstance(key, str):
            return key
        
        key = re.sub(r'[\s\-\.]+', '_', key)

        key = re.sub(r'([a-z0-9])([A-Z])', r'\1_\2', key)

        key = key.lower().strip('_')

        key = re.sub(r'_+', '_', key)
        return key


    @staticmethod
    def to_int(val: str) -> Union[int, List[int], tuple, dict, None]:
        if not val or not isinstance(val, str):
            return val
        
        val = val.strip()
        low = val.lower()

        # invalid price strings -> return 0
        if re.search(r'cannot be sold|not sold|not sellable|n/a', low):
            return 0
        
        match = re.search(r'data-sort-value="?(\d+)"?', val)
        if match:
            return int(match.group(1))
        
        # More flexible formula detection: captures multiplier, base, optional bonus
        # capture multiplier and the rest of the base expression (greedy), then
        # strip any trailing parenthetical notes like "(includes ...)".
        match_formula = re.search(r'(\d+(?:\.\d+)?)\s*[×x*]\s*(.+?)(?:\s*\+\s*(\d+))?$', val, flags=re.IGNORECASE)
        if match_formula:
            multiplier = float(match_formula.group(1))
            base_raw = match_formula.group(2).strip()
            bonus = int(match_formula.group(3)) if match_formula.group(3) else 0

            # If the base contains trailing multipliers like ') × 1.25', multiply them in
            trailing_nums = re.findall(r'[×x*]\s*(\d+(?:\.\d+)?)', base_raw)
            for tn in trailing_nums:
                multiplier *= float(tn)

            # Remove trailing '× number' occurrences to isolate base text
            base_text = re.sub(r'\s*[×x*]\s*\d+(?:\.\d+)?\s*$', '', base_raw).strip()

            # If the base_text still has a leading inner multiplier like '3 × Base', absorb it
            inner_lead = re.match(r'^(\d+(?:\.\d+)?)\s*[×x*]\s*(.+)$', base_text)
            if inner_lead:
                multiplier *= float(inner_lead.group(1))
                base_text = inner_lead.group(2).strip()

            # Strip wrapping parentheses and normalize spaces
            base_text = re.sub(r'^\(+|\)+$', '', base_text).strip()
            base_text = re.sub(r'\s+', ' ', base_text)

            return {
                "multiplier": multiplier,
                "base": base_text,
                "bonus": bonus,
                "raw": val
            }
        
        if "-" in val:
            nums = re.findall(r'\d+', val.replace(",", ""))
            if len(nums) == 2:
                return int(nums[0]), int(nums[1])
        
        if "," in val:
            nums = re.findall(r'\d+', val.replace(",", " "))
            return [int(n) for n in nums]

        # Fallback: return the first integer found (e.g. "7 days", "21 Farming XP")
        num_match = re.search(r'\d+', val.replace(",", ""))
        if num_match:
            return int(num_match.group())

        return None

    @staticmethod
    def clean_buffs(buff_str: str) -> Union[List[Dict[str, Any]], None]:
        if not buff_str or buff_str.lower() in ["n/a", "na", ""]:
            return None
        buffs = []
        for match in re.finditer(r'([A-Za-z\s]+)\s*\(\+?(-?\d+)\)', buff_str):
            buffs.append({
                "type": match.group(1).strip().lower(),
                "value": int(match.group(2))
            })
        return buffs or None

    # Cleaning
    
    def delete_keys(self, keys: List[str]) -> None:
        for name, info in self.data.items():
            for key in keys:
                info.pop(key, None)

    def convert_int(self, keys: List[str]) -> None:
        for name, info in self.data.items():
            for key in keys:
                if key in info:
                    info[key] = self.to_int(info[key])

    
    def keys_to_snake_case_inplace(self):
        from collections import deque
        queue = deque([self.data])
        
        while queue:
            current = queue.popleft()
            
            if isinstance(current, dict):
                keys = list(current.keys())
                for key in keys:
                    value = current[key]
                    snake_key = self._to_snake_case(key)
                    
                    if snake_key != key:
                        current[snake_key] = value
                        del current[key]
                    
                    if isinstance(value, (dict, list)):
                        queue.append(value)
            
            elif isinstance(current, list):
                for item in current:
                    if isinstance(item, (dict, list)):
                        queue.append(item)

    # these are formatted as a bundle of some sorts
    def flatten_jellies_and_pickles(self):
        key = "Jellies and Pickles" if "Jellies and Pickles" in self.data else "jellies_and_pickles"
        if key in self.data:
            jp_data = self.data.pop(key)
            for subname in ["Pickles", "Jelly", "pickles", "jelly"]:
                if subname in jp_data:
                    product = jp_data[subname].get("Product", {}) if "Product" in jp_data[subname] else jp_data[subname].get("product", {})
                    reactions = jp_data[subname].get("Villager Reactions", {}) if "Villager Reactions" in jp_data[subname] else jp_data[subname].get("villager_reactions", {})
                    item_key = subname.lower()
                    self.data[item_key] = {**product, "villager_reactions": reactions}
                    self._cleanup_artisan_good_item(self.data[item_key])

    def _cleanup_artisan_good_item(self, item: Dict[str, Any]) -> None:
        for key in ["image", "name", "description"]:
            item.pop(key, None)

        if "ingredients" in item and isinstance(item["ingredients"], str):
            item["ingredients"] = self._parse_ingredients(item["ingredients"])

        if "sell_price" in item:
            item["sell_price"] = self.to_int(item["sell_price"])

        if "processing_time" in item and isinstance(item["processing_time"], str):
            item["processing_time"] = self.parse_duration(item["processing_time"])

        energy_key = "energy_/_health"
        if energy_key in item and isinstance(item[energy_key], str):
            energy_health = self._parse_energy_health(item[energy_key])
            item.pop(energy_key, None)
            item.update(energy_health)

    def _parse_energy_health(self, value: str) -> Dict[str, Any]: #for pickles and jelly
        formulas = {}
        pattern = r'(\d+(?:\.\d+)?)\s*[×x*]\s*([A-Za-z ]*?)\s*(Energy|Health)\b'
        for match in re.finditer(pattern, value, flags=re.IGNORECASE):
            multiplier = float(match.group(1))
            prefix = match.group(2).strip()
            target = match.group(3).lower()
            base_name = (f"{prefix} {match.group(3)}".strip())
            formulas[target] = {
                "multiplier": multiplier,
                "base": base_name,
                "raw": match.group(0).strip()
            }
        return formulas

    def normalize_processing_min(self):
        from collections import deque
        queue = deque([self.data])
        while queue:
            current = queue.popleft()
            if isinstance(current, dict):
                if "processing_min" in current and isinstance(current["processing_min"], float):
                    current["processing_min"] = int(current["processing_min"])
                for val in current.values():
                    if isinstance(val, (dict, list)):
                        queue.append(val)
            elif isinstance(current, list):
                for item in current:
                    if isinstance(item, (dict, list)):
                        queue.append(item)

    def convert_nested(self, file_name: str) -> None:
        for name, info in self.data.items():

            # Seeds
            if file_name == "seeds":
                info.pop("null", None)

                shops = info.get("Purchase Prices", {})
                for shop, price in shops.items():
                    shops[shop] = self.to_int(price)

            # Crops
            if file_name == "crops":
                for key in ["Energy", "Health"]:
                    if key in info and isinstance(info[key], str) and info[key].lower() == "inedible":
                        info[key] = None

            # Goods
            if file_name == "goods":
                # Processing Time
                if "Processing Time" in info:
                    info["Processing Time"] = self.parse_duration(info["Processing Time"])

                # Sell Price(s)
                if "Sell Price" in info:
                    info["Sell Price"] = self._parse_price_structure(info["Sell Price"])
                if "Sell Prices" in info:
                    info["Sell Prices"] = self._parse_price_structure(info["Sell Prices"])

                # Source
                if "Source" in info:
                    val = info["Source"]
                    info["Source"] = [part.strip() for part in val.split("\u2022") if part.strip()]

                # Ingredients
                if "Ingredients" in info:
                    info["Ingredients"] = self._parse_ingredients(info["Ingredients"])

                # Buffs
                info["Buff(s)"] = self.clean_buffs(info.get("Buff(s)"))
                info["Buff Duration"] = self._parse_buff_durations(info.get("Buff Duration"))

                # Aged Price
                aged_prices = info.get("Aged Price", {})
                for quality, details in aged_prices.items():
                    # Price
                    if "price" in details:
                        details["price"] = self._parse_price_structure(details["price"])

                    # Aged days
                    aged_str = details.get("aged")
                    if aged_str:
                        details["aged_days"] = self.to_int(aged_str)
                        details.pop("aged", None)

                    # Total days
                    total_str = details.get("total")
                    if total_str:
                        details["total_aged_days"] = self.to_int(total_str)
                        details.pop("total", None)

            # Tools 
            if file_name == "tools":
                if "Sell Price" in info:
                        match = re.search(r'\d+', str(info["Sell Price"]))
                        info["Sell Price"] = int(match.group()) if match else 0

                if "Ingredients" in info:
                    print("Raw:", info["Ingredients"])
                    info["Ingredients"] = self._parse_ingredients(info["Ingredients"])

                if "Recipe Source" in info:
                    info["Recipe Source"] = self._parse_recipe_sources(info["Recipe Source"])


    def season_list(self) -> None:
        season_order = {"Spring": 0, "Summer": 1, "Fall": 2, "Winter": 3}
        for _, crop_info in self.data.items():
            season_val = crop_info.get("Season")
            if not season_val:
                continue
            if season_val.lower() == "all":
                crop_info["Season"] = list(season_order.keys())
            else:
                seasons = re.split(r'[•,]', season_val)
                seasons = [s.strip().capitalize() for s in seasons if s.strip()]
                crop_info["Season"] = sorted(seasons, key=lambda s: season_order.get(s, 99))

    def recipe_standard(self) -> None: 
        """Standardize recipe fields: sources, ingredients, buffs, durations, time."""
        for crop, crop_info in self.data.items(): #the _ can also be used so it shows that variable wont be use (keep in mind)
            recipes = crop_info.get("Recipes", {})
            for name, recipe_info in recipes.items():
                recipe_info.pop("Image", None)
                recipe_info.pop("Description", None)
                # Recipe sources
                if "Recipe Source(s)" in recipe_info:
                    recipe_info["Recipe Source(s)"] = self._parse_recipe_sources(recipe_info["Recipe Source(s)"])

                # Ingredients
                ingredients = recipe_info.get("Ingredients") or recipe_info.get("Ingredient")
                if ingredients is not None:
                    print("Raw Ingredients:", ingredients)
                    recipe_info["Ingredients"] = self._parse_ingredients(ingredients)
                    if "Ingredient" in recipe_info and "Ingredient" != "Ingredients":
                        recipe_info.pop("Ingredient")

                # Sell price
                if "Sell Price" in recipe_info:
                    if recipe_info["Sell Price"] is None:
                        recipe_info["Sell Price"] = 0
                    else:
                        recipe_info["Sell Price"] = self.to_int(recipe_info["Sell Price"])
                if "Sell price" in recipe_info:
                    if recipe_info["Sell price"] is None:
                        recipe_info["Sell price"] = 0
                    else:
                        recipe_info["Sell price"] = self.to_int(recipe_info["Sell price"])

                # Buffs
                recipe_info["Buff(s)"] = self.clean_buffs(recipe_info.get("Buff(s)"))
                # Buff durations
                recipe_info["Buff Duration"] = self._parse_buff_durations(recipe_info.get("Buff Duration"))
                # Time
                if "Time" in recipe_info and "Ready the next morning" in recipe_info["Time"]:
                    recipe_info["Time"] = 24 * 60

    def _parse_recipe_sources(self, source_txt: str) -> List[Dict[str, Any]]:
        sources = []

        mail_match = re.match(r'^(.*?)\s*\(Mail\s*-\s*(\d+)\+?\s*\)', source_txt)
        if mail_match:
            sources.append({
                "type": "mail", 
                "villager": mail_match.group(1).strip(),
                "hearts": int(mail_match.group(2))
            })

        level_match = re.match(r'^(.*?)\s*(?:\(?Level\s*[-]?\s*(\d+)\+?\)?)$', source_txt)
        if level_match:
            sources.append({
                "type": "level", 
                "skill": level_match.group(1).strip(), 
                "level": int(level_match.group(2))
            })
        
        tv_match = re.match(r'^(The Queen of Sauce)\s+(\d+)\s+(\w+),\s+Year\s+(\d+)', source_txt)
        if tv_match:
            sources.append({
                "type": "tv", 
                "source": tv_match.group(1), 
                "day": int(tv_match.group(2)),
                "season": tv_match.group(3).lower(),
                "year": int(tv_match.group(4))
            })

        shop_match = re.search(r'(Stardrop Saloon).*?data-sort-value="(\d+)"', source_txt)
        if shop_match:
            sources.append({
                "type": "shop",
                "shop": shop_match.group(1),
                "price": int(shop_match.group(2))
            })
        else:
            shop_match2 = re.match(r'^(.*?)\s+(\d+)g$', source_txt)
            if shop_match2:
                sources.append({
                    "type": "shop", 
                    "shop": shop_match2.group(1).strip(), 
                    "price": int(shop_match2.group(2))
                })
        
        return sources

    def _parse_price_structure(self, price_val: Any) -> Any:
        """Recursively parse price structures, converting formula strings to dicts.

        Leaves non-string leaves untouched. Strings are passed to `to_int` which
        will return either an int or a formula dict.
        """
        if isinstance(price_val, str):
            return self.to_int(price_val)
        if isinstance(price_val, list):
            return [self._parse_price_structure(p) for p in price_val]
        if isinstance(price_val, dict):
            for k, v in list(price_val.items()):
                price_val[k] = self._parse_price_structure(v)
            return price_val
        return price_val
    
    def _parse_ingredients(self, ingredients) -> Dict[str, int]: 
        result = {}
    
        if isinstance(ingredients, str):
            # Parse string like "Slime (50) Hardwood (20) Gold Bar (1)"
            matches = re.findall(r'([^()]+?)\((\d+)\)', ingredients)
            for item_name, quantity in matches:
                result[item_name.strip()] = result.get(item_name.strip(), 0) + int(quantity)
        
        elif isinstance(ingredients, list):
            # Handle list format
            for ingredient_string in ingredients:
                matches = re.findall(r'([^()]+?)\((\d+)\)', ingredient_string)
                for item_name, quantity in matches:
                    result[item_name.strip()] = result.get(item_name.strip(), 0) + int(quantity)
        
        return result


    def _parse_buff_durations(self, buff_dur: str) -> Union[List[Dict[str, Any]], None]:
        if not buff_dur or buff_dur.lower() in ["n/a", "na", ""]:
            return None
        durations = []
        for match in re.finditer(r'(\d+m\s*\d*s?)\s*\((.*?)\)?', buff_dur):
            dur_str = match.group(1).strip()
            buff_name = match.group(2).strip().lower() if match.group(2) else None
            durations.append({
                "buff": buff_name,
                "duration": self.parse_duration(dur_str)
            })
        return durations or None
    
    #to lower standard and snake

    def rename_fields(self):
        """Rename specific snake_case fields to desired output names."""
        mapping = {
            'processing_time': 'processing_min',
            'growth_time': 'growth_day'
        }
        from collections import deque
        queue = deque([self.data])
        while queue:
            current = queue.popleft()
            if isinstance(current, dict):
                for key in list(current.keys()):
                    val = current[key]
                    if key in mapping:
                        new_key = mapping[key]
                        current[new_key] = val
                        del current[key]
                        key = new_key
                    if isinstance(val, (dict, list)):
                        queue.append(val)
            elif isinstance(current, list):
                for item in current:
                    if isinstance(item, (dict, list)):
                        queue.append(item)

    def run_all(self, name: str) -> Dict[str, Any]:
        if name == "crops":
            self.convert_int(["XP", "Growth Time"]) 
            self.convert_nested(name)
            self.season_list()
            self.recipe_standard()
            self.keys_to_snake_case_inplace()
            self.rename_fields()
            return self.data
        if name == "seeds":
            self.delete_keys(["null"])
            self.convert_int(["Growth Time", "Sell Price"]) 
            self.convert_nested(name)
            self.season_list()
            self.keys_to_snake_case_inplace()
            self.rename_fields()
            return self.data
        if name == "tools":
            self.convert_nested(name)
            self.season_list()
            self.keys_to_snake_case_inplace()
            self.rename_fields()
            return self.data
        if name == "goods":
            self.convert_nested(name)
            self.season_list()
            self.keys_to_snake_case_inplace()
            self.flatten_jellies_and_pickles()
            self.rename_fields()
            self.normalize_processing_min()
            return self.data
    
        
