import io
import zipfile
from datetime import date, timedelta

from app.services.health import (
    InvalidHealthExportError,
    estimate_maintenance,
    get_goals,
    get_health_coverage,
    get_macros_stats,
    get_weight_stats,
    get_workout_stats,
    process_health_file,
    remove_goal,
    set_goal,
)

from .support import (
    DatabaseTestCase,
    calories,
    health_export,
    health_record,
    import_health,
    weight,
    workout,
)

START = date(2025, 1, 1)


def day(offset: int) -> str:
    return (START + timedelta(days=offset)).isoformat()


class HealthImportTest(DatabaseTestCase):
    def daily_calories(self):
        stats = get_macros_stats(None, None, "7")
        return {entry["date"][:10]: entry["value"] for entry in stats["calories"]["daily"]}

    def test_summer_midnight_stays_on_its_own_day(self):
        import_health(
            calories("2025-09-21", 2000, time="23:00:00 +0100"),
            calories("2025-09-22", 2100, time="10:04:00 +0100"),
            calories("2025-12-01", 2200, time="00:00:00 +0100"),
        )
        self.assertEqual(self.daily_calories(), {"2025-09-22": 4100, "2025-12-01": 2200})

    def test_converts_units(self):
        import_health(
            weight("2025-01-01", 176.37, unit="lb"),
            calories("2025-01-01", 4184, unit="kJ"),
            health_record("DietaryProtein", "2025-01-01", 50000, "mg"),
            workout("2025-01-01", 1.5, unit="hr"),
        )
        macros = get_macros_stats(None, None, "7")
        self.assertEqual(get_weight_stats(None, None, "7")[0]["value"], 80)
        self.assertEqual(macros["calories"]["summary"]["total"], 1000)
        self.assertEqual(macros["protein"]["summary"]["total"], 50)
        self.assertEqual(get_workout_stats(None, None)["total_duration_min"], 90)

    def test_refuses_unknown_units(self):
        with self.assertRaisesRegex(InvalidHealthExportError, "Unsupported unit 'kg'"):
            import_health(calories("2025-01-01", 5, unit="kg"))

    def test_counts_a_meal_logged_by_two_apps_once(self):
        import_health(
            calories("2025-01-01", 600, source="A"),
            calories("2025-01-01", 600, source="A"),
            calories("2025-01-01", 600, source="B", time="09:00:00 +0100"),
            calories("2025-01-01", 150, source="B"),
            calories("2025-01-02", 600, source="B"),
        )
        self.assertEqual(self.daily_calories(), {"2025-01-01": 1350, "2025-01-02": 600})

    def test_replaces_data_with_a_newer_export(self):
        import_health(weight("2025-01-01", 80))
        result = import_health(weight("2025-01-01", 81), weight("2025-01-02", 82))
        self.assertEqual(result, {"imported": 2})
        self.assertEqual(
            [w["value"] for w in get_weight_stats(None, None, "7")], [81, 82]
        )

    def test_keeps_existing_data_when_an_export_is_older_or_incomplete(self):
        import_health(weight("2025-02-01", 80), workout("2025-02-01"))
        before = get_health_coverage()
        exports = {
            "ends on 2025-01-01": (weight("2025-01-01", 80), workout("2025-01-01")),
            "no weight data": (workout("2025-03-01"),),
            "No supported health records": (),
        }
        for message, elements in exports.items():
            with self.subTest(message=message):
                with self.assertRaisesRegex(InvalidHealthExportError, message):
                    import_health(*elements)
                self.assertEqual(get_health_coverage(), before)

    def test_reads_the_export_inside_a_zip(self):
        archive = io.BytesIO()
        with zipfile.ZipFile(archive, "w") as z:
            z.writestr("export/export.xml", health_export(weight(day(0), 80)).read())
            z.writestr("export/export_cda.xml", "x" * 5000)
        archive.seek(0)
        self.assertEqual(process_health_file(archive), {"imported": 1})

    def test_refuses_damaged_files(self):
        for content in (b"<HealthData>", b"not xml", b"PK damaged"):
            with self.subTest(content=content):
                with self.assertRaises(InvalidHealthExportError):
                    process_health_file(io.BytesIO(content))


