from selenium import webdriver
from selenium.webdriver.firefox.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time, random, csv

options = webdriver.FirefoxOptions()
# options.add_argument("--headless")   # Try headless only if no block
options.set_preference("dom.webdriver.enabled", False)
options.set_preference("useAutomationExtension", False)
options.set_preference("general.useragent.override",
                       "Mozilla/5.0 (X11; Ubuntu; Linux x86_64; rv:122.0) Gecko/20100101 Firefox/122.0")

service = Service("/usr/bin/geckodriver")
driver = webdriver.Firefox(service=service, options=options)

csv_file = "99acres_ahmedabad_properties.csv"
csv_file = f"data/{csv_file}"
open(csv_file, "w").write("page,title,link\n")

for index_page in range(2, 86):

    url = f"https://www.99acres.com/property-in-ahmedabad-ffid-page-{index_page}"
    print("Loading:", url)

    driver.get(url)
    time.sleep(random.uniform(3, 6))  # human-like waiting

    # Scroll slowly (avoids bot detection)
    for _ in range(8):
        driver.execute_script("window.scrollBy(0, 800);")
        time.sleep(random.uniform(0.4, 1.1))

    try:
        cards = WebDriverWait(driver, 15).until(
            EC.presence_of_all_elements_located(
                (By.CSS_SELECTOR, "a.ellipsis")
            )
        )

        print("Found:", len(cards), "cards")

        with open(csv_file, "a") as f:
            for c in cards:
                title = c.text.strip()
                link = c.get_attribute("href")
                f.write(f"{index_page},{title},{link}\n")

    except:
        print("No cards or blocked on page", index_page)
        break

driver.quit()
