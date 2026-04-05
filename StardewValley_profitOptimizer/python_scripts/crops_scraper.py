from base_scraper import BaseStardewScraper
import re

class StardewCropScraper(BaseStardewScraper):

    def __init__(self, crop_name):
        self.crop_data = {}
        super().__init__(crop_name, self.crop_data)

        self.section_handlers = {
            "gifting": self.gift_info,
            "stages": self.growth_stages,
            "recipes": self.recipe_info
        }

    def scrape(self):
        self.fetch_page()
        self.scrape_infobox()
        self.scrape_allTables()
        self.scrape_text()
        return self.crop_data 

    def recipe_info(self, recipe_table):

        rows = recipe_table.find("tbody").find_all("tr", recursive = False)

        header_row = rows[0]
        header_cells = header_row.find_all("th")
        headers = [re.sub(r'\s*/\s*', '/', th.get_text(strip=True).replace('\xa0', ' ')) for th in header_cells]

        if "Recipes" not in self.crop_data:
            self.crop_data["Recipes"] = {}

        for row in rows[1:]:  #skip header
            cells = row.find_all("td", recursive = False)

            if not cells:
                continue

            recipe_data = {}
            recipe_name = None
            cell_idx = 0

            for header in headers:

                if cell_idx >= len(cells):
                    break

                cell = cells[cell_idx]
                cell_idx += 1

                if header == "Name":
                    name_tag = cell.find("a")
                    if name_tag:
                        recipe_name = name_tag.get_text(strip=True)
                    continue

                elif header == "Ingredients":
                    ingredients = []
                    for span in cell.find_all("span", class_="nametemplate"):
                        ingredients.append(span.get_text(strip=True))
                    recipe_data["Ingredients"] = ingredients
                    continue

                elif header == "Energy/Health":
                    images = cell.find_all("img")
                    texts = list(cell.stripped_strings)
                    
                    for i, img in enumerate(images):
                        alt = img.get("alt").replace(".png", "").strip()
                        if alt == "Energy" and i < len(texts):
                            recipe_data["Energy"] = int(texts[i])
                        elif alt == "Health" and i < len(texts):
                            recipe_data["Health"] = int(texts[i])
                    continue

                elif header == "Sell Price":
                    price_span = cell.select_one(".no-wrap")
                    if price_span:
                        price_text = price_span.get_text(strip=True).replace("g", "").strip()
                        try:
                            recipe_data["Sell Price"] = int(price_text)
                        except ValueError:
                            recipe_data["Sell Price"] = None
                    else:
                        recipe_data["Sell Price"] = None
                    continue

                else:
                    recipe_data[header] = cell.get_text(separator=" ", strip=True)

            if recipe_name:
                self.crop_data["Recipes"][recipe_name] = recipe_data

    def growth_stages(self, stage_table, notes): #could be in base_scraper but it's just being used for crops now
        rows = stage_table.find_all("tr")
        headers = [th.get_text(strip=True).lower() for th in rows[0].find_all("th")]
        text = notes.get_text(strip=True) if notes else None

        regrowth = False
        regrowth_index = None

        for idx, title in enumerate(headers):
            if "after-harvest" in title:
                regrowth = True
                regrowth_index = idx
                break

        if regrowth and len(rows) > 2:
            data_cells = rows[2].find_all("td")
            if regrowth_index is not None and regrowth_index < len(data_cells):
                regrowth_text = data_cells[regrowth_index].get_text(strip=True)
                match = re.search(r'\d+', regrowth_text)
                if match:
                    regrowth_days = int(match.group())
                else:
                    regrowth_days = None

                self.crop_data["Regrowth"] = {
                    "regrows": True,
                    "days": regrowth_days
                }
        else:
            self.crop_data["Regrowth"] = {
                "regrows": False,
                "days": None
            }

        if text:
            if "Regrowth" not in self.crop_data:
                self.crop_data["Regrowth"] = {}
            self.crop_data["Regrowth"]["growth notes"] = text