class WeightAndMacrosTest(DatabaseTestCase):
    def test_no_data(self):
        self.assertIsNone(get_weight_stats(None, None, "7"))
        self.assertIsNone(get_macros_stats(None, None, "7"))
        self.assertIsNone(get_workout_stats(None, None))
        self.assertIsNone(estimate_maintenance(None, None))

    def test_moving_average_uses_days_before_the_range(self):
        import_health(*[weight(day(i), 80 + i) for i in range(10)])
        everything = get_weight_stats(None, None, "7")
        self.assertEqual([e["ma7"] for e in everything[:7]], [None] * 6 + [83])

        last_day = get_weight_stats(day(9), day(9), "7")
        self.assertEqual([(e["value"], e["ma7"]) for e in last_day], [(89, 86)])

    def test_averages_weigh_ins_and_sums_meals_of_a_day(self):
        import_health(
            weight(day(0), 80),
            weight(day(0), 82),
            calories(day(0), 500),
            calories(day(0), 700),
            calories(day(1), 1000),
        )
        self.assertEqual(get_weight_stats(None, None, "7")[0]["value"], 81)
        self.assertEqual(
            get_macros_stats(None, None, "7")["calories"]["summary"],
            {
                "total": 2200,
                "average_per_day": 1100,
                "min_per_day": 1000,
                "max_per_day": 1200,
                "std_dev": 141,
            },
        )


class GoalsTest(DatabaseTestCase):
    def test_there_are_no_goals_by_default(self):
        self.assertEqual(get_goals().model_dump(exclude_none=True), {})

    def test_goal_is_replaced_and_survives_an_import(self):
        set_goal("protein", 150)
        set_goal("protein", 160.5)
        import_health(weight(day(0), 80))
        self.assertEqual(get_goals().protein, 160.5)

    def test_removing_a_goal_keeps_the_others(self):
        set_goal("calories", 2500)
        set_goal("protein", 150)
        goals = remove_goal("protein")
        self.assertIsNone(goals.protein)
        self.assertEqual(goals.calories, 2500)

    def test_goal_out_of_range_is_rejected(self):
        for metric, value in [
            ("weight", 19),
            ("weight", 501),
            ("calories", 0),
            ("protein", -5),
            ("protein", float("nan")),
        ]:
            with self.subTest(metric=metric, value=value):
                with self.assertRaises(ValueError):
                    set_goal(metric, value)
        self.assertEqual(get_goals().model_dump(exclude_none=True), {})


