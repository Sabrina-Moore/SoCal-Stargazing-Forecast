# bronze layer 

from datetime import date, datetime, timedelta
import json
import os
import ephem # PyEphem library for moon phase


# LA reference as center point for locations
observer = ephem.Observer() # object that stores lat lon and elevation
observer.lat = "34.0522"
observer.lon = "-118.2437"
observer.elevation = 89

moon = ephem.Moon()
sun = ephem.Sun()

results = []
start_date = date.today()

for i in range(7): # 7 locations
  target_date = start_date + timedelta(days=i)
  observer.date = f"{target_date.isoformat()} 04:00:00"  # UTC is 8 hours ahead of PST 
  moon.compute(observer)

  # Moon illumination (0-100%)
  illumination = round(moon.phase, 2)

  # Moonrise/mmoonset in UTC ISO strings (may be None if it doesn't rise/set that day)
  try:
    moonrise = observer.next_rising(moon).datetime().isoformat()
  except (ephem.AlwaysUpError, ephem.NeverUpError):
    moonrise = None
  try:
    moonset = observer.next_setting(moon).datetime().isoformat()
  except (ephem.AlwaysUpError, ephem.NeverUpError):
    moonset = None

  results.append({
      "date": target_date.isoformat(),
      "moon_illumination_pct": illumination,
      "moonrise_utc": moonrise,
      "moonset_utc": moonset,
  })

os.makedirs("data/raw/weather", exist_ok=True)
out_path = f"data/raw/weather/moon_{start_date.isoformat()}.json"
with open(out_path, "w") as f:
  json.dump(results, f, indent=2)

print(f"Saved 7 days of moon data to {out_path}")