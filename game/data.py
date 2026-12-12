"""Static game data for Glow Mall."""

# product = (name, base_price, unit_cost)
STORE_TYPES = {
    'boba':       dict(name='Boba & Matcha Bar', cat='food', build=6000, upkeep=40, appeal=1.10, color=(124, 179, 66),
                       products=[('Brown Sugar Boba', 7, 2.2), ('Iced Matcha Latte', 8, 2.6), ('Strawberry Milk Tea', 7, 2.3)],
                       desc='Sips, pearls and pastel cups. A crowd magnet all day.'),
    'bakery':     dict(name='Sweet Bakery', cat='food', build=7000, upkeep=45, appeal=1.05, color=(244, 143, 177),
                       products=[('Cupcake', 5, 1.4), ('Bento Cake', 28, 9.0), ('Croissant', 6, 1.8)],
                       desc='Cupcakes and Instagram-ready bento cakes.'),
    'nails':      dict(name='Nail Studio', cat='beauty', build=9000, upkeep=55, appeal=1.00, color=(236, 64, 122),
                       products=[('Gel Manicure', 38, 9), ('Mismatched Nail Art', 52, 13), ('Press-on Set', 18, 5)],
                       desc='Glitchy-glam nail art and mix-and-match sets.'),
    'skincare':   dict(name='Glow Skin Bar', cat='beauty', build=10000, upkeep=55, appeal=1.00, color=(128, 203, 196),
                       products=[('Sheet Mask Pack', 14, 3.5), ('Glass-Skin Serum', 34, 9), ('Lip Glaze', 16, 4)],
                       desc='Serums, masks and the glass-skin routine.'),
    'perfume':    dict(name='Parfum', cat='beauty', build=14000, upkeep=70, appeal=0.95, color=(106, 27, 154),
                       products=[('Mini Perfume', 32, 9), ('Signature Scent', 85, 26), ('Body Mist', 22, 6)],
                       desc='Find your signature scent. Pricey, high margin.'),
    'salon':      dict(name='Hair Salon', cat='beauty', build=12000, upkeep=65, appeal=0.95, color=(216, 67, 21),
                       products=[('Blowout', 45, 10), ('Color & Gloss', 95, 24), ('Claw Clips', 12, 3)],
                       desc='Glossy blowouts and bold colors. Unlocks hairstyles.'),
    'boutique':   dict(name='Coquette Boutique', cat='fashion', build=12000, upkeep=60, appeal=1.05, color=(231, 84, 128),
                       products=[('Bow Blouse', 38, 13), ('Ballet Flats', 55, 19), ('Mini Skirt', 32, 10)],
                       desc='Bows, lace and ballet-core. Unlocks outfits.'),
    'charms':     dict(name='Charms & Gold', cat='fashion', build=15000, upkeep=70, appeal=0.95, color=(201, 162, 39),
                       products=[('Charm Bracelet', 28, 8), ('Gold Cuff', 64, 20), ('Statement Brooch', 36, 10)],
                       desc='Charm stacking and maximalist gold.'),
    'blindbox':   dict(name='Mystery Box Shop', cat='hobby', build=8000, upkeep=45, appeal=1.15, color=(126, 87, 194),
                       products=[('Mystery Plush', 16, 5), ('Secret Figure', 14, 4), ('Bag Charm', 12, 3)],
                       desc='Collectible blind boxes. Hugely viral when trending.'),
    'florist':    dict(name='Bloom Florist', cat='hobby', build=7000, upkeep=40, appeal=0.95, color=(102, 187, 106),
                       products=[('Mini Bouquet', 18, 6), ('Potted Plant', 24, 8), ('Dried Flowers', 15, 4.5)],
                       desc='Bouquets and plants. Big on special days.'),
    'stationery': dict(name='Paper & Pen', cat='hobby', build=6500, upkeep=35, appeal=0.95, color=(38, 166, 154),
                       products=[('Pen Pal Kit', 14, 4), ('Sticker Sheets', 6, 1.5), ('Planner', 22, 7)],
                       desc='Pen pals, stickers and journals are back.'),
    'books':      dict(name='Book Nook', cat='hobby', build=8000, upkeep=40, appeal=0.95, color=(93, 64, 55),
                       products=[('Romantasy Novel', 18, 8), ('Poetry Book', 15, 6), ('Cozy Bookmark', 5, 1)],
                       desc='BookTok favorites and a reading nook.'),
    'crystals':   dict(name='Moon & Crystal', cat='hobby', build=9000, upkeep=45, appeal=0.95, color=(49, 27, 146),
                       products=[('Rose Quartz', 16, 4.5), ('Birth Chart Reading', 30, 6), ('Moon Candle', 22, 6)],
                       desc='Crystals, candles and star signs.'),
    'catcafe':    dict(name='Cat Cafe', cat='food', build=16000, upkeep=80, appeal=1.20, color=(255, 138, 101),
                       products=[('Cat Cafe Hour', 18, 4), ('Latte Art', 7, 2), ('Kitty Cookie', 5, 1.5)],
                       desc='Cuddle cats with a latte. Lets you adopt pets.'),
    'photobooth': dict(name='Photo Sticker Booth', cat='hobby', build=11000, upkeep=50, appeal=1.10, color=(255, 64, 129),
                       products=[('Sticker Strip', 10, 2), ('Glitter Frame Pack', 16, 4), ('Bestie Album', 28, 8)],
                       desc='Y2K photo stickers with your besties.'),
    'studio':     dict(name='Glow Studio', cat='fitness', build=18000, upkeep=90, appeal=1.00, color=(171, 71, 188),
                       products=[('Pilates Class', 28, 6), ('Yoga Flow', 22, 5), ('Dance Cardio', 20, 5)],
                       desc='Pilates, yoga and dance. Free workouts for you.'),
}
CATEGORIES = {'food': 'Food & Drink', 'beauty': 'Beauty', 'fashion': 'Fashion', 'hobby': 'Hobbies & Gifts', 'fitness': 'Fitness'}

