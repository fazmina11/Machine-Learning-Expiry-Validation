"""
constants.py
All enumerations, label rule definitions, feature metadata,
and static configuration for the ML shelf-life data generator.
"""

# ── Target decision classes ───────────────────────────────────────────────────
TARGET_DECISIONS = ["ACCEPTED", "PRIORITY_SALE", "REJECTED"]
SPOILAGE_RISK_LEVELS = ["LOW", "MEDIUM", "HIGH", "CRITICAL"]
DATA_SPLITS = ["TRAIN", "VAL", "TEST"]
LABEL_SOURCES = ["RULE_BASED", "MANUAL_REVIEW", "ML_INFERRED", "HYBRID"]

# ── Product categories and sub-properties ────────────────────────────────────
PRODUCT_CATEGORIES = {
    "DAIRY": {
        "storage_types": ["REFRIGERATED", "FROZEN"],
        "base_shelf_life_range": (7, 30),
        "ideal_temp_range": (2.0, 6.0),
        "ideal_humidity_range": (70.0, 80.0),
        "q10_value": 3.0,
        "priority_sale_threshold_pct": 0.20,
        "rejection_threshold_pct": 0.05,
        "perishability_score": 9,
        "product_forms": ["LIQUID", "SOLID", "SEMI_SOLID", "POWDER"],
    },
    "MEAT": {
        "storage_types": ["REFRIGERATED", "FROZEN"],
        "base_shelf_life_range": (3, 14),
        "ideal_temp_range": (0.0, 4.0),
        "ideal_humidity_range": (75.0, 85.0),
        "q10_value": 3.5,
        "priority_sale_threshold_pct": 0.25,
        "rejection_threshold_pct": 0.08,
        "perishability_score": 10,
        "product_forms": ["RAW", "PROCESSED", "CURED"],
    },
    "BAKERY": {
        "storage_types": ["AMBIENT", "REFRIGERATED"],
        "base_shelf_life_range": (3, 21),
        "ideal_temp_range": (18.0, 24.0),
        "ideal_humidity_range": (50.0, 65.0),
        "q10_value": 2.0,
        "priority_sale_threshold_pct": 0.30,
        "rejection_threshold_pct": 0.10,
        "perishability_score": 7,
        "product_forms": ["SOLID", "SEMI_SOLID"],
    },
    "BEVERAGES": {
        "storage_types": ["AMBIENT", "REFRIGERATED"],
        "base_shelf_life_range": (30, 365),
        "ideal_temp_range": (10.0, 25.0),
        "ideal_humidity_range": (40.0, 70.0),
        "q10_value": 1.5,
        "priority_sale_threshold_pct": 0.15,
        "rejection_threshold_pct": 0.05,
        "perishability_score": 5,
        "product_forms": ["LIQUID"],
    },
    "FROZEN_FOODS": {
        "storage_types": ["FROZEN"],
        "base_shelf_life_range": (90, 365),
        "ideal_temp_range": (-20.0, -15.0),
        "ideal_humidity_range": (50.0, 60.0),
        "q10_value": 4.0,
        "priority_sale_threshold_pct": 0.10,
        "rejection_threshold_pct": 0.03,
        "perishability_score": 6,
        "product_forms": ["SOLID", "SEMI_SOLID", "LIQUID"],
    },
    "SNACKS": {
        "storage_types": ["AMBIENT"],
        "base_shelf_life_range": (30, 180),
        "ideal_temp_range": (18.0, 25.0),
        "ideal_humidity_range": (40.0, 60.0),
        "q10_value": 1.8,
        "priority_sale_threshold_pct": 0.20,
        "rejection_threshold_pct": 0.08,
        "perishability_score": 4,
        "product_forms": ["SOLID"],
    },
    "CONDIMENTS": {
        "storage_types": ["AMBIENT", "REFRIGERATED"],
        "base_shelf_life_range": (90, 730),
        "ideal_temp_range": (10.0, 22.0),
        "ideal_humidity_range": (45.0, 65.0),
        "q10_value": 1.5,
        "priority_sale_threshold_pct": 0.10,
        "rejection_threshold_pct": 0.03,
        "perishability_score": 3,
        "product_forms": ["LIQUID", "SEMI_SOLID"],
    },
    "CANNED_GOODS": {
        "storage_types": ["AMBIENT"],
        "base_shelf_life_range": (365, 1825),
        "ideal_temp_range": (10.0, 20.0),
        "ideal_humidity_range": (40.0, 60.0),
        "q10_value": 1.2,
        "priority_sale_threshold_pct": 0.05,
        "rejection_threshold_pct": 0.02,
        "perishability_score": 2,
        "product_forms": ["SOLID", "LIQUID", "SEMI_SOLID"],
    },
    "PRODUCE": {
        "storage_types": ["REFRIGERATED", "AMBIENT"],
        "base_shelf_life_range": (3, 21),
        "ideal_temp_range": (4.0, 12.0),
        "ideal_humidity_range": (85.0, 95.0),
        "q10_value": 3.0,
        "priority_sale_threshold_pct": 0.30,
        "rejection_threshold_pct": 0.10,
        "perishability_score": 8,
        "product_forms": ["WHOLE", "CUT", "PROCESSED"],
    },
    "DRY_GOODS": {
        "storage_types": ["AMBIENT"],
        "base_shelf_life_range": (180, 1095),
        "ideal_temp_range": (15.0, 25.0),
        "ideal_humidity_range": (40.0, 60.0),
        "q10_value": 1.3,
        "priority_sale_threshold_pct": 0.08,
        "rejection_threshold_pct": 0.02,
        "perishability_score": 2,
        "product_forms": ["SOLID", "POWDER"],
    },
}

