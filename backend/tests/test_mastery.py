from datetime import date, timedelta

from app.schemas.mastery import (
    ActivityCreateRequest,
    ActivityUpdateRequest,
    LoggedDayUpdateRequest,
    LogHoursRequest,
)
from app.services.mastery import (
    build_milestones,
    calc_progress_pct,
    create_activity,
    edit_activity,
    edit_logged_day,
    get_activities,
    get_activity,
    get_current_level,
    get_next_milestone,
    log_hours,
    remove_activity,
    remove_logged_day,
)

from .support import DatabaseTestCase


class MasteryTest(DatabaseTestCase):
    def create(self, **kwargs):
        return create_activity(ActivityCreateRequest(name="Reading", **kwargs))

    def log(self, activity, hours, days_ago=0):
        return log_hours(
            activity.id,
            LogHoursRequest(
                hours=hours, entry_date=date.today() - timedelta(days=days_ago)
            ),
        )

    def test_starting_hours_count_towards_the_total(self):
        activity = self.create(starting_hours=10, max_hours=100)
        self.assertEqual(activity.total_hours, 10)
        self.assertEqual(activity.stats.progress_pct, 10)
        self.assertEqual(activity.stats.remaining_hours, 90)
        self.assertEqual(activity.history, [])

    def test_logging_the_same_day_adds_up(self):
        activity = self.create()
        self.log(activity, 0.1)
        activity = self.log(activity, 0.2)
        self.assertEqual(activity.total_hours, 0.3)
        self.assertEqual([h.hours for h in activity.history], [0.3])
        self.assertEqual(activity.stats.today_hours, 0.3)

    def test_a_day_has_at_most_24_hours(self):
        activity = self.create()
        self.log(activity, 20)
        with self.assertRaisesRegex(ValueError, "20 already logged"):
            self.log(activity, 5)
        self.assertEqual(self.log(activity, 4).total_hours, 24)

    def test_refuses_a_future_date(self):
        with self.assertRaisesRegex(ValueError, "future"):
            self.log(self.create(), 1, days_ago=-1)

    def test_streak_and_windows(self):
        activity = self.create()
        for days_ago in (1, 2, 4, 6, 7, 29, 30):
            activity = self.log(activity, 1, days_ago=days_ago)
        self.assertEqual(activity.stats.streak_days, 2)
        self.assertEqual(activity.stats.weekly_hours, 4)
        self.assertEqual(activity.stats.monthly_hours, 6)
        self.assertEqual(self.log(activity, 1).stats.streak_days, 3)

    def test_streak_ends_after_a_full_day_without_hours(self):
        activity = self.log(self.create(), 1, days_ago=2)
        self.assertEqual(activity.stats.streak_days, 0)

    def test_deleting_a_day_keeps_the_starting_hours(self):
        activity = self.create(starting_hours=10)
        self.log(activity, 2)
        self.log(activity, 3, days_ago=1)
        activity = remove_logged_day(activity.id, date.today())
        self.assertEqual(activity.total_hours, 13)
        self.assertIsNone(remove_logged_day(activity.id, date.today()))

    def test_editing_a_day_replaces_its_hours(self):
        activity = self.create(starting_hours=10)
        self.log(activity, 5, days_ago=1)
        yesterday = date.today() - timedelta(days=1)
        activity = edit_logged_day(
            activity.id,
            yesterday,
            LoggedDayUpdateRequest(hours=2, entry_date=yesterday),
        )
        self.assertEqual(activity.total_hours, 12)
        self.assertEqual([h.hours for h in activity.history], [2])

    def test_editing_a_day_can_move_it(self):
        activity = self.create()
        self.log(activity, 3, days_ago=2)
        activity = edit_logged_day(
            activity.id,
            date.today() - timedelta(days=2),
            LoggedDayUpdateRequest(hours=3, entry_date=date.today()),
        )
        self.assertEqual(activity.total_hours, 3)
        self.assertEqual(activity.stats.today_hours, 3)
        self.assertEqual(len(activity.history), 1)

    def test_editing_a_day_refuses_a_taken_or_future_date(self):
        activity = self.create()
        self.log(activity, 1)
        self.log(activity, 2, days_ago=1)
        for days_ago, message in ((1, "already has"), (-1, "future")):
            with self.subTest(days_ago=days_ago):
                with self.assertRaisesRegex(ValueError, message):
                    edit_logged_day(
                        activity.id,
                        date.today(),
                        LoggedDayUpdateRequest(
                            hours=1,
                            entry_date=date.today() - timedelta(days=days_ago),
                        ),
                    )
        self.assertEqual(get_activity(activity.id).total_hours, 3)

    def test_editing_a_day_without_hours(self):
        self.assertIsNone(
            edit_logged_day(
                self.create().id,
                date.today(),
                LoggedDayUpdateRequest(hours=1, entry_date=date.today()),
            )
        )

    def test_editing_keeps_the_hours(self):
        activity = self.log(self.create(max_hours=100), 5)
        activity = edit_activity(
            activity.id, ActivityUpdateRequest(name="Books", max_hours=50)
        )
        self.assertEqual(
            (activity.name, activity.total_hours, activity.stats.progress_pct),
            ("Books", 5, 10),
        )

    def test_deleting_an_activity_leaves_the_others(self):
        first, second = self.create(), self.create()
        self.log(first, 1)
        self.log(second, 2)
        self.assertTrue(remove_activity(first.id))
        self.assertEqual([a.total_hours for a in get_activities()], [2])

    def test_unknown_activity(self):
        self.assertIsNone(get_activity(1))
        self.assertIsNone(log_hours(1, LogHoursRequest(hours=1)))
        self.assertIsNone(
            edit_activity(1, ActivityUpdateRequest(name="Books", max_hours=50))
        )
        self.assertFalse(remove_activity(1))

    def test_milestones_rise_to_the_goal(self):
        for max_hours in (1, 8, 100, 1000, 10_000, 100_000):
            with self.subTest(max_hours=max_hours):
                milestones = build_milestones(max_hours)
                hours = [m.hours for m in milestones]
                self.assertEqual(hours, sorted(set(hours)))
                self.assertEqual(
                    (milestones[-1].label, hours[-1]), ("Mastered", max_hours)
                )
                self.assertEqual(
                    len({m.label for m in milestones}), len(milestones)
                )

    def test_level_and_next_milestone(self):
        milestones = build_milestones(1000)
        first, second = milestones[:2]
        middle = (first.hours + second.hours) / 2

        self.assertEqual(get_current_level(0, milestones), "Not started")
        self.assertEqual(get_current_level(first.hours, milestones), first.label)
        upcoming = get_next_milestone(middle, milestones)
        self.assertEqual((upcoming.label, upcoming.progress_pct), (second.label, 50))
        self.assertEqual(get_current_level(1000, milestones), "Mastered")
        self.assertIsNone(get_next_milestone(1000, milestones))

    def test_progress_is_only_full_at_the_goal(self):
        self.assertEqual(calc_progress_pct(999.99, 1000), 99.9)
        self.assertEqual(calc_progress_pct(1000, 1000), 100)
        self.assertEqual(calc_progress_pct(2000, 1000), 100)
