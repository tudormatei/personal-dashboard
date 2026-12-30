from datetime import date, timedelta

from app.constants.salary import DEFAULT_SALARY
from app.schemas.salary import (
    CreateExpenseRequest,
    CreateMonthRequest,
    UpdateCategoryRequest,
    UpdateExpenseRequest,
    UpdateMonthRequest,
)
from app.services.salary import (
    create_salary_expense,
    create_salary_month,
    get_current_salary_month,
    get_salary_month_by_id,
    get_salary_month_history,
    remove_salary_expense,
    remove_salary_month,
    update_salary_expense,
    update_salary_month,
)

from .support import DatabaseTestCase


class SalaryTest(DatabaseTestCase):
    def create(self, label):
        return create_salary_month(CreateMonthRequest(label=label))

    def update(self, state, categories, **kwargs):
        return update_salary_month(
            state.month.id,
            UpdateMonthRequest(
                label=kwargs.get("label", state.month.label),
                salary=kwargs.get("salary", 2000),
                currency="eur",
                categories=[
                    UpdateCategoryRequest(id=id, name=name, percentage=percentage)
                    for id, name, percentage in categories
                ],
            ),
        )

    def budget(self, label="January"):
        return self.update(self.create(label), [(None, "Rent", 50), (None, "Food", 20)])

    def spend(self, category, amount, **kwargs):
        return create_salary_expense(
            category.id, CreateExpenseRequest(amount=amount, **kwargs)
        )

    def change(self, expense, **kwargs):
        values = {
            "category_id": expense.categoryId,
            "amount": expense.amount,
            "expense_date": expense.date.date(),
        }
        return update_salary_expense(
            expense.id, UpdateExpenseRequest(**{**values, **kwargs})
        )

    def test_no_months(self):
        self.assertIsNone(get_current_salary_month())
        self.assertIsNone(get_salary_month_by_id(1))
        self.assertEqual(get_salary_month_history(), [])
        self.assertFalse(remove_salary_month(1))
        self.assertFalse(remove_salary_expense(1))
        self.assertIsNone(create_salary_expense(1, CreateExpenseRequest(amount=1)))

    def test_first_month_uses_the_defaults(self):
        state = self.create("January")
        self.assertEqual(state.month.salary, DEFAULT_SALARY)
        self.assertEqual(state.categories, [])

    def test_allocates_the_salary(self):
        state = self.budget()
        self.assertEqual(
            [(c.name, c.allocated, c.spent) for c in state.categories],
            [("Rent", 1000, 0), ("Food", 400, 0)],
        )
        self.assertEqual(state.month.currency, "EUR")

    def test_new_month_copies_the_budget_without_the_expenses(self):
        january = self.budget()
        self.spend(january.categories[0], 900)
        february = self.create("February")

        self.assertEqual(
            [(c.name, c.allocated, c.spent) for c in february.categories],
            [("Rent", 1000, 0), ("Food", 400, 0)],
        )
        self.assertEqual(february.expenses, [])
        self.assertEqual(
            [(m.label, m.is_current, m.total_spent) for m in get_salary_month_history()],
            [("February", True, 0), ("January", False, 900)],
        )

    def test_new_month_skips_an_empty_month_when_copying_categories(self):
        self.budget()
        self.update(self.create("February"), [], salary=3000)
        march = self.create("March")
        self.assertEqual([c.allocated for c in march.categories], [1500, 600])

    def test_labels_are_unique(self):
        january = self.budget()
        with self.assertRaisesRegex(ValueError, "already exists"):
            self.create("JANUARY")
        self.assertIsNotNone(self.update(january, [], label="january"))

    def test_changing_the_budget_keeps_what_was_spent(self):
        state = self.budget()
        rent, food = state.categories
        self.spend(rent, 100)
        self.spend(food, 30)
        state = self.update(
            state, [(rent.id, "Housing", 40), (None, "Fun", 10)], salary=1000
        )
        self.assertEqual(
            [(c.name, c.allocated, c.spent) for c in state.categories],
            [("Housing", 400, 100), ("Fun", 100, 0)],
        )
        self.assertEqual([e.amount for e in state.expenses], [100])
        self.assertEqual(state.month.total_spent, 100)

    def test_refuses_an_invalid_budget(self):
        state = self.budget()
        rent = state.categories[0]
        cases = {
            "exceeds 100%": [(None, "A", 60), (None, "B", 40.01)],
            "must be unique": [(None, "Rent", 10), (None, "RENT", 10)],
            "changed since": [(rent.id, "A", 10), (rent.id, "B", 10)],
            "reload the page": [(999, "A", 10)],
        }
        for message, categories in cases.items():
            with self.subTest(message=message):
                with self.assertRaisesRegex(ValueError, message):
                    self.update(state, categories)
                self.assertEqual(get_current_salary_month(), state)

    def test_accepts_exactly_one_hundred_percent(self):
        thirds = [(None, "A", 33.3), (None, "B", 33.3), (None, "C", 33.4)]
        self.assertEqual(len(self.update(self.create("May"), thirds).categories), 3)

    def test_expenses_add_up_and_can_be_removed(self):
        rent = self.budget().categories[0]
        first = self.spend(rent, 0.1)
        self.spend(rent, 0.2)
        self.assertAlmostEqual(get_current_salary_month().categories[0].spent, 0.3)

        self.assertTrue(remove_salary_expense(first.id))
        self.assertEqual(get_current_salary_month().categories[0].spent, 0.2)
        self.assertFalse(remove_salary_expense(first.id))

    def test_expenses_keep_their_date(self):
        rent = self.budget().categories[0]
        yesterday = date.today() - timedelta(days=1)
        self.spend(rent, 5, expense_date=yesterday)
        self.spend(rent, 6)

        self.assertEqual(
            [(e.amount, e.date.date()) for e in get_current_salary_month().expenses],
            [(6, date.today()), (5, yesterday)],
        )

    def test_expenses_cannot_be_in_the_future(self):
        rent = self.budget().categories[0]
        tomorrow = date.today() + timedelta(days=1)
        with self.assertRaisesRegex(ValueError, "future"):
            self.spend(rent, 5, expense_date=tomorrow)
        expense = self.spend(rent, 5)
        with self.assertRaisesRegex(ValueError, "future"):
            self.change(expense, expense_date=tomorrow)
        self.assertEqual(get_current_salary_month().expenses, [expense])

    def test_changing_an_expense_moves_what_was_spent(self):
        rent, food = self.budget().categories
        expense = self.spend(rent, 100)
        self.spend(rent, 1)
        yesterday = date.today() - timedelta(days=1)

        changed = self.change(
            expense, category_id=food.id, amount=40, expense_date=yesterday
        )

        self.assertEqual(changed.categoryName, "Food")
        self.assertEqual(changed.date, expense.date - timedelta(days=1))
        state = get_current_salary_month()
        self.assertEqual([c.spent for c in state.categories], [1, 40])
        self.assertEqual(state.expenses[-1], changed)

    def test_an_expense_stays_in_its_month(self):
        expense = self.spend(self.budget().categories[0], 100)
        february = self.create("February")
        for category_id in (february.categories[0].id, 999):
            with self.assertRaisesRegex(ValueError, "same month"):
                self.change(expense, category_id=category_id)
        expense.id = 999
        self.assertIsNone(self.change(expense))

    def test_past_months_only_accept_expense_changes(self):
        january = self.budget()
        expense = self.spend(january.categories[0], 100)
        february = self.create("February")

        self.assertIsNone(self.update(january, []))
        self.change(expense, amount=90)
        late = self.spend(january.categories[0], 5)
        self.assertEqual(get_salary_month_by_id(january.month.id).month.total_spent, 95)

        self.assertTrue(remove_salary_expense(late.id))
        self.assertEqual(get_salary_month_by_id(january.month.id).month.total_spent, 90)
        self.assertEqual(get_current_salary_month(), february)

    def test_deleting_the_current_month_reopens_the_previous_one(self):
        january = self.budget()
        february = self.create("February")
        self.assertTrue(remove_salary_month(february.month.id))
        self.assertEqual(get_current_salary_month().month.id, january.month.id)
        self.assertEqual(len(get_current_salary_month().categories), 2)