SUPPLIERS = [  # name, cost multiplier, quality
    ('Budget Wholesale', 0.80, 0.82),
    ('Standard Supply', 1.00, 1.00),
    ('Boutique Artisan', 1.30, 1.20),
]

CITIES = [
    dict(key='rosewood', name='Rosewood', blurb='A sweet starter town with a cozy main street.', rent=1.0, tax=0.06, traffic=1.0, wealth=1.0,
         lots=4, unlock_nw=0, unlock_cost=0, theme='pastel', tastes={'boba': 1.25, 'bakery': 1.2, 'florist': 1.1, 'stationery': 1.1}, weather='mild'),
    dict(key='coralbay', name='Coral Bay', blurb='Beach town, sunny days, iced drinks and glowing skin.', rent=1.35, tax=0.07, traffic=1.4, wealth=1.15,
         lots=5, unlock_nw=120000, unlock_cost=35000, theme='pastel', tastes={'boba': 1.3, 'skincare': 1.3, 'nails': 1.2, 'photobooth': 1.1}, weather='sunny'),
    dict(key='sakura', name='Sakura Heights', blurb='Kawaii capital: blind boxes, stickers and cat cafes.', rent=1.7, tax=0.08, traffic=1.85, wealth=1.3,
         lots=5, unlock_nw=380000, unlock_cost=110000, theme='pastel', tastes={'blindbox': 1.45, 'photobooth': 1.35, 'stationery': 1.3, 'catcafe': 1.3}, weather='mild'),
    dict(key='lumiere', name='Lumiere City', blurb='Big-city glamour. Perfume, gold and salons.', rent=2.3, tax=0.09, traffic=2.5, wealth=1.8,
         lots=6, unlock_nw=1100000, unlock_cost=320000, theme='glam', tastes={'perfume': 1.4, 'charms': 1.35, 'salon': 1.3, 'boutique': 1.3}, weather='rainy'),
    dict(key='aurora', name='Aurora Peaks', blurb='Snowy mountain village. Books, crystals and warm bakes.', rent=1.9, tax=0.075, traffic=2.1, wealth=1.5,
         lots=6, unlock_nw=2600000, unlock_cost=700000, theme='cafe', tastes={'books': 1.4, 'crystals': 1.4, 'bakery': 1.3, 'catcafe': 1.3, 'studio': 1.2}, weather='snowy'),
]
LOT_RENT_BASE = 85          # per day per lot before city multiplier
UPPER_FLOOR_COST = 15000    # per city, multiplied by rent multiplier
UTILITIES_PER_STORE = 18

THEMES = {
    'pastel': dict(name='Pastel Dream', cost=2500, desc='Soft pinks, bows and candy stripes.'),
    'glam':   dict(name='Glow-Up Glam', cost=4000, desc='Marble, pearl and gold accents.'),
    'cafe':   dict(name='Cozy Cafe', cost=3000, desc='Warm wood, cream walls and flowers.'),
    'vamp':   dict(name='Vamp Romantic', cost=4500, desc='Moody burgundy and candlelight.'),
}

