from selenium import webdriver
from selenium.webdriver.firefox.options import Options
from bs4 import BeautifulSoup
import time
import json
import csv
from tqdm import tqdm

def get_element(soup, elem_name, class_name):
    elem = soup.find(elem_name, class_=class_name)
    return elem.text.strip() if elem else None

def get_elements(soup, elem_name, class_name):
    return soup.find_all(elem_name, class_=class_name)

# Read URLs
url_list = []
with open("/home/bhagya/Desktop/Kushal Bellani/Private/Programming_AI_ML_Project/WebScraper/data/99acres_mumbai_properties.csv", newline="", encoding="utf-8") as file:
    reader = csv.reader(file)
    for row in reader:
        url = row[-1].strip()
        if url and url.startswith("http"):
            url_list.append(url)

# Set up Firefox options ONCE
options = Options()
options.add_argument("--width=1400")
options.add_argument("--height=900")
# options.add_argument("--headless")  # optional

data_list = []

# Use a SINGLE driver instance (optional but efficient)
# OR create/quit inside loop WITHOUT GeckoDriverManager
for idx in tqdm(range(len(url_list)), desc="Scraping"):
    url = url_list[idx]
    try:
        # Since geckodriver is in PATH, no Service() needed
        driver = webdriver.Firefox(options=options)
        driver.get(url)
        time.sleep(9)

        soup = BeautifulSoup(driver.page_source, "lxml")
        data_ = {}

        data_['project'] = get_element(soup, "h1", "ProjectInfo__imgBox1")
        data_['location'] = get_element(soup, "span", "ProjectInfo__imgBox1SubTxt")
        data_['developer'] = get_element(soup, "div", "section_header_bold spacer4")

        # Apartments
        apartments = []
        config_cards = get_elements(soup, "div", "configurationCards__cardContainer")
        for card in config_cards:
            bhk = card.find("span", class_="configurationCards__configBandLabel")
            area = card.find("div", class_="configurationCards__cardAreaHeading")
            price = card.find("span", class_="list_header_semiBold configurationCards__cardPriceHeading")
            apartments.append({
                "bhk": bhk.text.strip() if bhk else None,
                "carpet_area_sqft": area.text.strip() if area else None,
                "price_inr": price.text.strip() if price else None
            })
        data_['apartments'] = apartments

        # Nearby places
        nearby = {}
        place_cards = get_elements(soup, "div", "projInfo__nearByPlaceCard")
        if place_cards:
            for card in place_cards:
                name = card.find("div", class_="list_header_semiBold spacer2 ellipsis")
                dist = card.find("div", class_="caption_subdued_medium ellipsis")
                if name and dist:
                    nearby[name.text.strip()] = dist.text.strip()
        else:
            names = soup.find_all("div", class_="list_header_semiBold spacer2 ellipsis")
            dists = soup.find_all("div", class_="caption_subdued_medium ellipsis")
            for n, d in zip(names, dists):
                nearby[n.text.strip()] = d.text.strip()
        data_['nearby'] = nearby

        # Project details
        project_details = {}
        detail_labels = soup.find_all("div", class_="projectDetail__label")
        for label_div in detail_labels:
            label_elem = label_div.find("div", class_="caption_subdued_regular")
            value_elem = label_div.find("div", class_="list_header_semiBold")
            if label_elem and value_elem:
                key = label_elem.text.strip().rstrip(":")
                val = value_elem.text.strip()
                project_details[key] = val
        data_['project_detail'] = project_details

        # Amenities
        amenities = []
        amenity_container = soup.find("div", class_="projectAmenities__amenitiesContainer")
        if amenity_container:
            amenity_names = amenity_container.find_all("div", class_="projectAmenities__amenityName")
            amenities = [a.text.strip() for a in amenity_names]
        data_['amenities'] = amenities

        data_list.append(data_)

        # Save after each success (optional, for resilience)
        with open("/home/bhagya/Desktop/Kushal Bellani/Private/Programming_AI_ML_Project/WebScraper/result/mumbai_99acres_2.json", "w", encoding="utf-8") as f:
            json.dump(data_list, f, indent=2, ensure_ascii=False)

    except Exception as e:
        print(f"\n❌ Failed on {url}: {str(e)}")
        # Optionally log failed URLs to a file

    finally:
        try:
            driver.quit()
        except:
            pass

print("✅ Scraping completed.")