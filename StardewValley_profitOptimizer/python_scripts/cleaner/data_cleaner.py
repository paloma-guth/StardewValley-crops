import json
import os
import re
from typing import List, Dict, Any

class DataCleaner:
    def __init__ (self, data):
        self.data = data

    def parse_duration(self, duration_str: str) -> int:
        minutes = seconds = 0
        m = re.search(r'(\d+)m', duration_str)
        s = re.search(r'(\d+)s', duration_str)
        print("Minutes", m, "second", s)
        if m:
            minutes = int(m.group(1))
        if s:
            seconds = int(s.group(1))
        return minutes + (seconds / 100)


    # Delete keys - entire "rows"
    def delete_keys(self, keys: List[str]): 
        for crop_name, crop_info in self.data.items(): 
            for key in keys:
                if key in crop_info:
                    del crop_info[key]

    def convert_int(self, keys: List[str]):
        for crop_name, crop_info in self.data.items():
            for key in keys:
                if key in crop_info:
                    val = crop_info[key]
                    if isinstance(val, str):
                        # If it's clearly not numeric
                        if "not sold" in val.lower() or "n/a" in val.lower():
                            crop_info[key] = None
                            continue

                        # Handle ranges like "120-1,000"
                        if "-" in val:
                            nums = re.findall(r'\d+', val.replace(",", ""))
                            if len(nums) == 2:
                                crop_info[key] = (int(nums[0]), int(nums[1]))
                                continue

                        # Handle multiple values like "80, 100, 200"
                        if "," in val:
                            nums = re.findall(r'\d+', val.replace(",", " "))
                            crop_info[key] = [int(n) for n in nums]
                            continue

                        # Otherwise just a single number
                        match = re.search(r'\d+', val.replace(",", ""))
                        if match:
                            crop_info[key] = int(match.group())



    # Season list - sometimes more than one season
    def season_list(self):
        for crop_name, crop_info in self.data.items():
            season_val = crop_info.get("Season", None)

            if not season_val:
                continue

            if season_val.lower() == "all":
                crop_info["Season"] = ["Spring", "Summer", "Fall", "Winter"]
            else:
                season_list = re.split(r'[•,]', season_val)
                season_list = [s.strip().capitalize() for s in season_list if s.strip()]

                order = {"Spring": 0, "Summer": 1, "Fall": 2, "Winter": 3} #game order
                crop_info["Season"] = sorted(season_list, key=lambda s: order.get(s, 99))

    # Recipe ingredients dict {blueberry: 1, banana: 2}
    def recipe_standard(self):
        for crop_name, crop_info in self.data.items(): 
            recipes = crop_info.get("Recipes", {})
            for recipe_name, recipe_info in recipes.items():
                recipe_info.pop("Image", None)
                recipe_info.pop("Description", None)

                sources = []
                if "Recipe Source(s)" in recipe_info: #for artisan tools is in the upper levels
                    source_txt = recipe_info["Recipe Source(s)"]

                    mail_match = re.match(r'^(.*?)\s*\(Mail\s*-\s*(\d+)\+?\s*\)', source_txt)
                    if mail_match:
                        sources.append({ #would use less memory like this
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
                    
                    recipe_info["Recipe Source(s)"] = sources
            
                if "Ingredients" in recipe_info: #for artisan tools is in the upper levels
                    ingredients = recipe_info["Ingredients"]
                    standardized_ingredients = {}
                    for ingredient in ingredients:
                        paren_match = re.match(r'^(\w+)\((\d+)\)$', ingredient)
                        if paren_match:
                            item_name = paren_match.group(1)
                            quantity = int(paren_match.group(2))
                            standardized_ingredients[item_name] = quantity
                    recipe_info["Ingredients"] = standardized_ingredients

                buffs = recipe_info.get("Buff(s)", None) #artisan good upper levels
                if not buffs or buffs.lower() in ["n/a", "na", ""]:
                    recipe_info["Buff(s)"] = None
                else:
                    buff_list = []
                    for match in re.finditer(r'([A-Za-z\s]+)\s*\(\+?(-?\d+)\)', buffs):
                        buff_type = match.group(1).strip().lower()
                        value = int(match.group(2))
                        buff_list.append({"type": buff_type, "value": value})
                    recipe_info["Buff(s)"] = buff_list if buff_list else None
                
                buff_dur = recipe_info.get("Buff Duration", None) #artisan goods upper levels
                if not buff_dur or buff_dur.lower() in ["n/a", "na", ""]:
                    recipe_info["Buff Duration"] = None
                else:
                    duration_list = []
                    for match in re.finditer(r'(\d+m\s*\d*s?)\s*\((.*?)\)?', buff_dur):
                        dur_str = match.group(1).strip()
                        buff_name = match.group(2).strip().lower() if match.group(2) else None
                        duration_list.append({
                            "buff": buff_name,
                            "duration": self.parse_duration(dur_str)
                        })
                    recipe_info["Buff Duration"] = duration_list if duration_list else None
                
                time_val = recipe_info.get("Time", None)
                if time_val:
                    if "Ready the next morning" in time_val:
                        recipe_info["Time"] = 24*60 

                print(recipe_info)  
                            
        """
        "Aged Price": {
        "normal quality": {
            "price": "300g"
        },
        "silver quality(x 1.25)": {
            "price": "375g",
            "aged": "7 Days"
        },
        "gold quality(x 1.5)": {
            "price": "450g",
            "aged": "7 Days",
            "total": "14 Days"
        },
        "iridium quality(x 2)": {
            "price": "600g",
            "aged": "14 Days",
            "total": "28 Days"
        }
        """
        #if seasons = All in put all the seasons in the list
        

    # Quests and Bundles - NLP to get useful info - future