DECOR = {  # key: (name, cost, attract, sprite size, theme affinity)
    'plant': ('Potted Plant', 300, 0.020, 'pastel'),
    'bench': ('Pink Bench', 450, 0.025, 'pastel'),
    'palm': ('Palm', 600, 0.025, 'cafe'),
    'balloons': ('Balloons', 250, 0.015, 'pastel'),
    'lamp': ('Gold Lamp', 700, 0.025, 'glam'),
    'cafe_table': ('Cafe Table', 650, 0.030, 'cafe'),
    'bow_statue': ('Giant Bow', 1200, 0.040, 'pastel'),
    'teddy': ('Giant Teddy', 1500, 0.045, 'pastel'),
    'neon_heart': ('Neon Heart', 1400, 0.040, 'vamp'),
    'fountain': ('Fountain', 4000, 0.080, 'glam'),
    'arch': ('Flower Arch Photo Spot', 3500, 0.075, 'cafe'),
}

TRENDS = {
    'boba': 'Matcha Mania', 'bakery': 'Bento Cake Craze', 'nails': 'Mismatched Nails', 'skincare': 'Glass Skin',
    'perfume': 'Signature Scent', 'salon': 'Glossy Hair Era', 'boutique': 'Coquette Bows', 'charms': 'Charm Stacking',
    'blindbox': 'Blind Box Fever', 'florist': 'Flower Market Days', 'stationery': 'Pen Pal Revival', 'books': 'BookTok Reads',
    'crystals': 'Crystal Energy', 'catcafe': 'Cat Cafe Dates', 'photobooth': 'Photo Sticker Era', 'studio': 'Pilates Princess',
}

SEASONS = ['Spring', 'Summer', 'Autumn', 'Winter']
SEASON_LEN = 28
SEASON_DEMAND = {
    'Spring': {'florist': 1.3, 'boutique': 1.1, 'stationery': 1.1},
    'Summer': {'boba': 1.35, 'skincare': 1.2, 'nails': 1.15, 'studio': 1.1},
    'Autumn': {'books': 1.3, 'bakery': 1.25, 'crystals': 1.2, 'catcafe': 1.1},
    'Winter': {'charms': 1.3, 'perfume': 1.3, 'stationery': 1.2, 'bakery': 1.15},
}
EVENTS = [  # season, start day, length, name, boost dict ('*' = all), traffic
    ('Spring', 13, 2, "Galentine's Weekend", {'perfume': 1.6, 'charms': 1.5, 'florist': 1.8, 'bakery': 1.3}, 1.25),
    ('Summer', 10, 3, 'Summer Glow Fest', {'boba': 1.5, 'skincare': 1.4, 'nails': 1.4}, 1.3),
    ('Autumn', 25, 3, 'Spooky Cute Week', {'blindbox': 1.6, 'crystals': 1.5, 'bakery': 1.3}, 1.2),
    ('Winter', 18, 6, 'Holiday Gifting', {'*': 1.3, 'charms': 1.6, 'perfume': 1.6, 'stationery': 1.5}, 1.45),
]
WEATHER = {
    'mild':  {'sunny': 0.45, 'cloudy': 0.3, 'rain': 0.25},
    'sunny': {'sunny': 0.7, 'cloudy': 0.2, 'rain': 0.1},
    'rainy': {'sunny': 0.3, 'cloudy': 0.3, 'rain': 0.4},
    'snowy': {'sunny': 0.35, 'cloudy': 0.3, 'snow': 0.35},
}
WEATHER_TRAFFIC = {'sunny': 1.0, 'cloudy': 1.05, 'rain': 1.15, 'snow': 1.1}

FIRST = ['Mia', 'Ava', 'Zoe', 'Lily', 'Chloe', 'Emma', 'Aria', 'Luna', 'Nora', 'Ruby', 'Ivy', 'Maya', 'Sofia', 'Hana', 'Yuna', 'Priya',
         'Amara', 'Leah', 'Isla', 'Jade', 'Sienna', 'Kiara', 'Elena', 'Noor', 'Rosa', 'Tess', 'Bea', 'Cleo', 'Mei', 'Ari', 'Sam', 'Leo', 'Kai', 'Theo']
LAST = ['Rose', 'Park', 'Kim', 'Lopez', 'Nguyen', 'Patel', 'Silva', 'Moreau', 'Tanaka', 'Bell', 'Reyes', 'Hart', 'Lane', 'Okafor', 'Rossi', 'Chen']
TRAITS = [('Bubbly', 'Customers love her: +satisfaction'), ('Speedy', 'Serves faster'), ('Thrifty', 'Lower wage'),
          ('Creative', 'Boosts store appeal'), ('Steady', 'Morale drops slower')]

