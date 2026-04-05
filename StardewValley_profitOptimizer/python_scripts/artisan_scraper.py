from base_scraper import BaseStardewScraper

class ArtisanGoodScraper(BaseStardewScraper):
    def __init__(self, artisan_name):
        self.artisan_data = {}
        super().__init__(artisan_name, self.artisan_data)
        self.section_handlers = {
            "gifting": self.gift_info, #jellies and pickles each one have a gift table - get separet under same section and separate later
            "aged values": self.aged_table
        }

    def scrape(self):
        self.fetch_page() #base
        if self.page_title.lower() == "jellies_and_pickles":
            self.scrape_jellies_pickles()
        else:
            self.scrape_infobox() #base
        self.scrape_allTables() #base
        self.scrape_text() #base
        return self.artisan_data

    def aged_table(self, age_table):
        rows = age_table.find_all("tr")
        headers = [th.get_text(strip=True).lower() for th in rows[0].find_all("th")]
        td_cells = rows[1].find_all("td", recursive=False)
        
        if "aged price" not in self.artisan_data:
            self.artisan_data["Aged Price"] = {}

        for header, td in zip(headers, td_cells):
            quality = header  # 'normal', 'silver', etc.
            self.artisan_data["Aged Price"][quality] = {}

            price_table = td.find("table")
            if price_table:
                price_td = price_table.find_all("td")
                if len(price_td) >= 2:
                    price = price_td[1].get_text(strip=True)
                    self.artisan_data["Aged Price"][quality]["price"] = price

 
            italic = td.find("i")
            if italic:
                lines = italic.get_text(separator="\n").split("\n")
                for line in lines:
                    if "aged" in line.lower():
                        self.artisan_data["Aged Price"][quality]["aged"] = line.split(":")[1].strip()
                    elif "total" in line.lower():
                        self.artisan_data["Aged Price"][quality]["total"] = line.split(":")[1].strip()

    def scrape_jellies_pickles(self):
        table = self.soup.find("span", id="Products")
        if not table:
            return
        
        product_table = table.find_next("table")
        headers = [th.get_text(strip=True) for th in product_table.find_all("th")]

        for row in product_table.find_all("tr")[1:]:
            cells = row.find_all("td")
            if len(cells) < len(headers):
                continue
            
            row_data = {}
            for i, header in enumerate(headers):
                row_data[header] = cells[i].get_text(strip=True)
            
            name = row_data.get("Name", "").lower()
            if "pickle" in name:
                self.data["Pickles"] = {"Product": row_data}
            elif "jelly" in name:
                self.data["Jelly"] = {"Product": row_data}

    def gift_info(self, gift_table):
        if self.page_title.lower() != "jellies_and_pickles":
            super().gift_info(gift_table)
            return

        rows = gift_table.find_all("tr")
        if not rows:
            return

        #title_row = rows[0].find("th").get_text(strip=True)
        
        h2 = gift_table.find_previous("h2")
        h2_text = h2.get_text(strip=True).lower() if h2 else ""

        if "jelly" in h2_text:
            section = "Jelly"
        elif "pickle" in h2_text:
            section = "Pickles"
        else:
            return  
        
        self.data.setdefault(section, {})
        self.data[section].setdefault("Villager Reactions", {})

        reactions = self.data[section]["Villager Reactions"]

        for row in rows[1:]:
            cells = row.find_all("th")
            villagers = row.find_all("td")
            if not cells:
                continue

            subtitle = cells[0].get_text(strip=True)
            if subtitle not in reactions:
                reactions[subtitle] = []

            if villagers:
                for v in villagers:
                    spans = v.find_all("span")
                    for s in spans:
                        name = s.get_text(strip=True)
                        if name not in reactions[subtitle]:
                            reactions[subtitle].append(name)

class ArtisanToolScraper(BaseStardewScraper):
    def __init__(self, tool_name):
        self.tool_data = {}
        super().__init__(tool_name, self.tool_data)

    def scrape(self):
        self.fetch_page() 
        self.scrape_infobox() 
        return self.tool_data


