from selenium import webdriver
from selenium.webdriver.firefox.service import Service
from selenium.webdriver.firefox.options import Options
from webdriver_manager.firefox import GeckoDriverManager
from bs4 import BeautifulSoup
from bs4.element import Tag
import time
import re
from tqdm import tqdm
import csv
import json

options = Options()
options.add_argument("--width=1400")
options.add_argument("--height=900")

url_list = list()
with open("/home/bhagya/Desktop/Kushal Bellani/Private/Programming_AI_ML_Project/WebScraper/data/magicbricks_mumbai.csv", newline="", encoding="utf-8") as file:
    reader = csv.reader(file)

    for row in reader:
        url = row[-1].strip()

        if url and url.startswith("http"):
            url_list.append(url)

url_list = url_list[1103:]

data_list = list()


for url in tqdm(url_list):
    try:
        driver = webdriver.Firefox(
            options=options
        )
        driver.get(url)
        time.sleep(9)

        html = driver.page_source
        soup = BeautifulSoup(html, 'lxml')

        data_ = dict()

        details = soup.find_all("div", class_="mb-ldp__dtls")
        more_details = soup.find_all("div", class_="mb-ldp__more-dtl")
        landmarks = soup.find_all("div", class_="mb-ldp__landmarks")
        amenities = soup.find_all("div", class_="mb-ldp__amenities")

        # Details
        details_ = dict()
        for d in details:
            d_ = d.find_all("li", class_="mb-ldp__dtls__body__list--item")

            for d__ in d_:
                label_elem = d__.find("div", class_="mb-ldp__dtls__body__list--label")
                value_elem = d__.find("div", class_="mb-ldp__dtls__body__list--value")

                if not label_elem or not value_elem:
                    continue  # Skip if either is missing

                label = label_elem.text.strip()
                value = value_elem

                if "Carpet Area" == label:
                    v_ = value.find("div", class_="mb-ldp__dtls__body__list")
                    area = v_.contents[0].strip() if v_ and v_.contents else "N/A"

                    unit_elem = value.find("div", "mb-ldp__dtls__body__list--size")
                    unit = unit_elem.text.strip() if unit_elem else "N/A"

                    value = f"{area} sqft; {unit}"
                else:
                    value = value.text.strip()

                details_[label] = value

        data_['details'] = details_

        # More details
        more_details_ = dict()
        for d in more_details:
            d_ = d.find_all("li", class_="mb-ldp__more-dtl__list--item")

            for d__ in d_:
                label = d__.find("div", class_="mb-ldp__more-dtl__list--label")
                value = d__.find("div", class_="mb-ldp__more-dtl__list--value")

                label = label.text.strip()

                if "Furnishing" == label:
                    value = value.contents[0]
                else:
                    value = value.text.strip()

                more_details_[label] = value

        data_['more_details'] = more_details_

        # Landmarks
        landmarks_ = list()
        for l in landmarks:
            l_ = l.find_all("div", class_="factoids__card__body__item")

            for l__ in l_:
                landmarks_.append(l__.text.strip())

        data_['landmarks'] = landmarks_

        # Amenities
        amenities_ = list()
        for a in amenities:
            a_ = a.find_all("li", "mb-ldp__amenities__list--item")

            for a__ in a_:
                amenities_.append(a__.text.strip())

        data_['amenities'] = amenities_

        data_list.append(data_)

        with open("/home/bhagya/Desktop/Kushal Bellani/Private/Programming_AI_ML_Project/WebScraper/result/mumbai_magicbricks_2.json", "w", encoding="utf-8") as f:
            json.dump(data_list, f, indent=2, ensure_ascii=False)
    
    except Exception as e:
        print(f"FAILED on {url}: {e}")
    finally:
        try:
            driver.quit()
        except:
            pass

print("Scraping completed...")