# ── Packaging types and risk scores ──────────────────────────────────────────
PACKAGING_TYPES = {
    "VACUUM_SEALED": {
        "seal_types": ["HEAT_SEAL", "CRIMP_SEAL"],
        "is_resealable": False,
        "oxygen_barrier": "HIGH",
        "moisture_barrier": "HIGH",
        "light_exposure": "LOW",
        "packaging_risk_score": 1,
    },
    "MODIFIED_ATMOSPHERE": {
        "seal_types": ["HEAT_SEAL"],
        "is_resealable": False,
        "oxygen_barrier": "HIGH",
        "moisture_barrier": "HIGH",
        "light_exposure": "LOW",
        "packaging_risk_score": 2,
    },
    "ASEPTIC_CARTON": {
        "seal_types": ["FOLDED_SEAL"],
        "is_resealable": False,
        "oxygen_barrier": "HIGH",
        "moisture_barrier": "HIGH",
        "light_exposure": "LOW",
        "packaging_risk_score": 2,
    },
    "GLASS_JAR": {
        "seal_types": ["LID_SEAL", "FOIL_SEAL"],
        "is_resealable": True,
        "oxygen_barrier": "HIGH",
        "moisture_barrier": "HIGH",
        "light_exposure": "MEDIUM",
        "packaging_risk_score": 2,
    },
    "PLASTIC_CONTAINER": {
        "seal_types": ["SNAP_LID", "SCREW_CAP"],
        "is_resealable": True,
        "oxygen_barrier": "MEDIUM",
        "moisture_barrier": "MEDIUM",
        "light_exposure": "MEDIUM",
        "packaging_risk_score": 4,
    },
    "PLASTIC_BAG": {
        "seal_types": ["ZIPPER", "HEAT_SEAL", "TWIST_TIE"],
        "is_resealable": True,
        "oxygen_barrier": "LOW",
        "moisture_barrier": "LOW",
        "light_exposure": "HIGH",
        "packaging_risk_score": 7,
    },
    "CARDBOARD_BOX": {
        "seal_types": ["TAPE_SEAL", "TUCK_CLOSE"],
        "is_resealable": True,
        "oxygen_barrier": "LOW",
        "moisture_barrier": "LOW",
        "light_exposure": "LOW",
        "packaging_risk_score": 6,
    },
    "METAL_CAN": {
        "seal_types": ["CRIMP_SEAL"],
        "is_resealable": False,
        "oxygen_barrier": "HIGH",
        "moisture_barrier": "HIGH",
        "light_exposure": "NONE",
        "packaging_risk_score": 1,
    },
    "PAPER_WRAP": {
        "seal_types": ["FOLD", "TAPE"],
        "is_resealable": False,
        "oxygen_barrier": "NONE",
        "moisture_barrier": "LOW",
        "light_exposure": "HIGH",
        "packaging_risk_score": 9,
    },
    "FOAM_TRAY_WRAP": {
        "seal_types": ["STRETCH_WRAP", "HEAT_SEAL"],
        "is_resealable": False,
        "oxygen_barrier": "LOW",
        "moisture_barrier": "MEDIUM",
        "light_exposure": "HIGH",
        "packaging_risk_score": 6,
    },
}

