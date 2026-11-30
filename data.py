from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any


# ---------------------------------------------------------------------------
# Application paths
# ---------------------------------------------------------------------------

LOGO_PATH: str = "assets/logo.png"
ABOUT_PDF_PATH: str = "assets/about.pdf"


def asset_path(relative_path: str) -> str:
    """Return an absolute path to a bundled/static UnityBucks resource.

    During normal development, resources are resolved relative to this file.
    When packaged with PyInstaller, they are resolved from sys._MEIPASS.
    """
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        base_dir = Path(sys._MEIPASS)
    else:
        base_dir = Path(__file__).resolve().parent

    return str(base_dir / Path(relative_path))


def get_db_path(db_name: str = "unitybucks.db") -> str:
    """Return a writable persistent database path on Linux or Windows."""
    if not db_name or Path(db_name).name != db_name:
        raise ValueError("db_name must be a simple filename.")

    if sys.platform.startswith("win"):
        local_app_data = os.environ.get("LOCALAPPDATA")

        if local_app_data:
            data_dir = Path(local_app_data) / "UnityBucks"
        else:
            data_dir = (
                Path.home()
                / "AppData"
                / "Local"
                / "UnityBucks"
            )
    else:
        xdg_data_home = os.environ.get("XDG_DATA_HOME")

        if xdg_data_home:
            data_dir = Path(xdg_data_home) / "UnityBucks"
        else:
            data_dir = (
                Path.home()
                / ".local"
                / "share"
                / "UnityBucks"
            )

    data_dir.mkdir(parents=True, exist_ok=True)

    return str(data_dir / db_name)


# ---------------------------------------------------------------------------
# Demand modifiers
# ---------------------------------------------------------------------------

CROWD_MULTIPLIERS: dict[str, float] = {
    "Uncrowded": 0.7,
    "Normal": 1.0,
    "Event": 1.65,
}


WEEKDAY_MULTIPLIERS: dict[str, float] = {
    "Monday": 0.92,
    "Tuesday": 0.95,
    "Wednesday": 0.98,
    "Thursday": 1.00,
    "Friday": 1.10,
    "Saturday": 1.18,
    "Sunday": 1.08,
}


NONVEG_DAY_MULTIPLIER: float = 0.4


# ---------------------------------------------------------------------------
# Menu
# ---------------------------------------------------------------------------

