from bs4 import BeautifulSoup
import requests
import time

class BaseStardewScraper:

    def __init__(self, name, data_dict=None):
        self.name = name
        self.page_title = name.replace(" ", "_")
        self.url = f"https://www.stardewvalleywiki.com/{name}"
        self.data = data_dict if data_dict is not None else {}
        self.soup = None
        self.section_handlers = {}

    def fetch_page(self):
        time.sleep(1)
        url = f"https://stardewvalleywiki.com/{self.page_title}"
        print(f"Fetching URL: {url}") 
        response = requests.get(self.url)
        if response.status_code != 200:
            raise Exception(f"Failed to load page: {response.status_code}")
        self.soup = BeautifulSoup(response.text, 'html.parser')

    @staticmethod #utils.py could be used instead
    def get_valueImage(td, index):
        backImage = td[index].find("div", {"class": "backimage"}).find("img") if td[index].find("div", {"class": "backimage"}) else None
        product_name = backImage["alt"].replace(".png", "") 
        foreImage = td[index].find("div", {"class": "foreimage"}).find("img") if td[index].find("div", {"class": "foreimage"}) else None
        level = foreImage["alt"].replace(" Quality Icon.png", "").lower() if foreImage else "normal"
                            
        value = td[index+1].get_text(strip=True).replace("g", "").strip()
        try:
            value = int(value)
        except ValueError:
            return None, None, None

        return product_name, level, value

    def scrape_allTables(self):
        all_tables = self.soup.find_all("table", {"class": "wikitable"})

        for table in all_tables:
            heading_tag = table.find_previous("h2")
            if not heading_tag:
                continue
            text_tag = heading_tag.find_next("p") # if only after h2
            heading_text = heading_tag.get_text(strip=True).lower()

            for keyword, handler in self.section_handlers.items(): #scalable to more sections
                if keyword in heading_text:
                    if keyword == "stages":
                        handler(table, text_tag)
                    else:
                        handler(table)
                    break
    
    def gift_info(self, gift_table):

        rows = gift_table.find_all("tr")
        title_row = rows[0].find("th").get_text(strip=True)

        if title_row == "Seeds, Starters, and Saplings" or title_row == "Artisan Goods":
            return

        if title_row not in self.data or not isinstance(self.data[title_row], dict):
            self.data[title_row] = {}

        for row in rows[1:]:
            cells = row.find_all("th")
            villager = row.find_all("td")
            if not cells:
                continue
            
            subtitle = None
            for cell in cells:

                subtitle = cell.get_text(strip=True)
                if subtitle not in self.data[title_row]:
                    self.data[title_row][subtitle] = []

            if villager and subtitle:
                for v in villager:
                    character_span = v.find_all("span")
                    for charac in character_span:
                        character_name = charac.get_text(strip=True) if charac else "Unknown"
                        if character_name not in self.data[title_row][subtitle]:
                            self.data[title_row][subtitle].append(character_name)

    def scrape_infobox(self):
        crop_table = self.soup.find("table", {"id": "infoboxtable"}) #just for the infobox on the side of the page

        for row in crop_table.find_all("tr"):
            title_row = row.find("td", {"id": "infoboxsection"})
            detail_row = row.find("td", {"id": "infoboxdetail"})
            nested_table = row.find("table") 

            if title_row and detail_row and not nested_table:
                title = title_row.get_text(strip=True) if title_row else None
                detail = detail_row.get_text(" ", strip=True) if detail_row else None
                
                if title and detail:
                    self.data[title] = detail

            #health and energy
            if nested_table and detail_row:
                sub_title=title_row.find_all("a")
                title = [a.get_text(strip=True) for a in sub_title if a.get_text(strip=True)] #get all titles from the <a> tags
                
                for t in title:
                    if t not in self.data:
                        self.data[t] = {}

                data = nested_table.find_all("tr") 
                for row in data:
                    tds = row.find_all("td")
                    for i in range(0, len(tds), 2):
                        if i + 1 >= len(tds):
                            continue

                        product_name, level, value = BaseStardewScraper.get_valueImage(tds, i)

                        if product_name not in self.data:
                            self.data[product_name]= {}
                        
                        self.data[product_name][level]=value

            #sells price and artisan goods sells price
            if nested_table and not detail_row:
                section= nested_table.find_all("tr")

                if len(section)>=3:
                    title_row = section[0].find("td", {"id": "infoboxsection"})
                    title = title_row.get_text(strip=True) if title_row else None

                    labels_row = section[1].find_all("td", {"id": "infoboxsection"}) #second label text is inside <a> tag
                    labels= [label.get_text(strip=True) for label in labels_row if label.get_text(strip=True)]

                    tables_row = section[2].find_all("table", {"class": "no-wrap"}) #all tables with the data

                    tables_per_label = len(tables_row) // len(labels) if labels else 0

                    if title and title not in self.data:
                        self.data[title] = {}

                    for idx, label in enumerate(labels):
                        if label not in self.data[title]:
                            self.data[title][label] = {}

                        start = idx * tables_per_label
                        end = (idx + 1) * tables_per_label

                        label_value_table = tables_row[start:end]

                        for i in label_value_table:
                            products = i.find_all("tr")
                            for product in products:
                                tds = product.find_all("td")
                                if len(tds) >= 2:

                                    product_name, level, value = BaseStardewScraper.get_valueImage(tds, 0)

                                    if product_name not in self.data[title][label]:
                                        self.data[title][label][product_name] = {}

                                    self.data[title][label][product_name][level] = value
    
    def scrape_text(self):
        '''
        Scrapes sections "bundles" and "quests": all the text information in it
        '''
        headers = self.soup.find_all("h2")

        for h2 in headers:
            span = h2.find("span", class_="mw-headline")
            if not span:
                continue
            section_title = span.get_text(strip=True)

            if section_title in ["Bundles", "Quests"]:
                if section_title not in self.data:
                    self.data[section_title] = {}

                markers = []
                next_node = h2.find_next_sibling()
                while next_node and next_node.name is None:
                    next_node = next_node.find_next_sibling()

                if next_node and next_node.name in ["p", "ul"]:
                    for hidden in next_node.select('span[style*="display: none"]'):
                            hidden.decompose()
                    # iterates over all <span> elements inside next_node that have an inline style containing display: none, and removes them from the HTML tree.
                    
                    #use separate subsections for text and items because of overwriting issues
                    if next_node.name == "p":
                        self.data[section_title]["text"] = next_node.get_text(" ", strip=True).replace(" .", ".")
                    elif next_node.name == "ul":
                        markers = [li.get_text(" ", strip=True).replace(" .", ".") for li in next_node.find_all("li")]
                        self.data[section_title]["items"] = markers