BARRIER_SCORES = {"NONE": 0, "LOW": 3, "MEDIUM": 6, "HIGH": 10}
LIGHT_EXPOSURE_SCORES = {"NONE": 10, "LOW": 8, "MEDIUM": 5, "HIGH": 2}

# ── Ingredients and preservative lists ───────────────────────────────────────
HIGH_RISK_INGREDIENTS = [
    "raw egg", "raw milk", "uncooked poultry", "fresh fish", "oysters",
    "sprouts", "unpasteurized juice", "raw shellfish", "rare beef",
    "soft cheeses", "pâté", "deli meat", "smoked salmon",
]

COMMON_PRESERVATIVES = [
    "sodium benzoate", "potassium sorbate", "calcium propionate",
    "sodium nitrate", "sodium nitrite", "BHA", "BHT", "TBHQ",
    "ascorbic acid", "citric acid", "acetic acid", "lactic acid",
    "sodium acetate", "sulfur dioxide", "sodium metabisulfite",
]

COMMON_INGREDIENTS = [
    "water", "sugar", "salt", "wheat flour", "vegetable oil",
    "corn starch", "modified food starch", "natural flavors",
    "artificial flavors", "soy lecithin", "whey protein",
    "nonfat milk powder", "yeast", "baking soda", "baking powder",
    "xanthan gum", "guar gum", "carrageenan", "sunflower oil",
    "palm oil", "canola oil", "soybean oil", "high fructose corn syrup",
    "dextrose", "maltodextrin", "gelatin", "pectin", "cellulose",
    "calcium carbonate", "iron", "zinc", "vitamin C", "vitamin E",
]

# ── OCR engines ───────────────────────────────────────────────────────────────
OCR_ENGINES = ["TESSERACT_v5", "GOOGLE_VISION", "AZURE_OCR", "PADDLE_OCR", "EASY_OCR"]

# ── Warehouse zones ───────────────────────────────────────────────────────────
WAREHOUSE_ZONES = ["ZONE_A", "ZONE_B", "ZONE_C", "ZONE_D", "ZONE_E", "ZONE_F"]

# ── Storage types ─────────────────────────────────────────────────────────────
STORAGE_TYPES = ["AMBIENT", "REFRIGERATED", "FROZEN", "CONTROLLED_ATMOSPHERE", "COOL_ROOM"]

# ── Observed conditions ───────────────────────────────────────────────────────
OBSERVED_CONDITIONS = ["EXCELLENT", "GOOD", "FAIR", "POOR", "DAMAGED", "SPOILED"]

# ── Countries and brands (static pools for consistency) ──────────────────────
COUNTRIES = [
    "India", "USA", "Germany", "France", "UK", "Japan",
    "Australia", "Brazil", "Canada", "Netherlands",
]

BRANDS = [
    "NutriPure", "FreshFarm", "OrganicHaven", "GlobalFoods", "PrimePantry",
    "GreenLeaf", "SunRidge", "HarvestMoon", "ArcticFresh", "TropicaBest",
    "RoyalCrest", "NaturaBio", "PureSelect", "EarthChoice", "SilverLabel",
]

