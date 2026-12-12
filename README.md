# Glow Mall

A cozy, girl-themed mall tycoon. Build cute shops, keep shoppers happy, run the
finances, work out at the Glow Studio and grow your mall empire across 5 cities.

**Everything is written in Python**: the game (pygame-ce), the economy simulation,
the web server (FastAPI), the art generator and the music generator. The browser
runs the Python game through WebAssembly (pygbag). The only HTML is the small
loader page that pygbag generates automatically.

## Run it

```bash
pip install -r requirements.txt
python build.py                                    # packages the game into build/web
python build.py --pages                            # static build into docs/ for GitHub Pages
python -m uvicorn server.server:app --port 8000    # serves it
```
Open http://localhost:8000 and tap/click once to start (browsers need a tap before sound can play).

Play from a phone on the same Wi-Fi: run with `--host 0.0.0.0` and open `http://<your-computer-ip>:8000`.
On localhost the server fetches and caches the pygame-web runtime for you; when hosted on a real domain the browser loads it straight from the pygame-web CDN.

Desktop test without a browser: `python main.py`.

### Host on the web
`docker build -t glowmall . && docker run -p 8000:8000 glowmall`, or deploy the Dockerfile to Render / Fly.io / Railway.
Any static host also works for `build/web` (you then lose the optional cloud-backup API).

## Features
- **16 trending stores**: Boba & Matcha, Sweet Bakery (bento cakes), Nail Studio (mismatched nails), Glow Skin, Parfum,
  Hair Salon, Coquette Boutique, Charms & Gold, Mystery Box (blind boxes), Bloom Florist, Paper & Pen (pen pals),
  Book Nook, Moon & Crystal, Cat Cafe, Photo Sticker Booth, Glow Studio.
- **Economy**: every shopper has a budget and taste; prices, stock, supplier quality, staff skill and mood, wait times,
  reviews, ratings, trends, seasons, events, weather and decor all change demand.
- **Finance**: live P&L, 7-day profit & loss report, charts, balance sheet, credit score, 3 loan offers with real
  amortisation, missed-payment penalties, savings with interest, weekly sales + income tax, weekly budget caps,
  capital spending tracked separately from costs.
- **Expansion**: 5 cities (Rosewood, Coral Bay, Sakura Heights, Lumiere City, Aurora Peaks) with different rent,
  taxes, crowds and tastes; second floors; store upgrades to level 3.
- **You**: dress-up (7 hairstyles, 6 tops, 4 bottoms, shoes, accessories, any colours, 5 skin tones), pets,
  energy + confidence stats, 4 Glow Studio workouts with animations.
- **Ambience**: day/night cycle, sunsets, stars, city skyline, rain and snow, seasonal petals/leaves, glowing signs at
  night, 3 lo-fi tracks (day, night, studio) + crowd and rain ambience, all composed in Python.
- **Devices**: detects phone / tablet / laptop and orientation, re-layouts live (bottom tabs + sheets on phones,
  side rail + side panel on laptops), pinch/drag on touch, mouse wheel + keyboard on desktop, auto battery-saver.
- **Saving**: autosave to browser storage every 15 s and when the tab is hidden, backup slot, versioned saves,
  offline earnings, copy/paste save codes, optional cloud backup IDs.
- Daily goals, 12 achievements, tutorial hints, photo mode with frames and filters.

Keyboard: Space pause · 1/2/3 speed · arrows pan · B mall · F finance · P photo · Esc close.

## Project layout
```
main.py            entry point
game/sim.py        economy + finance simulation (no graphics, fully testable)
game/data.py       stores, cities, trends, events, wardrobe...
game/world.py      mall rendering, lighting, weather, shoppers
game/app.py        device-aware layout, main loop, saving
game/panels.py     all screens
game/ui.py         touch-friendly UI toolkit with cached layers
game/platform_io.py browser bridge (storage, device, clipboard, downloads)
server/server.py   FastAPI server + cloud backups
tools/             art + music generators (Python)
tests/             pytest suite + balancing bot
```
Tests: `python -m pytest -q`.  Balance check: `python tests/bot.py 120`.

## iPhone note
Safari can clear a website's saved data after 7 days without a visit. Use **Share > Add to Home Screen**, and the
in-game **Copy save code** / **Cloud backup** buttons, to keep progress safe.
