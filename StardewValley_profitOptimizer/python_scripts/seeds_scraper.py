from base_scraper import BaseStardewScraper
import re

class StardewSeedScraper(BaseStardewScraper):

    def __init__(self, seed_name):
        self.seed_data = {}
        super().__init__(seed_name, self.seed_data)
        self.section_handlers = {
                "gifting": self.gift_info
            }

    def scrape(self):
        self.fetch_page()
        self.scrape_infobox()
        self.scrape_description()
        self.scrape_allTables()
        return self.seed_data
    
    def scrape_infobox(self):
        seed_table = self.soup.find("table", {"id": "infoboxtable"})

        subtitle = None

        for row in seed_table.find_all("tr"):
            title_row = row.find("td", {"id": "infoboxsection"})
            detail_row = row.find("td", {"id": "infoboxdetail"})

            if title_row and not detail_row:
                subtitle = title_row.get_text(strip=True) if title_row.get_text(strip=True) == "Purchase Prices" else None #clean later on
                self.seed_data[subtitle] = {}

            if title_row and detail_row:
                title = title_row.get_text(strip=True).replace(":", "")

                for elem in detail_row.find_all(['span', 'img']):
                    if elem.name == "span" and "display: none" in elem.get("style", ""):
                        elem.decompose()
                    elif elem.name == "img":
                        elem.decompose()

                detail = detail_row.get_text(" ", strip=True)

                match = re.findall(r'\d{1,3}(?:,\d{3})*', detail)
                if match:
                    if len(match) == 1:
                        detail = match[0]
                    else:
                        detail = f"{match[0]}-{match[1]}"
                if not match:
                    detail = detail.strip()
                    if detail.lower() in ["not sold", "unknown", "n/a"]:
                        detail = detail.title() # e.g. "Not Sold", "Unknown", "N/A"

                if title and detail and subtitle:
                    self.seed_data[subtitle][title] = detail
                elif title and detail:
                    self.seed_data[title] = detail

    def scrape_description(self):
        description_parts = []

        infobox = self.soup.find("div", {"id": "infoboxborder"})

        for sibling in infobox.find_next_siblings():
            if sibling.name == "h2" or sibling.name == "div":
                break
            if sibling.name in ["p", "ul"]:
                text = sibling.get_text(" ", strip=True)
                if text:
                    description_parts.append(text)

        description = " ".join(description_parts).strip()
        self.seed_data["Description"] = re.sub(r'\s+', ' ', description)