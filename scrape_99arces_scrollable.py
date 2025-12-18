from selenium import webdriver
from selenium.webdriver.firefox.service import Service
from selenium.webdriver.common.by import By
import time, random, csv, json

options = webdriver.FirefoxOptions()
options.set_preference("dom.webdriver.enabled", False)
options.set_preference("useAutomationExtension", False)
options.set_preference(
    "general.useragent.override",
    "Mozilla/5.0 (X11; Linux x86_64; rv:122.0) Gecko/20100101 Firefox/122.0"
)

driver = webdriver.Firefox(
    service=Service("/usr/bin/geckodriver"),
    options=options
)

# MAGICBRICKS SEARCH URL
base_url = "https://www.magicbricks.com/property-for-sale/residential-real-estate?bedroom=1,2,3,4,5,%3E5&proptype=Multistorey-Apartment,Builder-Floor-Apartment,Penthouse,Studio-Apartment,Residential-House,Villa&cityName=Mumbai"

# CSV file
csv_file = "magicbricks_mumbai.csv"
f = open(csv_file, "w", newline='', encoding="utf-8")
writer = csv.writer(f)
writer.writerow(["page", "title", "link"])

# Loop through pages
for page in range(1, 50):

    final_url = f"{base_url}&page={page}"
    print("\nLoading:", final_url)

    driver.get(final_url)
    time.sleep(random.uniform(3, 6))

    # Scroll for lazy loading
    for _ in range(12):
        driver.execute_script("window.scrollBy(0, 1200);")
        time.sleep(random.uniform(0.8, 1.4))

    # Extract JSON scripts that contain the property data
    scripts = driver.find_elements(By.CSS_SELECTOR, "script[type='application/ld+json']")

    count = 0
    for s in scripts:
        try:
            data = json.loads(s.get_attribute("innerHTML"))

            # Ensure it is a property card
            if isinstance(data, dict) and "@type" in data and data["@type"] == "Apartment":

                title = data.get("name", "").strip()
                link = data.get("url", "").strip()

                if title and link:
                    writer.writerow([page, title, link])
                    count += 1

        except:
            pass

    print(f"Saved {count} properties on page {page}")

    # If no results, break
    if count == 0:
        print("No more data. Stopping.")
        break

f.close()
driver.quit()

print("\nCSV saved as:", csv_file)
