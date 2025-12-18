from selenium import webdriver
from selenium.webdriver.firefox.service import Service
from selenium.webdriver.firefox.options import Options
from webdriver_manager.firefox import GeckoDriverManager
from bs4 import BeautifulSoup
import time
import re

import json
import csv
from tqdm import tqdm

def get_element(elem_name, class_name):
    elem = soup.find(elem_name, class_=class_name)
    elem = elem.text.strip() if elem else None

    return elem

def get_elements(elem_name, class_name):
    return soup.find_all(elem_name, class_=class_name)

url_list = list()
data_list = list()

with open("/home/bhagya/Desktop/Kushal Bellani/Private/Programming_AI_ML_Project/WebScraper/data/99acres_mumbai_properties.csv", newline="", encoding="utf-8") as file:
    reader = csv.reader(file)

    for row in reader:
        url_list.append(row[-1])

for idx in tqdm(range(0, len(url_list))):
    url = url_list[idx]

    options = Options()
    options.add_argument("--width=1400")
    options.add_argument("--height=900")

    driver = webdriver.Firefox(
        service=Service(GeckoDriverManager().install()),
        options=options
    )

    try:
        driver.get(url)
        time.sleep(9)

        html = driver.page_source
        soup = BeautifulSoup(html, "lxml")
        data_ = dict()

        data_['project'] = get_element("h1", "ProjectInfo__imgBox1")
        data_['location'] = get_element("span", "ProjectInfo__imgBox1SubTxt")
        data_['developer'] = get_element("div", "section_header_bold spacer4")

        # <======================================================>
        config_cards = get_elements("div", "configurationCards__cardContainer")
        apartments = list()

        for card in config_cards:
            bhk = get_element("span", class_name="configurationCards__configBandLabel")
            area = get_element("div", class_name="configurationCards__cardAreaHeading")
            price = get_element("span", class_name="list_header_semiBold configurationCards__cardPriceHeading")

            apartments.append({
                "bhk": bhk, "carpet_area_sqft": area, "price_inr": price
            })

        data_['apartments'] = apartments

        # <======================================================>
        config_cards = get_elements("div", class_name="projInfo__nearByPlaceCard")
        nearby_places = dict()

        if config_cards:
            for card in config_cards:
                name = get_element("div", class_name="list_header_semiBold spacer2 ellipsis")
                dist = get_element("div", class_name="caption_subdued_medium ellipsis")

                nearby_places[name] = dist
        else:
            names = get_elements("div", class_name="list_header_semiBold spacer2 ellipsis")
            dists = get_elements("div", class_name="caption_subdued_medium ellipsis")

            for n, d in zip(names, dists):
                nearby_places[n.text.strip()] = d.text.strip()

        data_['nearby'] = nearby_places

        # <======================================================>
        config_cards = get_elements("div", class_name="projectDetail__label")
        project_details = dict()

        for card in config_cards:
            label = card.find("div", class_="caption_subdued_regular")
            value = card.find("div", class_="list_header_semiBold")

            if label and value:
                project_details[label.text.strip().rstrip(":")] = value.text.strip()

        if not project_details:
            table_rows = soup.select("table tr")
            for tr in table_rows:
                tds = tr.find_all("td")

                if len(tds) == 2:
                    label = tds[0].get_text(strip=True).rstrip(":")
                    value = tds[1].get_text(strip=True)

                    project_details[label] = value

        data_['project_detail'] = project_details

        # <==========================================================>
        config_cards = get_elements("div", "projectAmenities__amenitiesContainer")
        facilities = list()

        if config_cards:
            for card in config_cards[0].find_all("div", class_="projectAmenities__amenityName"):
                facilities.append(card.text.strip())
        else:
            top_fac = soup.find(string="Top Facilities")
            if top_fac:
                parent = top_fac.find_parent().find_next("div")

                if parent:
                    text = parent.get_text()
                    known = ["swimming pool", "gymnasium", "terrace garden", "children's play area"]
                    for k in known:
                        if k in text.lower():
                            facilities.append(k.title())

        data_['amenities'] = facilities

        data_list.append(data_)

    except Exception as e:
        print(f"{url}: {e}")

    finally:
        driver.quit()

        with open("/home/bhagya/Desktop/Kushal Bellani/Private/Programming_AI_ML_Project/WebScraper/result/mumbai_99arces.json", "w", encoding="utf-8") as f:
            json.dump(data_list, f, indent=2, ensure_ascii=False)