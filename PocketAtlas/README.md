# Pocket Atlas – Country Facts

A Tkinter desktop app for exploring the world's countries, using live data from the
[REST Countries API](https://restcountries.com). It's drawn in a pixel-art style, with a
pixel globe and a little explorer who tells you facts.
CodeLab II – Data Driven Application (Country Facts brief).

## Setup

1. Install Python 3.9 or newer (Tkinter comes with the python.org installer).
2. `pip install -r requirements.txt` (only **requests** and **Pillow**)
3. Get a **free REST Countries API key**: sign up at <https://restcountries.com/sign-up> (no
   credit card), then copy the key from your dashboard.
4. `python main.py`. The first time, the app asks for the key and can save it in a local
   `.env` file. You can also copy `.env.example` to `.env` and paste the key there, or change
   it later with *File → Change API Key*.

**`.env` is in `.gitignore`. Don't submit it or share it, because it holds your key.**
The app uses REST Countries **v5** (`https://api.restcountries.com/countries/v5`). The old
v3.1 address has been shut down. The demo key `rc_live_demo` only returns sample data,
so the app asks for a real key instead.

Run the automated tests from this folder with `python -m unittest discover -s tests -v`.
They use a fake REST Countries session, so no internet or key is needed. The 7 window tests
open the real app and are skipped if there is no screen.

## Features

The brief asks you to search for a country, show its details and handle errors. That's
**Search** and the **Country dossier** below. **Compare**, **Saved**, **Recently viewed** and
**Day / Night** go a little beyond it.

### Search ("Where in the world?")
- Type a name in the box at the top or on the Search page, then press **Enter**. Accents and
  capitals don't matter (*cote d'ivoire* finds Côte d'Ivoire), and a 3-letter code works too
  (*JPN*).
- An exact name opens the country straight away. If several countries match (*guin*), you get
  a list to choose from, with flags.
- **Browse** a region (Africa, Americas, Asia, Europe, Oceania) or press **↻ Random**.
- **Errors** appear inside the page, not as pop-ups, and the explorer looks confused:
  - No match: *No country called "Atlantis"*, plus spelling suggestions (*Germny → Germany*).
  - Empty or invalid input is caught before anything is sent.
  - No internet, too many requests, or the service is down: a friendly message and a
    **Try again** button.
  - A missing or rejected API key: an **Enter API key** button and a link to get a free one.

### Country dossier
- The **globe turns** to the country and pins its capital.
- The pixelated flag, the common and official names, region and codes.
- Four fact tiles: **capital**, **people**, **area** and **money**. Big numbers come with an
  easy-read version (83,240,525 → *≈ 83.2 million*).
- Languages, time zone, which side people drive on, calling code, **people per km²** and
  internet domain.
- **Neighbours** are clickable chips that take you to that country.
- Buttons: **★ Save**, **⇄ Compare**, **Open map** (Google Maps) and **↻ Random**.
- The explorer's facts are **calculated from the real data**: density against the world
  average, population rank, borders, driving on the left, many time zones, and so on.
  Click him for the next fact.