MENU_ITEMS: list[dict[str, Any]] = [
    {
        "id": "uttarakhandi_buransh",
        "name": "Uttarakhandi Buransh",
        "region": "Uttarakhand",
        "category": "cultural_drink",
        "price": 95.0,
        "image": "assets/menu/bur.png",
        "recipe": {
            "buransh_syrup": 35.0,
            "water": 220.0,
            "sugar": 8.0,
            "lemon_juice": 8.0,
        },
        "base_hourly": 3.5,
        "peaks": [
            {
                "center": 13.0,
                "amplitude": 7.0,
                "sigma": 1.4,
            },
            {
                "center": 17.0,
                "amplitude": 9.0,
                "sigma": 1.2,
            },
        ],
        "description": (
            "A refreshing Himalayan rhododendron drink inspired by "
            "Uttarakhand's mountain culture and the vivid red "
            "Buransh flower."
        ),
    },
    {
        "id": "kashmiri_kahwa",
        "name": "Kashmiri Kahwa",
        "region": "Kashmir",
        "category": "cultural_drink",
        "price": 120.0,
        "image": "assets/menu/kah.png",
        "recipe": {
            "green_tea": 4.0,
            "water": 220.0,
            "sugar": 8.0,
            "almonds": 6.0,
            "saffron": 0.05,
            "cardamom": 0.5,
        },
        "base_hourly": 3.0,
        "peaks": [
            {
                "center": 10.0,
                "amplitude": 7.0,
                "sigma": 1.1,
            },
            {
                "center": 18.0,
                "amplitude": 9.0,
                "sigma": 1.2,
            },
        ],
        "description": (
            "A fragrant Kashmiri green-tea infusion with saffron, "
            "cardamom and almonds, presented as a warm heritage "
            "beverage."
        ),
    },
    {
        "id": "warli_kulhad_chai",
        "name": "Warli Kulhad Chai",
        "region": "Maharashtra",
        "category": "cultural_drink",
        "price": 70.0,
        "image": "assets/menu/wkc.png",
        "recipe": {
            "tea_leaves": 5.0,
            "milk": 130.0,
            "water": 90.0,
            "sugar": 10.0,
            "chai_spice": 2.0,
        },
        "base_hourly": 7.0,
        "peaks": [
            {
                "center": 10.0,
                "amplitude": 14.0,
                "sigma": 1.0,
            },
            {
                "center": 17.0,
                "amplitude": 18.0,
                "sigma": 1.1,
            },
        ],
        "description": (
            "Indian chai presented with a Warli-inspired cultural "
            "identity, celebrating Maharashtra's distinctive tribal "
            "visual tradition."
        ),
    },
    {
        "id": "filter_kaapi",
        "name": "Filter Kaapi",
        "region": "South India",
        "category": "cultural_drink",
        "price": 85.0,
        "image": "assets/menu/kaf.png",
        "recipe": {
            "coffee_beans": 18.0,
            "milk": 150.0,
            "water": 60.0,
            "sugar": 10.0,
        },
        "base_hourly": 7.5,
        "peaks": [
            {
                "center": 9.5,
                "amplitude": 18.0,
                "sigma": 1.0,
            },
            {
                "center": 16.5,
                "amplitude": 11.0,
                "sigma": 1.3,
            },
        ],
        "description": (
            "Strong South Indian filter coffee with hot milk, "
            "inspired by the traditional metal tumbler-and-dabara "
            "serving ritual."
        ),
    },
    {
        "id": "assamy_lakha_tea",
        "name": "Assamy Lakha Tea",
        "region": "Assam",
        "category": "cultural_drink",
        "price": 80.0,
        "image": "assets/menu/alt.png",
        "recipe": {
            "assam_tea": 5.0,
            "water": 220.0,
            "sugar": 8.0,
        },
        "base_hourly": 4.0,
        "peaks": [
            {
                "center": 10.5,
                "amplitude": 9.0,
                "sigma": 1.2,
            },
            {
                "center": 17.5,
                "amplitude": 12.0,
                "sigma": 1.1,
            },
        ],
        "description": (
            "A robust Assam tea inspired by the state's celebrated "
            "tea-growing heritage and strong, malty brews."
        ),
    },
    {
        "id": "patna_sattu_cooler",
        "name": "Patna Sattu Cooler",
        "region": "Bihar",
        "category": "cultural_drink",
        "price": 75.0,
        "image": "assets/menu/sat.png",
        "recipe": {
            "sattu": 35.0,
            "water": 230.0,
            "lemon_juice": 10.0,
            "black_salt": 1.0,
            "cumin": 1.0,
        },
        "base_hourly": 4.0,
        "peaks": [
            {
                "center": 13.5,
                "amplitude": 13.0,
                "sigma": 1.4,
            },
            {
                "center": 16.0,
                "amplitude": 8.0,
                "sigma": 1.4,
            },
        ],
        "description": (
            "A Bihar-inspired roasted-gram cooler with lemon, cumin "
            "and black salt, designed as a filling and refreshing "
            "café drink."
        ),
    },
    {
        "id": "punjabi_lassi",
        "name": "Punjabi Lassi",
        "region": "Punjab",
        "category": "cultural_drink",
        "price": 110.0,
        "image": "assets/menu/las.png",
        "recipe": {
            "curd": 220.0,
            "milk": 50.0,
            "sugar": 18.0,
            "cardamom": 0.5,
        },
        "base_hourly": 5.0,
        "peaks": [
            {
                "center": 13.0,
                "amplitude": 15.0,
                "sigma": 1.4,
            },
            {
                "center": 16.0,
                "amplitude": 8.0,
                "sigma": 1.4,
            },
        ],
        "description": (
            "A thick Punjabi-style sweet lassi inspired by the "
            "generous metal-glass servings associated with "
            "traditional North Indian eateries."
        ),
    },
    {
        "id": "royal_kasturi_saffron_milk",
        "name": "Royal Kasturi Saffron Milk",
        "region": "Rajasthan",
        "category": "cultural_drink",
        "price": 135.0,
        "image": "assets/menu/saf.png",
        "recipe": {
            "milk": 240.0,
            "sugar": 12.0,
            "saffron": 0.08,
            "almonds": 7.0,
            "cardamom": 0.5,
        },
        "base_hourly": 3.0,
        "peaks": [
            {
                "center": 12.0,
                "amplitude": 6.0,
                "sigma": 1.4,
            },
            {
                "center": 19.0,
                "amplitude": 10.0,
                "sigma": 1.2,
            },
        ],
        "description": (
            "Rich saffron-and-almond milk with a Rajasthan-inspired "
            "royal presentation and warm traditional flavour profile."
        ),
    },
    {
        "id": "cappuccino",
        "name": "Cappuccino",
        "region": "Classic Espresso",
        "category": "cafe_drink",
        "price": 125.0,
        "image": "assets/menu/cap.png",
        "recipe": {
            "coffee_beans": 18.0,
            "milk": 180.0,
        },
        "base_hourly": 8.0,
        "peaks": [
            {
                "center": 9.5,
                "amplitude": 19.0,
                "sigma": 1.0,
            },
            {
                "center": 16.0,
                "amplitude": 12.0,
                "sigma": 1.4,
            },
        ],
        "description": (
            "Classic espresso balanced with steamed and foamed milk."
        ),
    },
    {
        "id": "cold_coffee",
        "name": "Cold Coffee",
        "region": "Classic Chilled",
        "category": "cafe_drink",
        "price": 145.0,
        "image": "assets/menu/cof.png",
        "recipe": {
            "coffee_beans": 15.0,
            "milk": 230.0,
            "sugar": 15.0,
            "ice": 100.0,
        },
        "base_hourly": 6.0,
        "peaks": [
            {
                "center": 13.5,
                "amplitude": 13.0,
                "sigma": 1.4,
            },
            {
                "center": 17.0,
                "amplitude": 14.0,
                "sigma": 1.3,
            },
        ],
        "description": (
            "Chilled milk coffee blended for a smooth café-style drink."
        ),
    },
    {
        "id": "java_chip_frappuccino",
        "name": "Java Chip Frappuccino",
        "region": "Blended Cold",
        "category": "cafe_drink",
        "price": 185.0,
        "image": "assets/menu/jcf.png",
        "recipe": {
            "coffee_beans": 14.0,
            "milk": 220.0,
            "sugar": 18.0,
            "ice": 120.0,
            "chocolate_chips": 20.0,
            "chocolate_syrup": 20.0,
        },
        "base_hourly": 4.0,
        "peaks": [
            {
                "center": 14.0,
                "amplitude": 10.0,
                "sigma": 1.5,
            },
            {
                "center": 17.5,
                "amplitude": 13.0,
                "sigma": 1.3,
            },
        ],
        "description": (
            "Blended coffee, milk, ice and chocolate for a rich cold "
            "treat."
        ),
    },
    {
        "id": "caffe_americano",
        "name": "Caffè Americano",
        "region": "Classic Espresso",
        "category": "cafe_drink",
        "price": 105.0,
        "image": "assets/menu/ame.png",
        "recipe": {
            "coffee_beans": 18.0,
            "water": 220.0,
        },
        "base_hourly": 5.0,
        "peaks": [
            {
                "center": 9.5,
                "amplitude": 13.0,
                "sigma": 1.0,
            },
            {
                "center": 15.5,
                "amplitude": 7.0,
                "sigma": 1.5,
            },
        ],
        "description": (
            "Espresso diluted with hot water for a clean, bold coffee."
        ),
    },
    {
        "id": "black_tea",
        "name": "Black Tea",
        "region": "Classic Brew",
        "category": "cafe_drink",
        "price": 60.0,
        "image": "assets/menu/bte.png",
        "recipe": {
            "tea_leaves": 5.0,
            "water": 230.0,
            "sugar": 8.0,
        },
        "base_hourly": 3.5,
        "peaks": [
            {
                "center": 10.0,
                "amplitude": 7.0,
                "sigma": 1.2,
            },
            {
                "center": 17.0,
                "amplitude": 9.0,
                "sigma": 1.2,
            },
        ],
        "description": (
            "A straightforward hot black-tea brew for a lighter café "
            "option."
        ),
    },
    {
        "id": "masala_chai",
        "name": "Masala Chai",
        "region": "Indian Classic",
        "category": "cafe_drink",
        "price": 65.0,
        "image": "assets/menu/mch.png",
        "recipe": {
            "tea_leaves": 5.0,
            "milk": 130.0,
            "water": 90.0,
            "sugar": 10.0,
            "chai_spice": 2.0,
        },
        "base_hourly": 8.0,
        "peaks": [
            {
                "center": 10.0,
                "amplitude": 17.0,
                "sigma": 1.0,
            },
            {
                "center": 17.0,
                "amplitude": 22.0,
                "sigma": 1.0,
            },
        ],
        "description": (
            "Classic Indian milk tea brewed with warming aromatic spices."
        ),
    },
    {
        "id": "green_tea",
        "name": "Green Tea",
        "region": "Classic Brew",
        "category": "cafe_drink",
        "price": 70.0,
        "image": "assets/menu/gte.png",
        "recipe": {
            "green_tea": 4.0,
            "water": 230.0,
        },
        "base_hourly": 3.0,
        "peaks": [
            {
                "center": 10.5,
                "amplitude": 6.0,
                "sigma": 1.3,
            },
            {
                "center": 18.0,
                "amplitude": 7.0,
                "sigma": 1.3,
            },
        ],
        "description": (
            "A clean and lightly brewed green tea served without milk."
        ),
    },
    {
        "id": "dhokla",
        "name": "Dhokla",
        "region": "Gujarat",
        "category": "veg_food",
        "price": 80.0,
        "image": "assets/menu/dho.png",
        "recipe": {
            "dhokla_batter": 120.0,
            "cooking_oil": 5.0,
            "mustard_seeds": 1.0,
            "coriander": 3.0,
        },
        "base_hourly": 4.0,
        "peaks": [
            {
                "center": 11.5,
                "amplitude": 10.0,
                "sigma": 1.2,
            },
            {
                "center": 16.0,
                "amplitude": 7.0,
                "sigma": 1.4,
            },
        ],
        "description": (
            "Soft steamed Gujarati-style savoury gram-flour snack."
        ),
    },
    {
        "id": "litti_chokha",
        "name": "Litti Chokha",
        "region": "Bihar",
        "category": "veg_food",
        "price": 120.0,
        "image": "assets/menu/lit.png",
        "recipe": {
            "wheat_flour": 100.0,
            "sattu": 45.0,
            "potato": 80.0,
            "tomato": 50.0,
            "cooking_oil": 8.0,
            "litti_spice": 3.0,
        },
        "base_hourly": 3.0,
        "peaks": [
            {
                "center": 13.5,
                "amplitude": 13.0,
                "sigma": 1.2,
            },
            {
                "center": 19.0,
                "amplitude": 7.0,
                "sigma": 1.3,
            },
        ],
        "description": (
            "Bihar-inspired roasted litti with a rustic "
            "potato-tomato chokha."
        ),
    },
    {
        "id": "vada_pav",
        "name": "Vada Pav",
        "region": "Maharashtra",
        "category": "veg_food",
        "price": 75.0,
        "image": "assets/menu/vdp.png",
        "recipe": {
            "pav": 1.0,
            "potato": 100.0,
            "besan": 30.0,
            "cooking_oil": 12.0,
            "vada_spice": 3.0,
        },
        "base_hourly": 6.0,
        "peaks": [
            {
                "center": 13.0,
                "amplitude": 16.0,
                "sigma": 1.2,
            },
            {
                "center": 17.0,
                "amplitude": 15.0,
                "sigma": 1.2,
            },
        ],
        "description": (
            "Mumbai-style spiced potato fritter served inside a soft pav."
        ),
    },
    {
        "id": "samosa",
        "name": "Samosa",
        "region": "North India",
        "category": "veg_food",
        "price": 45.0,
        "image": "assets/menu/sam.png",
        "recipe": {
            "samosa_shell": 1.0,
            "potato": 80.0,
            "peas": 20.0,
            "cooking_oil": 12.0,
            "samosa_spice": 3.0,
        },
        "base_hourly": 9.0,
        "peaks": [
            # Calibrated so the deterministic model produces roughly
            # 60-65 orders/hour around 14:00 under Normal conditions.
            {
                "center": 14.0,
                "amplitude": 55.0,
                "sigma": 0.75,
            },
            {
                "center": 17.0,
                "amplitude": 15.0,
                "sigma": 1.1,
            },
        ],
        "description": (
            "Classic North Indian potato-and-pea samosa, calibrated "
            "in the demo model to represent a strong student "
            "afternoon rush."
        ),
    },
    {
        "id": "dahi_bara",
        "name": "Dahi Bara",
        "region": "Odisha",
        "category": "veg_food",
        "price": 95.0,
        "image": "assets/menu/dba.png",
        "recipe": {
            "bara": 2.0,
            "curd": 150.0,
            "tamarind_chutney": 20.0,
            "dahi_bara_spice": 3.0,
        },
        "base_hourly": 4.0,
        "peaks": [
            {
                "center": 13.0,
                "amplitude": 12.0,
                "sigma": 1.3,
            },
            {
                "center": 17.0,
                "amplitude": 8.0,
                "sigma": 1.4,
            },
        ],
        "description": (
            "Odisha-inspired soft bara served with seasoned curd "
            "and chutney."
        ),
    },
    {
        "id": "paneer_tikka_wrap",
        "name": "Paneer Tikka Wrap",
        "region": "Café Veg",
        "category": "veg_food",
        "price": 155.0,
        "image": "assets/menu/ptw.png",
        "recipe": {
            "wrap": 1.0,
            "paneer": 100.0,
            "onion": 30.0,
            "capsicum": 30.0,
            "tikka_marinade": 25.0,
            "cooking_oil": 5.0,
        },
        "base_hourly": 4.0,
        "peaks": [
            {
                "center": 13.5,
                "amplitude": 14.0,
                "sigma": 1.3,
            },
            {
                "center": 19.0,
                "amplitude": 8.0,
                "sigma": 1.3,
            },
        ],
        "description": (
            "Grilled paneer tikka, onion and capsicum rolled in a "
            "café wrap."
        ),
    },
    {
        "id": "pastry",
        "name": "Pastry",
        "region": "Café Bakery",
        "category": "veg_food",
        "price": 110.0,
        "image": "assets/menu/pas.png",
        "recipe": {
            "pastry_piece": 1.0,
        },
        "base_hourly": 4.0,
        "peaks": [
            {
                "center": 12.0,
                "amplitude": 6.0,
                "sigma": 1.4,
            },
            {
                "center": 17.0,
                "amplitude": 10.0,
                "sigma": 1.3,
            },
        ],
        "description": (
            "A single café-style bakery pastry portion."
        ),
    },
    {
        "id": "chicken_pepperoni_sandwich",
        "name": "Chicken Pepperoni Sandwich",
        "region": "Café Non-Veg",
        "category": "nonveg_food",
        "price": 190.0,
        "image": "assets/menu/cps.png",
        "recipe": {
            "bread_slice": 2.0,
            "chicken_pepperoni": 70.0,
            "cheese_slice": 1.0,
            "sandwich_sauce": 20.0,
            "lettuce": 15.0,
        },
        "base_hourly": 3.0,
        "peaks": [
            {
                "center": 13.5,
                "amplitude": 11.0,
                "sigma": 1.3,
            },
            {
                "center": 19.0,
                "amplitude": 8.0,
                "sigma": 1.3,
            },
        ],
        "description": (
            "Toasted café sandwich with chicken pepperoni, cheese "
            "and lettuce."
        ),
    },
    {
        "id": "chicken_ham_croissant_sandwich",
        "name": "Chicken Ham Croissant Sandwich",
        "region": "Café Non-Veg",
        "category": "nonveg_food",
        "price": 210.0,
        "image": "assets/menu/chc.png",
        "recipe": {
            "croissant": 1.0,
            "chicken_ham": 70.0,
            "cheese_slice": 1.0,
            "sandwich_sauce": 20.0,
            "lettuce": 15.0,
        },
        "base_hourly": 2.5,
        "peaks": [
            {
                "center": 12.5,
                "amplitude": 8.0,
                "sigma": 1.3,
            },
            {
                "center": 18.5,
                "amplitude": 7.0,
                "sigma": 1.4,
            },
        ],
        "description": (
            "Buttery croissant filled with chicken ham, cheese "
            "and salad."
        ),
    },
    {
        "id": "smoked_chicken_sausage",
        "name": "Smoked Chicken Sausage",
        "region": "Café Non-Veg",
        "category": "nonveg_food",
        "price": 165.0,
        "image": "assets/menu/scs.png",
        "recipe": {
            "chicken_sausage": 2.0,
            "cooking_oil": 5.0,
            "mustard_sauce": 15.0,
        },
        "base_hourly": 2.5,
        "peaks": [
            {
                "center": 13.5,
                "amplitude": 8.0,
                "sigma": 1.4,
            },
            {
                "center": 18.5,
                "amplitude": 7.0,
                "sigma": 1.4,
            },
        ],
        "description": (
            "Two smoked chicken sausages served with mustard sauce."
        ),
    },
]