class MaintenanceTest(DatabaseTestCase):
    def estimate(self, weights, meals=()):
        import_health(
            *[weight(day(i), value) for i, value in weights],
            *[calories(day(i), value) for i, value in meals],
        )
        return estimate_maintenance(None, None)

    def test_weight_gain_and_goal_date(self):
        set_goal("weight", 85)
        metrics = self.estimate([(i, 75 + i * 0.05) for i in range(60)])[
            "weight_metrics"
        ]
        self.assertEqual(metrics["start_weight"], 75)
        self.assertEqual(metrics["current_weight"], 78)
        self.assertEqual(metrics["kg_per_week"], 0.35)
        self.assertEqual(metrics["progress_pct"], 30)
        self.assertEqual(
            metrics["estimated_goal_date"], START + timedelta(days=59 + 140)
        )

    def test_goal_date_is_missing_without_a_usable_trend(self):
        trends = {"losing": -0.1, "flat": 0, "barely gaining": 0.00001}
        for name, step in trends.items():
            with self.subTest(name=name):
                self.setUp()
                set_goal("weight", 85)
                metrics = self.estimate([(i, 80 + i * step) for i in range(20)])[
                    "weight_metrics"
                ]
                self.assertIsNone(metrics["estimated_goal_date"])

    def test_goal_reached(self):
        set_goal("weight", 85)
        metrics = self.estimate([(i, 84 + i * 0.08) for i in range(20)])[
            "weight_metrics"
        ]
        self.assertEqual(metrics["progress_pct"], 100)
        self.assertEqual(metrics["estimated_goal_date"], START + timedelta(days=19))

    def test_start_and_current_weight_match_the_chart(self):
        metrics = self.estimate([(0, 80.34), (3, 82), (6, 79), (9, 80.86)])[
            "weight_metrics"
        ]
        chart = get_weight_stats(None, None, "7")
        self.assertEqual(metrics["start_weight"], chart[0]["value"])
        self.assertEqual(metrics["current_weight"], chart[-1]["value"])
        self.assertEqual(metrics["total_weight_change"], 0.6)

    def test_starting_at_the_goal_and_moving_away_is_not_reaching_it(self):
        set_goal("weight", 85)
        metrics = self.estimate([(i, 85 - i * 0.1) for i in range(20)])[
            "weight_metrics"
        ]
        self.assertEqual(metrics["progress_pct"], 0)
        self.assertIsNone(metrics["estimated_goal_date"])

    def test_without_a_goal_there_is_no_progress(self):
        set_goal("weight", 85)
        remove_goal("weight")
        metrics = self.estimate([(i, 75 + i * 0.05) for i in range(60)])[
            "weight_metrics"
        ]
        self.assertEqual((metrics["start_weight"], metrics["current_weight"]), (75, 78))
        for field in ("goal_weight", "progress_pct", "estimated_goal_date"):
            self.assertIsNone(metrics[field])

    def test_goal_weight_can_be_changed(self):
        set_goal("weight", 80)
        metrics = self.estimate([(i, 75 + i * 0.05) for i in range(60)])[
            "weight_metrics"
        ]
        self.assertEqual(metrics["goal_weight"], 80)
        self.assertEqual(metrics["progress_pct"], 60)
        self.assertEqual(
            metrics["estimated_goal_date"], START + timedelta(days=59 + 40)
        )

    def test_goal_weight_can_be_below_the_start(self):
        set_goal("weight", 78.5)
        metrics = self.estimate([(i, 85 - i * 0.1) for i in range(40)])[
            "weight_metrics"
        ]
        self.assertGreater(metrics["progress_pct"], 0)
        self.assertGreater(metrics["estimated_goal_date"], START + timedelta(days=39))

    def test_maintenance_ignores_half_logged_days(self):
        metrics = self.estimate(
            [(i, 75 + i * 0.05) for i in range(60)],
            [(i, 2800 if i % 10 else 300) for i in range(60)],
        )["calorie_metrics"]
        self.assertEqual(
            metrics,
            {"estimated_maintenance_calories": 2415, "avg_daily_calories": 2800},
        )

    def test_maintenance_does_not_bridge_a_logging_gap(self):
        metrics = self.estimate(
            [(i, 80 + i * 0.1) for i in range(30)]
            + [(200 + i, 70 - i * 0.1) for i in range(30)],
            [(i, 3000) for i in range(30)] + [(200 + i, 2000) for i in range(30)],
        )["calorie_metrics"]
        self.assertEqual(
            metrics,
            {"estimated_maintenance_calories": 2500, "avg_daily_calories": 2500},
        )

    def test_maintenance_needs_enough_data(self):
        self.assertIsNone(self.estimate([(0, 80), (1, 81)], [(0, 2000)])["calorie_metrics"])


class WorkoutTest(DatabaseTestCase):
    def test_includes_weeks_and_months_without_workouts(self):
        import_health(workout("2025-12-22"), workout("2026-02-02"))
        stats = get_workout_stats(None, None)
        self.assertEqual(
            stats["sessions_per_week"],
            {
                "2025-W52": 1,
                "2026-W1": 0,
                "2026-W2": 0,
                "2026-W3": 0,
                "2026-W4": 0,
                "2026-W5": 0,
                "2026-W6": 1,
            },
        )
        self.assertEqual(
            stats["sessions_per_month"], {"2025-12": 1, "2026-01": 0, "2026-02": 1}
        )

    def test_totals_and_weekdays(self):
        import_health(
            workout("2026-01-05", 60), workout("2026-01-05", 30), workout("2026-01-06", 90)
        )
        stats = get_workout_stats(None, None)
        self.assertEqual(stats["total_sessions"], 3)
        self.assertEqual(stats["total_duration_min"], 180)
        self.assertEqual(stats["avg_session_duration_min"], 60)
        self.assertEqual(stats["longest_session_min"], 90)
        self.assertEqual([d["duration"] for d in stats["daily_stats"]], [90, 90])
        self.assertEqual(stats["sessions_per_weekday"]["Monday"], 2)
        self.assertEqual(stats["sessions_per_weekday"]["Sunday"], 0)

    def test_streak_survives_one_rest_day_but_not_two(self):
        import_health(*[workout(day(i)) for i in (0, 1, 3, 6, 7)])
        self.assertEqual(get_workout_stats(None, None)["longest_streak_days"], 4)