MANUFACTURERS = [
    "Sunrise Foods Pvt Ltd", "Metro Provisions Co", "Continental Dairies Ltd",
    "Pacific Harvest Corp", "Northern Farms Inc", "Alpine Foods GmbH",
    "Southern Provisions Ltd", "Coastal Fresh LLC", "Highland Products AG",
    "Valley Fresh Industries",
]

# ── Feature metadata for ml_shelf_life_feature_definitions ───────────────────
FEATURE_DEFINITIONS = [
    # Identifiers
    ("source_inventory_item_id", "UUID", "IDENTIFIER", "inventory_items", "id", "Source inventory batch UUID", False, False, "EXCLUDE_FROM_TRAINING"),
    ("source_product_id", "UUID", "IDENTIFIER", "products", "id", "Source product UUID", False, False, "EXCLUDE_FROM_TRAINING"),
    ("dataset_version", "TEXT", "METADATA", "ml_shelf_life_dataset_versions", "version_tag", "Dataset generation version", False, False, "EXCLUDE_FROM_TRAINING"),
    # Product features
    ("category", "TEXT", "PRODUCT", "products", "category", "Product category enum", True, False, "LABEL_ENCODE"),
    ("product_form", "TEXT", "PRODUCT", "products", "product_form", "Physical form of product", True, False, "LABEL_ENCODE"),
    ("default_storage_type", "TEXT", "PRODUCT", "products", "default_storage_type", "Manufacturer recommended storage type", True, False, "LABEL_ENCODE"),
    ("country_of_origin", "TEXT", "PRODUCT", "products", "country_of_origin", "Manufacturing country", True, False, "LABEL_ENCODE"),
    ("net_quantity", "NUMERIC", "PRODUCT", "products", "net_quantity", "Net weight or volume in grams or ml", True, False, "STANDARD_SCALE"),
    # Date features
    ("days_since_mfg", "INTEGER", "DATE", "inventory_items", "manufacturing_date", "Days elapsed since manufacture date", True, False, "STANDARD_SCALE"),
    ("official_shelf_life_days", "INTEGER", "DATE", "products", "shelf_life_days", "Total shelf life in days per product spec", True, False, "STANDARD_SCALE"),
    ("official_remaining_days", "INTEGER", "DATE", "inventory_items", "expiry_date", "Official remaining days at time of scan", True, False, "STANDARD_SCALE"),
    ("shelf_life_elapsed_ratio", "NUMERIC", "DATE", "inventory_items", "expiry_date", "Fraction of shelf life consumed (0.0–1.0)", True, False, "NO_SCALING"),
    ("is_opened", "BOOLEAN", "DATE", "inventory_items", "opened_at", "Whether packaging has been opened", True, False, "BINARY"),
    # Storage features
    ("storage_type", "TEXT", "STORAGE", "storage_contexts", "storage_type", "Actual storage type in warehouse", True, False, "LABEL_ENCODE"),
    ("temperature_celsius", "NUMERIC", "STORAGE", "storage_contexts", "temperature_celsius", "Recorded storage temperature", True, False, "STANDARD_SCALE"),
    ("humidity_percent", "NUMERIC", "STORAGE", "storage_contexts", "humidity_percent", "Recorded relative humidity", True, False, "STANDARD_SCALE"),
    ("temperature_deviation", "NUMERIC", "STORAGE", "storage_contexts", "temperature_celsius", "Diff from ideal storage temperature", True, False, "STANDARD_SCALE"),
    ("humidity_deviation", "NUMERIC", "STORAGE", "storage_contexts", "humidity_percent", "Diff from ideal storage humidity", True, False, "STANDARD_SCALE"),
    ("is_temperature_abuse", "BOOLEAN", "STORAGE", "storage_contexts", "temperature_celsius", "Temp exceeded safe threshold flag", True, False, "BINARY"),
    ("is_humidity_abuse", "BOOLEAN", "STORAGE", "storage_contexts", "humidity_percent", "Humidity exceeded safe threshold flag", True, False, "BINARY"),
    ("heatwave_indicator", "BOOLEAN", "STORAGE", "storage_contexts", "external_temperature_celsius", "External heatwave event detected", True, False, "BINARY"),
    ("temperature_difference_inside_outside", "NUMERIC", "STORAGE", "storage_contexts", "external_temperature_celsius", "Delta between warehouse and ambient temp", True, False, "STANDARD_SCALE"),
    # Packaging features
    ("packaging_type", "TEXT", "PACKAGING", "product_packaging", "packaging_type", "Primary packaging type", True, False, "LABEL_ENCODE"),
    ("is_resealable", "BOOLEAN", "PACKAGING", "product_packaging", "is_resealable", "Whether packaging can be resealed", True, False, "BINARY"),
    ("packaging_risk_score", "NUMERIC", "PACKAGING", "product_packaging", "packaging_type", "Composite packaging risk score (0–10)", True, False, "STANDARD_SCALE"),
    ("oxygen_protection_score", "NUMERIC", "PACKAGING", "product_packaging", "oxygen_barrier_level", "Oxygen barrier effectiveness (0–10)", True, False, "STANDARD_SCALE"),
    ("moisture_protection_score", "NUMERIC", "PACKAGING", "product_packaging", "moisture_barrier_level", "Moisture barrier effectiveness (0–10)", True, False, "STANDARD_SCALE"),
    ("light_protection_score", "NUMERIC", "PACKAGING", "product_packaging", "light_exposure_level", "Light protection effectiveness (0–10)", True, False, "STANDARD_SCALE"),
    # Ingredient features
    ("ingredient_count", "INTEGER", "INGREDIENT", "ingredients", "id", "Total number of ingredients", True, False, "STANDARD_SCALE"),
    ("preservative_count", "INTEGER", "INGREDIENT", "preservatives", "id", "Number of preservatives in product", True, False, "STANDARD_SCALE"),
    ("has_preservatives", "BOOLEAN", "INGREDIENT", "product_ingredients", "ingredient_id", "Whether any preservatives are present", True, False, "BINARY"),
    ("ingredient_risk_score", "NUMERIC", "INGREDIENT", "ingredients", "risk_level", "Composite ingredient risk score (0–10)", True, False, "STANDARD_SCALE"),
    ("preservative_effect_score", "NUMERIC", "INGREDIENT", "preservatives", "effect_strength", "Estimated preservative protection score (0–10)", True, False, "STANDARD_SCALE"),
    ("high_risk_ingredient_flag", "BOOLEAN", "INGREDIENT", "ingredients", "risk_level", "Contains any high-risk raw ingredient", True, False, "BINARY"),
    # OCR features
    ("ocr_engine", "TEXT", "OCR", "ocr_results", "ocr_engine", "OCR engine used for extraction", False, False, "EXCLUDE_FROM_TRAINING"),
    ("overall_confidence", "NUMERIC", "OCR", "ocr_results", "overall_confidence", "Overall OCR confidence score (0–1)", True, False, "NO_SCALING"),
    ("date_parse_confidence", "NUMERIC", "OCR", "ocr_results", "date_parse_confidence", "Confidence in date field parsing (0–1)", True, False, "NO_SCALING"),
    ("has_missing_mfg_date", "BOOLEAN", "OCR", "ocr_results", "detected_mfg_text", "Manufacturing date not detected by OCR", True, False, "BINARY"),
    ("has_missing_expiry_date", "BOOLEAN", "OCR", "ocr_results", "detected_expiry_text", "Expiry date not detected by OCR", True, False, "BINARY"),
    ("has_low_ocr_confidence", "BOOLEAN", "OCR", "ocr_results", "overall_confidence", "OCR confidence below 0.70 threshold", True, False, "BINARY"),
    ("data_quality_score", "NUMERIC", "OCR", "ocr_results", "overall_confidence", "Composite data quality score (0–10)", True, False, "STANDARD_SCALE"),
    # Condition features
    ("observed_condition", "TEXT", "CONDITION", "inventory_items", "condition", "Visual condition at intake", True, False, "ORDINAL_ENCODE"),
    ("quality_score", "NUMERIC", "CONDITION", "inventory_items", "quality_score", "Numeric quality score (0–10)", True, False, "STANDARD_SCALE"),
    ("is_damaged", "BOOLEAN", "CONDITION", "inventory_items", "is_damaged", "Item physically damaged at intake", True, False, "BINARY"),
    ("is_spoiled_at_intake", "BOOLEAN", "CONDITION", "inventory_items", "is_spoiled", "Item already spoiled at intake", True, False, "BINARY"),
    # Q10 features
    ("q10_value", "NUMERIC", "Q10", "shelf_life_rules", "q10_value", "Q10 temperature coefficient for category", True, False, "NO_SCALING"),
    ("q10_spoilage_factor", "NUMERIC", "Q10", "shelf_life_rules", "q10_value", "Computed spoilage acceleration factor", True, False, "STANDARD_SCALE"),
    ("q10_estimated_remaining_days", "NUMERIC", "Q10", "shelf_life_rules", "q10_value", "Remaining days adjusted by Q10 model", True, False, "STANDARD_SCALE"),
    # Engineered features
    ("storage_risk_score", "NUMERIC", "ENGINEERED", "DERIVED", "DERIVED", "Composite storage condition risk (0–10)", True, False, "STANDARD_SCALE"),
    ("temperature_risk_score", "NUMERIC", "ENGINEERED", "DERIVED", "DERIVED", "Temperature deviation risk contribution (0–10)", True, False, "STANDARD_SCALE"),
    ("humidity_risk_score", "NUMERIC", "ENGINEERED", "DERIVED", "DERIVED", "Humidity deviation risk contribution (0–10)", True, False, "STANDARD_SCALE"),
    ("freshness_score", "NUMERIC", "ENGINEERED", "DERIVED", "DERIVED", "Inverse of elapsed shelf-life ratio (0–10)", True, False, "STANDARD_SCALE"),
    ("product_perishability_score", "NUMERIC", "ENGINEERED", "DERIVED", "DERIVED", "Category-derived perishability index (0–10)", True, False, "STANDARD_SCALE"),
    ("cold_chain_break_flag", "BOOLEAN", "ENGINEERED", "DERIVED", "DERIVED", "Inferred cold chain integrity failure", True, False, "BINARY"),
    ("opened_penalty_score", "NUMERIC", "ENGINEERED", "DERIVED", "DERIVED", "Shelf-life penalty for opened packaging (0–10)", True, False, "STANDARD_SCALE"),
    ("condition_penalty_score", "NUMERIC", "ENGINEERED", "DERIVED", "DERIVED", "Shelf-life penalty from observed condition (0–10)", True, False, "STANDARD_SCALE"),
    ("final_risk_score", "NUMERIC", "ENGINEERED", "DERIVED", "DERIVED", "Weighted composite final risk score (0–10)", True, False, "STANDARD_SCALE"),
    # Targets
    ("target_remaining_days", "INTEGER", "TARGET", "DERIVED", "DERIVED", "Regression target: predicted remaining usable days", False, True, "NONE"),
    ("target_decision", "TEXT", "TARGET", "DERIVED", "DERIVED", "Classification target: ACCEPTED / PRIORITY_SALE / REJECTED", False, True, "LABEL_ENCODE"),
    ("target_spoilage_risk_level", "TEXT", "TARGET", "DERIVED", "DERIVED", "Spoilage risk level: LOW / MEDIUM / HIGH / CRITICAL", False, True, "ORDINAL_ENCODE"),
    ("target_manual_review_required", "BOOLEAN", "TARGET", "DERIVED", "DERIVED", "Whether human review is recommended", False, True, "BINARY"),
]
