# bronze layer

from datetime import date
import json
import os # for creating new folder/directory
import requests # for python http requests
import sys # to stop script if error occurs

# import json for weather location
with open("locations.json", "r") as file:
  locations = json.load(file)

lats = ",".join(str(loc["lat"]) for loc in locations)
lons = ",".join(str(loc["lon"]) for loc in locations)

# call Open-Meteo for weather
url = (
    "https://api.open-meteo.com/v1/forecast"
    f"?latitude={lats}&longitude={lons}"
    "&hourly=cloud_cover,cloud_cover_low,cloud_cover_mid,cloud_cover_high,visibility,relative_humidity_2m,wind_speed_10m"
    "&timezone=America/Los_Angeles"
    "&forecast_days=7"
)


try:
    response = requests.get(url, timeout=10)
    response.raise_for_status()  # raise HTTPError
    weather_data = response.json()
except requests.exceptions.RequestException as e:
    print(f"Network or API error: {e}")
    sys.exit(1)
except json.JSONDecodeError as e:
    print(f"Failed to parse JSON response: {e}")
    sys.exit(1)
    
# site_id connected to location
weather_payload = []
for loc, weather in zip(locations, weather_data): # zip pairs two items together 
  weather["site_id"] = loc["site_id"]
  weather_payload.append(weather)

# save data to a new json
today = date.today().isoformat()
os.makedirs("data/raw/weather", exist_ok=True)
output_path = f"data/raw/weather/weather_{today}.json"

with open(output_path, "w") as f:
  json.dump(weather_payload, f, indent=2)

print(
    f"Success! Saved {len(weather_payload)} locations to {output_path}"
)