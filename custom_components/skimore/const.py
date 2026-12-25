"""Constants for the Skimore integration."""

from datetime import timedelta

DOMAIN = "skimore"
BASE_URL = "https://www.skimore.no"
SHOP_URL = "https://portal.skimore.no/"
CONF_DESTINATIONS = "destinations"
SCAN_INTERVAL = timedelta(minutes=5)
SLOW_INTERVAL = timedelta(hours=1)  # opening-hours calendar and prices

DESTINATIONS = {
    "oslo": "Skimore Oslo",
    "drammen": "Skimore Drammen",
    "kongsberg": "Skimore Kongsberg",
    "uvdal": "Skimore Uvdal",
    "varingskollen": "Varingskollen",
    "ingierkollen": "Skimore Ingierkollen",
    "kirkerudbakken": "Kirkerudbakken",
    "sno": "SNØ",
    "strandafjellet": "Strandafjellet",
    "hut-letohallen": "HUT Letohallen",
    "hut-tonsberg": "HUT Tønsberg",
    "hut-moss": "HUT Moss",
    "hut-skien": "HUT Skien",
    "hoyt-lavt-vestfold": "Høyt & Lavt Vestfold",
    "kjelkeutleie": "Kjelkeutleie",
}

# Strandafjellet is a Skimore partner, not a Skimore destination: its data comes from
# Fnugg (which its own site refers to) and its passes are sold in its own shop.
FNUGG_URL = "https://api.fnugg.no/get/resort/21"
STRANDA_SHOP_URL = "https://strandafjellet.skiperformance.com/shop/no/shopp"
STRANDA_STREAMS = [
    {"name": "Bunnstasjon og nedfart Furset", "url": "https://camstreamer.com/embed/8DOdW2j91AeaNZIdfJixyGODNoVFTMjhgsMTq1zr"},
    {"name": "Bunnstasjon Roalden", "url": "https://camstreamer.com/embed/adiqxlEdvF30UuKPsh0gUyphxrshWkdLWzTV4lEz"},
]

# Everything not listed here is a ski resort.
KINDS = {
    "hut-letohallen": "climbing",
    "hut-tonsberg": "climbing",
    "hut-moss": "climbing",
    "hut-skien": "climbing",
    "hoyt-lavt-vestfold": "climbing",
    "kjelkeutleie": "sled",
}