### Compare two countries
Pick any two countries to see them side by side. Bars show population, area and people per
km², the globe pins both, and the explorer sums up the difference (*"Almost the same size –
but Japan fits in about 42.6 million more people!"*).

### Saved and Recently viewed
- **Saved** lists your saved countries, newest first. You can filter them by region, open
  one, or remove one (it asks first). It also shows how many regions you've explored, and
  the globe pins every saved country.
- The last 5 countries you opened appear as flag chips under the header.
- Everything is stored in `data/atlas.json`. If that file gets damaged, a backup is kept
  rather than lost.

### Day / Night
**AUTO** follows the computer's clock: Day from 06:00 to 17:59 and Night from 18:00 to
05:59 (`datetime.datetime.now().hour`). **DAY** and **NIGHT** fix the mode. By day there's a
pixel sky with drifting clouds and a sun. At night there are twinkling stars, a moon and
darker colours.

**Keyboard:** Ctrl+F search · Ctrl+1 Search · Ctrl+2 Compare · Ctrl+3 Saved · Ctrl+R random ·
Ctrl+S save · Alt+Left back · F1 help · Tab moves between buttons, and Enter or Space
presses them.

## How it is built

```
PocketAtlas/
├── main.py                  # Loads the fonts and starts the app
├── pocket_atlas/
│   ├── config.py            # Settings and the API key (.env)
│   ├── api_client.py        # CountryClient (requests), flag cache, custom exceptions
│   ├── models.py            # Country, Currency – safe parsing of the JSON
│   ├── search.py            # CountryIndex – matching, suggestions, regions, ranks
│   ├── facts.py             # The explorer's facts and the compare bars        (no GUI)
│   ├── formatting.py        # 83240525 -> "≈ 83.2 million" and friends          (no GUI)
│   ├── validation.py        # Checks the search text
│   ├── storage.py           # AtlasStore – saved, recent and theme in JSON
│   ├── daynight.py          # Auto / Day / Night from the clock
│   ├── globe.py             # Orthographic projection and the pixel globe     (no GUI)
│   ├── land_mask.py         # A 2-degree map of land and sea (built in, no download)
│   ├── pixel_art.py         # The explorer, icons, logo, clouds as text pictures
│   ├── background.py        # Worker threads + a queue checked with after()
│   ├── fonts.py             # Loads the bundled fonts for this app only
│   └── ui/
│       ├── app.py           # Main window, header, page switching, all the logic
│       ├── stage.py         # Scenery and the two raised cards
│       ├── globe_card.py    # GlobeView, Explorer, Bubble
│       ├── theme.py         # Day and Night palettes and fonts
│       ├── widgets.py       # PixelButton, Chip, Tile, FlowFrame, ScrollList
│       ├── base_page.py     # Parent class of every page
│       └── home_page.py · country_page.py · compare_page.py · saved_page.py
├── assets/fonts/            # Pixelify Sans and Silkscreen (SIL Open Font License)
└── tests/                   # 61 tests (54 logic tests + 7 window tests)
```

- **Object-oriented design:** each page inherits from `BasePage`. All the rules (searching,
  facts, globe maths, saving) are separate classes and functions with no GUI code, so they
  can be unit-tested.
- **Few API calls:** the free plan has a monthly allowance and at most 100 countries per
  request. So the list of every country is downloaded once, in 3 pages and only with the
  fields it needs, and kept on disk for a week (`data/country_index.json`). That list
  powers matching, suggestions, browsing, random picks and neighbour names. Full details are
  fetched once per country and then cached, and flags are cached on disk.
- **The key stays private:** it is sent only to the API, as an `Authorization: Bearer`
  header, never to the flag picture server. It's read from `.env` or the environment, never
  written into the code.
- **No freezing:** every request, and the decoding and resizing of each flag, runs on a
  worker thread. The window only receives finished results, at most 25 ms of work at a
  time, and answers that arrive too late are ignored. Tk fonts and pictures are created once
  and kept, then freed on the main thread when the window closes. If one were cleaned up
  on a worker thread, Tkinter could freeze or crash.
- **No lag:** everything is plain Canvas rectangles, not big images. The globe is about
  740 squares that change colour as it turns (about 2 ms per frame). The scenery is only
  redrawn when the window is resized or the theme changes.
- **Pixel globe:** for every square, an inverse orthographic projection finds the latitude
  and longitude it shows, and `land_mask` says whether that spot is land or sea.

## Attribution

- Country data and flag pictures: [REST Countries](https://restcountries.com) v5 API.
- Land map: built once from the GLOBE 1 km elevation data via the
  [global-land-mask](https://github.com/toddkarin/global-land-mask) project. Only the small
  finished table is included in `land_mask.py`.
- Fonts: [Pixelify Sans](https://github.com/eifetx/Pixelify-Sans) and
  [Silkscreen](https://github.com/googlefonts/silkscreen), used under the SIL Open Font
  License 1.1 (see `assets/fonts`).