REVIEWS = {
    'great': ['Obsessed!! Coming back tomorrow', 'Literally the cutest shop ever', 'Staff were so sweet', 'Perfect bestie date spot',
              'Worth every penny', 'The vibes are immaculate', '10/10 would recommend'],
    'ok': ['Pretty cute, a bit pricey', 'Nice but the line was long', 'Good, not amazing', 'Cute but they were out of my fave'],
    'bad': ['Way too expensive', 'Waited forever', 'Sold out of everything', 'Not worth it', 'Staff seemed overwhelmed'],
}

WARDROBE = {  # cat -> option -> (price in sparkles, unlock store type or None)
    'hair': {'long': (0, None), 'bob': (0, None), 'ponytail': (0, None), 'bun': (10, 'salon'), 'afro': (0, None), 'pigtails': (15, 'salon'), 'short': (0, None)},
    'top': {'tee': (0, None), 'hoodie': (0, None), 'cardigan': (10, 'boutique'), 'puff': (15, 'boutique'), 'crop': (10, None), 'dress': (20, 'boutique')},
    'bottom': {'jeans': (0, None), 'skirt': (10, 'boutique'), 'shorts': (0, None), 'flare': (15, None)},
    'shoes': {'sneakers': (0, None), 'boots': (10, None)},
    'acc': {'none': (0, None), 'bow': (10, 'boutique'), 'glasses': (5, None), 'headband': (8, None), 'beret': (12, 'boutique'), 'tote': (12, 'charms')},
}
PALETTE = {
    'hair': ['#3b2417', '#1c1c1c', '#7b4a2a', '#e8c07a', '#f9a8d4', '#c4b5fd', '#ef8a62', '#ffffff'],
    'cloth': ['#fbcfe8', '#f9a8d4', '#fde68a', '#bbf7d0', '#bae6fd', '#c4b5fd', '#ffffff', '#fca5a5', '#1f2937', '#93c5fd', '#fdba74', '#e9d5ff'],
}
PETS = {'cat_ginger': ('Ginger Kitty', 600), 'cat_grey': ('Misty Kitty', 600), 'cat_black': ('Midnight Kitty', 700),
        'bunny': ('Cloud Bunny', 800), 'puppy': ('Honey Puppy', 900)}

WORKOUTS = {
    'pilates': ('Pilates Sculpt', 'pilates', 30, dict(energy=20, confidence=14)),
    'curl': ('Pink Dumbbells', 'curl', 25, dict(energy=15, confidence=18)),
    'yoga': ('Yoga Flow', 'yoga', 25, dict(energy=28, confidence=10)),
    'run': ('Hot Girl Walk', 'run', 20, dict(energy=18, confidence=12)),
}

GOAL_TEMPLATES = [
    ('revenue', 'Earn ${n} in sales today', [800, 1500, 3000, 6000, 12000]),
    ('customers', 'Serve {n} happy shoppers', [25, 50, 90, 160, 280]),
    ('workout', 'Take a Glow Studio class', [1]),
    ('restock', 'Restock {n} products', [3, 6]),
    ('rating', 'Keep every store at {n}+ stars', [4]),
    ('nosellout', 'Finish the day with no sold-out products', [1]),
    ('marketing', 'Run a sale event', [1]),
]

ACHIEVEMENTS = {
    'first_store': ('Grand Opening', 'Open your first store'),
    'five_stores': ('Mini Mogul', 'Own 5 stores'),
    'ten_stores': ('Mall Queen', 'Own 10 stores'),
    'second_city': ('Jet Setter', 'Open a mall in a new city'),
    'all_cities': ('World Tour', 'Unlock every city'),
    'nw_100k': ('Six Figures', 'Reach $100k net worth'),
    'nw_1m': ('Millionaire Era', 'Reach $1M net worth'),
    'five_star': ('Five Stars', 'Get a store to 4.8+ stars'),
    'viral': ('Gone Viral', 'Have an influencer make a store go viral'),
    'debt_free': ('Debt Free', 'Pay off a loan'),
    'pet': ('Best Friend', 'Adopt a pet'),
    'glow_up': ('Glow Up', 'Reach 100 confidence'),
}

TIPS = [
    'Tap a "For Lease" lot to open a store.',
    'Trending stores get way more shoppers. Check the Trends tab!',
    'Low stock = lost sales. Turn on auto-restock in each store.',
    'Happy staff serve faster. Train them to boost skill.',
    'Workouts at the Glow Studio restore energy and confidence.',
    'Matching your decor theme to the city boosts foot traffic.',
    'Loans can grow you faster, but missed payments hurt your credit.',
]
