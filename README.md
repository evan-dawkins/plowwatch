# PlowWatch

A live map of winter road conditions for Boone, McHenry, DeKalb, Kane, DuPage and Cook counties in Illinois. It's made for checking the drive to work before sunrise, mostly on a phone.

**Live site:** https://evan-dawkins.github.io/plowwatch/

PlowWatch is an independent site. It isn't run by IDOT (the Illinois Department of Transportation) or the State of Illinois. For official notices, use IDOT's [Getting Around Illinois](https://www.gettingaroundillinois.com/) map.

## What it does

- **Highway conditions.** State highways are colored by IDOT's winter road reports: Clear, Partly covered, Mostly covered or Covered. Roads IDOT hasn't rated show as gray dashes ("No report"). Worse roads also draw thicker lines, so the levels differ by more than color.
- **Check my drive.** Enter where you're starting and where you're going. PlowWatch finds up to three driving routes and gives the miles of each condition along each one. It names the worst road (for example, "Mostly covered on IL-47, 12.1 mi") and counts unreported miles separately, never as clear.
- **Chicago city plows.** The City of Chicago's plow trucks appear live, gliding along the streets between GPS updates, each with a short trail. Only trucks that reported in the last 5 minutes are shown. The suburbs, the counties and IDOT don't publish plow locations.
- **Weather alerts.** National Weather Service alerts for the six counties appear at the top of the map.
- **Falling snow or rain.** When the nearest airport weather station (O'Hare, DuPage, Aurora or Rockford) reports snow, rain or freezing rain, light snowflakes or raindrops drift across the map. It's off when nothing is falling, and the cloud button turns it off.
- **Road list.** The same conditions as text, by county, for screen readers and anyone who'd rather read than look at colors.
- **Local streets.** Zoom in on a town to see its streets from OpenStreetMap. They stay gray because villages don't publish plow reports. In Chicago, streets the city plowed in the last 12 hours turn green.
- **Search.** Type a highway name (I-90, IL-47) to jump to it, or press Search to find a town or address.

Highway reports and weather alerts refresh every 2 minutes and plows every 30 seconds, only while the page is open and visible. Light and dark themes are included (dark by default). Location is used only if you allow it, to show a blue dot. It's never saved or sent anywhere.

## Where the data comes from

| Data | Source | Notes |
|---|---|---|
| Highway conditions | IDOT winter road reports (ArcGIS feature service) | IDOT rates each "maintenance area" as a whole and doesn't publish when each rating changed, so PlowWatch shows when it last checked. |
| Weather alerts | National Weather Service (`api.weather.gov`) | Filtered to the six counties. |
| Falling snow or rain | National Weather Service station observations | The latest report from the nearest of four airport stations. Ignored if it's more than 90 minutes old. |
| Chicago plows and plowed streets | City of Chicago plow tracker ([Chicago Shovels](https://www.chicago.gov/city/en/depts/streets/supp_info/chicagoshovels.html)) | Only truck number, time, speed and heading are requested. |
| Driving routes | OSRM public demo server | |
| Address search | OpenStreetMap Nominatim | Runs only when you press Enter or Search, as its usage policy requires. |
| Local streets | OpenStreetMap (Overpass API) | Loaded at zoom 14 and closer. |
| Base map | US Census Bureau TIGER/Line 2023 (public domain) | Highways, county and town outlines, and the Lake Michigan shoreline, built into the page. |

If a feed can't be reached, PlowWatch says so and keeps showing the last report with its time. It never fills in data of its own.

## How it's built

PlowWatch is one file, `index.html`, with no build step for the app itself. It uses [Leaflet](https://leafletjs.com/) 1.9.4 from a CDN (with a second CDN as backup), Plus Jakarta Sans for text, and Newsreader for the name only.

The base map is drawn from US Census data instead of map tiles, so the plain map works without a tile service:

- `tools/build_map.py` downloads the Census shapefiles, trims them to the six counties, cuts the counties back at the Lake Michigan shore and smooths the outlines. It writes `data/map.json`.
- `tools/build.py` copies `data/map.json` into `index.html` as a JSON block between the `MAP-DATA` markers.
- The GitHub Action in `.github/workflows/map.yml` runs both and commits the result. It runs automatically when either tool or the workflow changes. To run it by hand: **Actions** tab → **Build base map** → **Run workflow**. (census.gov can't be reached from everywhere, which is why this runs in an Action.)

The "Street map" option uses OpenStreetMap tiles.

## Running it locally

Open `index.html` in Chrome, or serve the folder:

```sh
python3 -m http.server 8000
```

Then go to http://localhost:8000.

## Tests

```sh
node tests/test_conditions.js    # IDOT's condition strings map to the right colors
node tests/test_weather.js       # NWS observations map to snow, rain, freezing rain or nothing
python3 tests/test_build_map.py  # the map builder trims counties at the shore and keeps all six
```

## Accessibility

PlowWatch aims for WCAG 2.1 AA:

- A skip link.
- Keyboard access to every control.
- Focus that moves into and back out of dialogs.
- Announced drive results and weather alerts.
- At least 3:1 contrast for road lines and 4.5:1 for text.
- 44-pixel touch targets.
- Layouts that work at 200% zoom.
- Support for reduced motion: no falling snow, and no gliding or animated zooms.

Road conditions are also available as text in the road list.

## Use this as a guide

Conditions change fast. Check IDOT, the Illinois Tollway and your village for official notices before you drive.