# ---------------------------------------------------------------------------
# Initial inventory
#
# These are plausible DEMO values, not supplier quotations or production
# inventory recommendations. Costs are approximate INR per canonical unit.
# ---------------------------------------------------------------------------

INITIAL_INVENTORY: dict[str, dict[str, Any]] = {
    "buransh_syrup": {
        "unit": "ml",
        "stock": 7000.0,
        "min_threshold": 1200.0,
        "cost_per_unit": 0.30,
        "safety_stock": 800.0,
        "max_stock": 10000.0,
        "days_stocked": 2,
        "shelf_life_days": 30,
    },
    "water": {
        "unit": "ml",
        "stock": 150000.0,
        "min_threshold": 30000.0,
        "cost_per_unit": 0.002,
        "safety_stock": 20000.0,
        "max_stock": 250000.0,
        "days_stocked": 0,
        "shelf_life_days": 30,
    },
    "sugar": {
        "unit": "g",
        "stock": 18000.0,
        "min_threshold": 3500.0,
        "cost_per_unit": 0.05,
        "safety_stock": 2500.0,
        "max_stock": 30000.0,
        "days_stocked": 4,
        "shelf_life_days": 365,
    },
    "lemon_juice": {
        "unit": "ml",
        "stock": 4500.0,
        "min_threshold": 800.0,
        "cost_per_unit": 0.10,
        "safety_stock": 600.0,
        "max_stock": 7000.0,
        "days_stocked": 1,
        "shelf_life_days": 7,
    },
    "green_tea": {
        "unit": "g",
        "stock": 1800.0,
        "min_threshold": 300.0,
        "cost_per_unit": 0.80,
        "safety_stock": 250.0,
        "max_stock": 3000.0,
        "days_stocked": 10,
        "shelf_life_days": 240,
    },
    "almonds": {
        "unit": "g",
        "stock": 3500.0,
        "min_threshold": 600.0,
        "cost_per_unit": 0.90,
        "safety_stock": 500.0,
        "max_stock": 6000.0,
        "days_stocked": 8,
        "shelf_life_days": 180,
    },
    "saffron": {
        "unit": "g",
        "stock": 40.0,
        "min_threshold": 6.0,
        "cost_per_unit": 300.0,
        "safety_stock": 5.0,
        "max_stock": 60.0,
        "days_stocked": 12,
        "shelf_life_days": 365,
    },
    "cardamom": {
        "unit": "g",
        "stock": 600.0,
        "min_threshold": 100.0,
        "cost_per_unit": 2.50,
        "safety_stock": 80.0,
        "max_stock": 1000.0,
        "days_stocked": 14,
        "shelf_life_days": 300,
    },
    "tea_leaves": {
        "unit": "g",
        "stock": 3500.0,
        "min_threshold": 650.0,
        "cost_per_unit": 0.45,
        "safety_stock": 500.0,
        "max_stock": 6000.0,
        "days_stocked": 9,
        "shelf_life_days": 240,
    },
    "milk": {
        "unit": "ml",
        "stock": 70000.0,
        "min_threshold": 15000.0,
        "cost_per_unit": 0.065,
        "safety_stock": 10000.0,
        "max_stock": 100000.0,
        "days_stocked": 1,
        "shelf_life_days": 4,
    },
    "chai_spice": {
        "unit": "g",
        "stock": 1200.0,
        "min_threshold": 200.0,
        "cost_per_unit": 0.60,
        "safety_stock": 150.0,
        "max_stock": 2000.0,
        "days_stocked": 15,
        "shelf_life_days": 240,
    },
    "coffee_beans": {
        "unit": "g",
        "stock": 12000.0,
        "min_threshold": 2500.0,
        "cost_per_unit": 0.85,
        "safety_stock": 1800.0,
        "max_stock": 20000.0,
        "days_stocked": 7,
        "shelf_life_days": 120,
    },
    "assam_tea": {
        "unit": "g",
        "stock": 2200.0,
        "min_threshold": 400.0,
        "cost_per_unit": 0.55,
        "safety_stock": 300.0,
        "max_stock": 3500.0,
        "days_stocked": 8,
        "shelf_life_days": 240,
    },
    "sattu": {
        "unit": "g",
        "stock": 12000.0,
        "min_threshold": 2200.0,
        "cost_per_unit": 0.10,
        "safety_stock": 1800.0,
        "max_stock": 20000.0,
        "days_stocked": 6,
        "shelf_life_days": 120,
    },
    "black_salt": {
        "unit": "g",
        "stock": 1000.0,
        "min_threshold": 150.0,
        "cost_per_unit": 0.08,
        "safety_stock": 100.0,
        "max_stock": 1800.0,
        "days_stocked": 20,
        "shelf_life_days": 365,
    },
    "cumin": {
        "unit": "g",
        "stock": 1200.0,
        "min_threshold": 200.0,
        "cost_per_unit": 0.40,
        "safety_stock": 150.0,
        "max_stock": 2000.0,
        "days_stocked": 15,
        "shelf_life_days": 300,
    },
    "curd": {
        "unit": "g",
        "stock": 35000.0,
        "min_threshold": 7000.0,
        "cost_per_unit": 0.08,
        "safety_stock": 5000.0,
        "max_stock": 50000.0,
        "days_stocked": 1,
        "shelf_life_days": 5,
    },
    "ice": {
        "unit": "g",
        "stock": 40000.0,
        "min_threshold": 8000.0,
        "cost_per_unit": 0.01,
        "safety_stock": 6000.0,
        "max_stock": 60000.0,
        "days_stocked": 0,
        "shelf_life_days": 30,
    },
    "chocolate_chips": {
        "unit": "g",
        "stock": 4500.0,
        "min_threshold": 800.0,
        "cost_per_unit": 0.45,
        "safety_stock": 600.0,
        "max_stock": 7000.0,
        "days_stocked": 8,
        "shelf_life_days": 180,
    },
    "chocolate_syrup": {
        "unit": "ml",
        "stock": 6000.0,
        "min_threshold": 1000.0,
        "cost_per_unit": 0.25,
        "safety_stock": 800.0,
        "max_stock": 9000.0,
        "days_stocked": 7,
        "shelf_life_days": 180,
    },

    # Vegetarian food ingredients
    "dhokla_batter": {
        "unit": "g",
        "stock": 18000.0,
        "min_threshold": 3500.0,
        "cost_per_unit": 0.09,
        "safety_stock": 2500.0,
        "max_stock": 26000.0,
        "days_stocked": 1,
        "shelf_life_days": 3,
    },
    "cooking_oil": {
        "unit": "ml",
        "stock": 18000.0,
        "min_threshold": 3500.0,
        "cost_per_unit": 0.14,
        "safety_stock": 2500.0,
        "max_stock": 30000.0,
        "days_stocked": 12,
        "shelf_life_days": 180,
    },
    "mustard_seeds": {
        "unit": "g",
        "stock": 1200.0,
        "min_threshold": 180.0,
        "cost_per_unit": 0.25,
        "safety_stock": 120.0,
        "max_stock": 2000.0,
        "days_stocked": 18,
        "shelf_life_days": 300,
    },
    "coriander": {
        "unit": "g",
        "stock": 2500.0,
        "min_threshold": 500.0,
        "cost_per_unit": 0.18,
        "safety_stock": 350.0,
        "max_stock": 4000.0,
        "days_stocked": 1,
        "shelf_life_days": 5,
    },
    "wheat_flour": {
        "unit": "g",
        "stock": 25000.0,
        "min_threshold": 5000.0,
        "cost_per_unit": 0.05,
        "safety_stock": 3500.0,
        "max_stock": 40000.0,
        "days_stocked": 10,
        "shelf_life_days": 120,
    },
    "potato": {
        "unit": "g",
        "stock": 50000.0,
        "min_threshold": 10000.0,
        "cost_per_unit": 0.035,
        "safety_stock": 7000.0,
        "max_stock": 75000.0,
        "days_stocked": 2,
        "shelf_life_days": 14,
    },
    "tomato": {
        "unit": "g",
        "stock": 18000.0,
        "min_threshold": 3500.0,
        "cost_per_unit": 0.06,
        "safety_stock": 2500.0,
        "max_stock": 28000.0,
        "days_stocked": 2,
        "shelf_life_days": 7,
    },
    "litti_spice": {
        "unit": "g",
        "stock": 1000.0,
        "min_threshold": 180.0,
        "cost_per_unit": 0.45,
        "safety_stock": 120.0,
        "max_stock": 1600.0,
        "days_stocked": 14,
        "shelf_life_days": 240,
    },
    "pav": {
        "unit": "piece",
        "stock": 350.0,
        "min_threshold": 70.0,
        "cost_per_unit": 5.0,
        "safety_stock": 50.0,
        "max_stock": 500.0,
        "days_stocked": 1,
        "shelf_life_days": 3,
    },
    "besan": {
        "unit": "g",
        "stock": 12000.0,
        "min_threshold": 2200.0,
        "cost_per_unit": 0.09,
        "safety_stock": 1600.0,
        "max_stock": 20000.0,
        "days_stocked": 7,
        "shelf_life_days": 120,
    },
    "vada_spice": {
        "unit": "g",
        "stock": 1000.0,
        "min_threshold": 180.0,
        "cost_per_unit": 0.40,
        "safety_stock": 120.0,
        "max_stock": 1600.0,
        "days_stocked": 12,
        "shelf_life_days": 240,
    },
    "samosa_shell": {
        "unit": "piece",
        "stock": 800.0,
        "min_threshold": 150.0,
        "cost_per_unit": 3.0,
        "safety_stock": 120.0,
        "max_stock": 1200.0,
        "days_stocked": 1,
        "shelf_life_days": 5,
    },
    "peas": {
        "unit": "g",
        "stock": 12000.0,
        "min_threshold": 2200.0,
        "cost_per_unit": 0.08,
        "safety_stock": 1600.0,
        "max_stock": 18000.0,
        "days_stocked": 2,
        "shelf_life_days": 7,
    },
    "samosa_spice": {
        "unit": "g",
        "stock": 1400.0,
        "min_threshold": 250.0,
        "cost_per_unit": 0.45,
        "safety_stock": 180.0,
        "max_stock": 2200.0,
        "days_stocked": 14,
        "shelf_life_days": 240,
    },
    "bara": {
        "unit": "piece",
        "stock": 450.0,
        "min_threshold": 90.0,
        "cost_per_unit": 7.0,
        "safety_stock": 60.0,
        "max_stock": 650.0,
        "days_stocked": 1,
        "shelf_life_days": 3,
    },
    "tamarind_chutney": {
        "unit": "g",
        "stock": 6000.0,
        "min_threshold": 1100.0,
        "cost_per_unit": 0.16,
        "safety_stock": 800.0,
        "max_stock": 9000.0,
        "days_stocked": 3,
        "shelf_life_days": 14,
    },
    "dahi_bara_spice": {
        "unit": "g",
        "stock": 1000.0,
        "min_threshold": 180.0,
        "cost_per_unit": 0.40,
        "safety_stock": 120.0,
        "max_stock": 1600.0,
        "days_stocked": 14,
        "shelf_life_days": 240,
    },
    "wrap": {
        "unit": "piece",
        "stock": 300.0,
        "min_threshold": 60.0,
        "cost_per_unit": 10.0,
        "safety_stock": 40.0,
        "max_stock": 450.0,
        "days_stocked": 2,
        "shelf_life_days": 7,
    },
    "paneer": {
        "unit": "g",
        "stock": 25000.0,
        "min_threshold": 5000.0,
        "cost_per_unit": 0.35,
        "safety_stock": 3500.0,
        "max_stock": 38000.0,
        "days_stocked": 1,
        "shelf_life_days": 5,
    },
    "onion": {
        "unit": "g",
        "stock": 22000.0,
        "min_threshold": 4000.0,
        "cost_per_unit": 0.04,
        "safety_stock": 3000.0,
        "max_stock": 35000.0,
        "days_stocked": 3,
        "shelf_life_days": 14,
    },
    "capsicum": {
        "unit": "g",
        "stock": 12000.0,
        "min_threshold": 2200.0,
        "cost_per_unit": 0.09,
        "safety_stock": 1600.0,
        "max_stock": 18000.0,
        "days_stocked": 2,
        "shelf_life_days": 7,
    },
    "tikka_marinade": {
        "unit": "g",
        "stock": 6500.0,
        "min_threshold": 1200.0,
        "cost_per_unit": 0.20,
        "safety_stock": 900.0,
        "max_stock": 10000.0,
        "days_stocked": 2,
        "shelf_life_days": 7,
    },
    "pastry_piece": {
        "unit": "piece",
        "stock": 180.0,
        "min_threshold": 35.0,
        "cost_per_unit": 45.0,
        "safety_stock": 25.0,
        "max_stock": 260.0,
        "days_stocked": 1,
        "shelf_life_days": 3,
    },

    # Non-vegetarian ingredients
    "bread_slice": {
        "unit": "piece",
        "stock": 700.0,
        "min_threshold": 140.0,
        "cost_per_unit": 4.0,
        "safety_stock": 100.0,
        "max_stock": 1000.0,
        "days_stocked": 1,
        "shelf_life_days": 5,
    },
    "chicken_pepperoni": {
        "unit": "g",
        "stock": 10000.0,
        "min_threshold": 1800.0,
        "cost_per_unit": 0.55,
        "safety_stock": 1400.0,
        "max_stock": 15000.0,
        "days_stocked": 1,
        "shelf_life_days": 5,
    },
    "cheese_slice": {
        "unit": "piece",
        "stock": 450.0,
        "min_threshold": 90.0,
        "cost_per_unit": 10.0,
        "safety_stock": 60.0,
        "max_stock": 650.0,
        "days_stocked": 2,
        "shelf_life_days": 14,
    },
    "sandwich_sauce": {
        "unit": "g",
        "stock": 7500.0,
        "min_threshold": 1400.0,
        "cost_per_unit": 0.18,
        "safety_stock": 1000.0,
        "max_stock": 11000.0,
        "days_stocked": 4,
        "shelf_life_days": 30,
    },
    "lettuce": {
        "unit": "g",
        "stock": 6500.0,
        "min_threshold": 1200.0,
        "cost_per_unit": 0.15,
        "safety_stock": 900.0,
        "max_stock": 9500.0,
        "days_stocked": 1,
        "shelf_life_days": 5,
    },
    "croissant": {
        "unit": "piece",
        "stock": 220.0,
        "min_threshold": 45.0,
        "cost_per_unit": 25.0,
        "safety_stock": 30.0,
        "max_stock": 320.0,
        "days_stocked": 1,
        "shelf_life_days": 4,
    },
    "chicken_ham": {
        "unit": "g",
        "stock": 9000.0,
        "min_threshold": 1700.0,
        "cost_per_unit": 0.50,
        "safety_stock": 1200.0,
        "max_stock": 14000.0,
        "days_stocked": 1,
        "shelf_life_days": 5,
    },
    "chicken_sausage": {
        "unit": "piece",
        "stock": 350.0,
        "min_threshold": 70.0,
        "cost_per_unit": 22.0,
        "safety_stock": 50.0,
        "max_stock": 500.0,
        "days_stocked": 1,
        "shelf_life_days": 7,
    },
    "mustard_sauce": {
        "unit": "g",
        "stock": 4500.0,
        "min_threshold": 800.0,
        "cost_per_unit": 0.16,
        "safety_stock": 600.0,
        "max_stock": 7000.0,
        "days_stocked": 5,
        "shelf_life_days": 60,
    },
}


# ---------------------------------------------------------------------------
# Equipment
#
# Dates and statuses are sample first-run seed data. Database persistence
# takes over after initial seeding.
# ---------------------------------------------------------------------------

EQUIPMENT_LIST: list[dict[str, Any]] = [
    {
        "id": "espresso_machine",
        "name": "Espresso Machine",
        "status": "Operational",
        "last_service": "2026-11-20",
        "service_interval_days": 14,
    },
    {
        "id": "coffee_grinder",
        "name": "Coffee Grinder",
        "status": "Operational",
        "last_service": "2026-11-15",
        "service_interval_days": 21,
    },
    {
        "id": "commercial_blender",
        "name": "Commercial Blender",
        "status": "Operational",
        "last_service": "2026-11-10",
        "service_interval_days": 30,
    },
    {
        "id": "refrigerator",
        "name": "Display Refrigerator",
        "status": "Operational",
        "last_service": "2026-10-25",
        "service_interval_days": 45,
    },
    {
        "id": "convection_oven",
        "name": "Convection Oven",
        "status": "Operational",
        "last_service": "2026-10-15",
        "service_interval_days": 60,
    },
]