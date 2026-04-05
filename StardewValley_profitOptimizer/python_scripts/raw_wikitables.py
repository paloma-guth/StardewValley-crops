import requests
from bs4 import BeautifulSoup
import csv
import os

def extract_table(th, td, title):
    print(title)
    crops_save = []
    if th and td:
        season = th.get_text(strip=True)
        crops = td.find_all("a")

        for crop in crops:
            crop_name = crop.get_text(strip=True)
            if crop_name:
                crops_save.append({"season": season, "crop": crop_name} if title != "Artisan" else {"equipment": season, "product": crop_name})
    return crops_save

def save_to_csv(title, crops_data):
    print(title)
    filename = f"data/raw/{title}_and_seasons.csv" if title != "Artisan" else f"data/raw/{title}_goods.csv"
    os.makedirs(os.path.dirname(filename), exist_ok=True)

    with open(filename, "w", newline='', encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=["season", "crop"] if title != "Artisan" else ["equipment", "product"])
        writer.writeheader()
        for crop in crops_data:
            writer.writerow(crop)

def page_source(crop_tables):
    for table in crop_tables:
        rows = table.find_all("tr")
        if not rows:
            continue

        title_full = rows[0].get_text(strip=True)
        title = title_full.split(",")[0].split()[0]
        crops_save = []

        for row in rows[1:]:
            th = row.find("th")
            td = row.find("td")
            if th and td:
                crops_save.extend(extract_table(th, td, title))

        if crops_save:
            save_to_csv(title, crops_save)

if __name__ == "__main__":
    
    links = ["https://www.stardewvalleywiki.com/Coffee_Beans",
             "https://www.stardewvalleywiki.com/Artisan_Goods"]

    for page in links:
        url = page
        response = requests.get(url)
        if response.status_code != 200:
            raise Exception(f"Failed to load page: {response.status_code}")

        soup = BeautifulSoup(response.text, 'html.parser')

        crop_tables = soup.find_all("table", {"class": "wikitable", "id": "navbox"})

        page_source(crop_tables)