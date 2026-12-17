# PlowWatch

A live map of winter highway conditions across Boone, McHenry, DeKalb, Kane, DuPage and Cook counties, with a "Check My Drive" route checker.

Open `index.html` in Chrome.

## Where the data comes from

- **Road conditions:** Illinois Department of Transportation (IDOT) winter road reports, live.
- **Weather alerts:** National Weather Service, live.
- **Base map:** real highway lines, county and town outlines and the Lake Michigan shoreline from the US Census Bureau (TIGER/Line, public domain), saved in `data/map.json`.

`data/map.json` is built by a GitHub Action (`.github/workflows/map.yml`), because census.gov can't be reached from everywhere. To rebuild it: Actions tab → "Build base map" → Run workflow.

Official IDOT, Illinois Tollway and village notices always come first.
