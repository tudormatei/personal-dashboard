import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from zoneinfo import ZoneInfo

from app.repositories import bank, categories, health, mastery, salary, xtb
from app.services.health import process_health_file

HEALTH_TYPE = "HKQuantityTypeIdentifier"
WORKOUT_TYPE = "HKWorkoutActivityTypeTraditionalStrengthTraining"


class DatabaseTestCase(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        database = Path(directory.name) / "test.sqlite3"

        patchers = [
            patch.object(repository, "DB_PATH", database)
            for repository in (bank, categories, health, mastery, salary, xtb)
        ]
        patchers.append(
            patch("app.services.health.TIMEZONE", ZoneInfo("Europe/Amsterdam"))
        )
        for patcher in patchers:
            patcher.start()
            self.addCleanup(patcher.stop)

        bank.init_bank_table()
        categories.init_category_tables()
        health.init_health_tables()
        mastery.init_mastery_tables()
        salary.init_salary_tables()
        xtb.init_xtb_table()


def health_record(
    record_type: str,
    day: str,
    value: float,
    unit: str,
    time: str = "08:00:00 +0100",
    source: str = "App",
) -> str:
    return (
        f'<Record type="{HEALTH_TYPE}{record_type}" sourceName="{source}" '
        f'unit="{unit}" startDate="{day} {time}" value="{value}"/>'
    )


def weight(day: str, value: float, **kwargs) -> str:
    return health_record("BodyMass", day, value, kwargs.pop("unit", "kg"), **kwargs)


def calories(day: str, value: float, **kwargs) -> str:
    return health_record(
        "DietaryEnergyConsumed", day, value, kwargs.pop("unit", "kcal"), **kwargs
    )


def workout(day: str, duration: float = 60, unit: str = "min") -> str:
    return (
        f'<Workout workoutActivityType="{WORKOUT_TYPE}" duration="{duration}" '
        f'durationUnit="{unit}" startDate="{day} 10:00:00 +0100" '
        f'endDate="{day} 11:00:00 +0100"/>'
    )


def health_export(*elements: str) -> io.BytesIO:
    return io.BytesIO(f"<HealthData>{''.join(elements)}</HealthData>".encode())


def import_health(*elements: str) -> dict:
    return process_health_file(health_export(*elements))
