# Apple Health
RELEVANT_RECORD_TYPES = {
    "HKQuantityTypeIdentifierBodyMass",
    "HKQuantityTypeIdentifierDietaryEnergyConsumed",
    "HKQuantityTypeIdentifierDietaryProtein",
    "HKQuantityTypeIdentifierDietaryCarbohydrates",
    "HKQuantityTypeIdentifierDietaryFatTotal",
    "HKQuantityTypeIdentifierDietaryFiber",
}
RELEVANT_WORKOUT_TYPES = {
    "HKWorkoutActivityTypeTraditionalStrengthTraining",
}
BODY_MASS_TYPE = "HKQuantityTypeIdentifierBodyMass"
MACRO_TYPES = {
    "calories": "HKQuantityTypeIdentifierDietaryEnergyConsumed",
    "protein": "HKQuantityTypeIdentifierDietaryProtein",
    "carbs": "HKQuantityTypeIdentifierDietaryCarbohydrates",
    "fat": "HKQuantityTypeIdentifierDietaryFatTotal",
    "fiber": "HKQuantityTypeIdentifierDietaryFiber",
}
KCALPERKG = 7700

AVERAGE_DAYS_PER_MONTH = 30.436875

GOAL_LIMITS = {
    "weight": (20, 500),
    "calories": (1, 20000),
    "protein": (1, 2000),
    "carbs": (1, 2000),
    "fat": (1, 2000),
    "fiber": (1, 2000),
}

MIN_TREND_DAYS = 7
MAX_LOGGING_GAP_DAYS = 14
INCOMPLETE_DAY_RATIO = 0.6
MAX_GOAL_DAYS = 3650

MASS_UNITS_KG = {"kg": 1, "g": 0.001, "lb": 0.45359237, "st": 6.35029318}
ENERGY_UNITS_KCAL = {"kcal": 1, "Cal": 1, "kJ": 1 / 4.184}
NUTRIENT_UNITS = {"g": 1, "mg": 0.001, "oz": 28.349523125}
DURATION_UNITS_MIN = {"min": 1, "s": 1 / 60, "hr": 60}
