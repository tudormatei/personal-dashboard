import pandas as pd
from pydantic import ValidationError

from app.repositories.bank import insert_bank_records
from app.schemas.categories import (
    CategoryRequest,
    CategoryWordRequest,
    IgnoredPhrases,
)
from app.services.categories import (
    CategoryError,
    assign_word,
    categorize_transactions,
    count_word_matches,
    create_category,
    edit_category,
    get_categories,
    get_uncategorized,
    remove_category,
    save_ignored_phrases,
    suggest_word,
)

from .support import DatabaseTestCase


def request(category, subcategory, *words):
    return CategoryRequest(category=category, subcategory=subcategory, words=words)


def assign(word, category, subcategory):
    return assign_word(
        CategoryWordRequest(word=word, category=category, subcategory=subcategory)
    )


def category_of(description, kind="Card Payment"):
    row = categorize_transactions([{"description": description, "type": kind}]).iloc[0]
    return row["category"], row["subcategory"]


def listed():
    return {
        (c.category, c.subcategory): (c.words, c.transactions)
        for c in get_categories().categories
        if not c.automatic
    }


def add_transactions(*descriptions, kind="Card Payment", start=1):
    insert_bank_records(
        pd.DataFrame(
            {
                "Date": f"2026-05-0{day} 00:00:00",
                "Description": description,
                "Amount": -1,
                "Type": kind,
                "SourceBank": "ING_EUR",
            }
            for day, description in enumerate(descriptions, start)
        )
    )


class CategoriesTest(DatabaseTestCase):
    def find(self, subcategory):
        return next(
            c.id for c in get_categories().categories if c.subcategory == subcategory
        )

    def test_everything_is_other_without_categories(self):
        self.assertEqual(category_of("Lidl"), ("Other", ""))
        self.assertEqual(category_of(None), ("Other", ""))
        self.assertEqual(listed(), {})

    def test_words_match_from_the_start_of_a_word(self):
        create_category(request("Food", "Supermarkets", "lidl", '"ov"', "a.b (c"))
        food = ("Food", "Supermarkets")
        cases = {
            "LIDL 123": food,
            "Pay lidlshop": food,
            "Mylidl": ("Other", ""),
            "OV card": food,
            "Oven": ("Other", ""),
            "a.b (c": food,
            "axb (c": ("Other", ""),
        }
        for description, expected in cases.items():
            with self.subTest(description=description):
                self.assertEqual(category_of(description), expected)

    def test_words_match_with_and_without_accents(self):
        create_category(request("Food", "Cafe", "Café Ană"))
        create_category(request("Travel", "Vacation", "zurich"))
        self.assertEqual(category_of("CAFE ANA 12"), ("Food", "Cafe"))
        self.assertEqual(category_of("Hotel Zürich"), ("Travel", "Vacation"))

        add_transactions("Cafe Ana", "Café Ană")
        self.assertEqual(count_word_matches("cafe ană").transactions, 2)

    def test_the_last_saved_word_wins(self):
        create_category(request("Food", "Supermarkets", "market"))
        create_category(request("Shopping", "Online", "market online"))
        self.assertEqual(category_of("Market online"), ("Shopping", "Online"))

        assign("market", "Food", "Supermarkets")
        self.assertEqual(category_of("Market online"), ("Food", "Supermarkets"))

    def test_assigning_a_word_moves_it(self):
        create_category(request("Food", "Supermarkets", "Lidl", "Spar"))
        assign("lidl", "Bills", "Rent")
        self.assertEqual(
            listed(),
            {("Food", "Supermarkets"): (["Spar"], 0), ("Bills", "Rent"): (["lidl"], 0)},
        )

        assign("lidl", "bills", "rent")
        self.assertEqual(len(listed()), 2)

    def test_counts_transactions(self):
        create_category(request("Food", "Supermarkets", "lidl"))
        add_transactions("Lidl", "Lidl", "Shop")
        self.assertEqual(listed(), {("Food", "Supermarkets"): (["lidl"], 2)})
        self.assertEqual(get_categories().uncategorized, 1)
        for word, matches in {"lidl": 2, "sho": 1, '"sho"': 0}.items():
            with self.subTest(word=word):
                self.assertEqual(count_word_matches(word).transactions, matches)

    def test_counts_matches_that_already_have_a_category(self):
        create_category(request("Food", "Supermarkets", "lidl"))
        add_transactions("Lidl City", "Shop City", "Shop")
        matches = count_word_matches("city")
        self.assertEqual((matches.transactions, matches.categorized), (2, 1))
        self.assertEqual(
            [(t.description, t.category) for t in matches.examples],
            [("Lidl City", "Food"), ("Shop City", "Other")],
        )
        self.assertEqual(count_word_matches("bakery").examples, [])

    def test_suggests_the_shop_or_person(self):
        card = "Cumparare POS Data: 02-05-2026"
        cases = {
            f"SHOP 0315 CITY 2 RO CITY | {card}": "SHOP",
            f"PAY*fit RO CITY | {card}": "PAY*fit",
            f"Musicly P12AB3 SE Stockholm | {card}": "Musicly",
            f"RAIL - 12 RO CITY | {card}": "RAIL",
            "ShopNL*ZG0K83 City": "ShopNL",
            "Transfer to SAM DOE": "SAM DOE",
            "Payment from Sam Doe": "Sam Doe",
            "SAM DE BOER | Description: rent": "SAM DE BOER",
            "Rail Tickets - North": "Rail Tickets",
            "Interest for Jun 5, 2026": "Interest",
            "1 minute": "1 minute",
            None: "",
        }
        for description, word in cases.items():
            with self.subTest(description=description):
                self.assertEqual(suggest_word(description), word)

    def test_groups_transactions_without_a_category(self):
        self.assertEqual(get_uncategorized().groups, [])
        create_category(request("Food", "Supermarkets", "lidl"))
        add_transactions("Lidl", "Cafe", "SHOP 12", "Shop 34")
        self.assertEqual(
            [
                (group.word, [t.description for t in group.transactions])
                for group in get_uncategorized().groups
            ],
            [("Shop", ["Shop 34", "SHOP 12"]), ("Cafe", ["Cafe"])],
        )
        assign("shop", "Shopping", "Stores")
        self.assertEqual([g.word for g in get_uncategorized().groups], ["Cafe"])

    def test_groups_include_every_transaction_their_word_matches(self):
        add_transactions("Rail North", "Rail South", "Rail", "Railway")
        self.assertEqual(
            {g.word: len(g.transactions) for g in get_uncategorized().groups},
            {"Rail": 3, "Railway": 1},
        )

    def test_transfers_have_their_own_category_unless_a_word_matches(self):
        create_category(request("Income", "Salary", "office"))
        for kind in ("Transfer", "Transfer Home'Bank", "Incasare"):
            with self.subTest(kind=kind):
                self.assertEqual(category_of("Sam", kind), ("Transfers", "People"))
                self.assertEqual(category_of("Office", kind), ("Income", "Salary"))

        add_transactions("Transfer to Sam", "Transfer from Sam", kind="Transfer")
        add_transactions("Cafe", start=3)
        self.assertEqual([g.word for g in get_uncategorized().groups], ["Cafe"])
        people = next(c for c in get_categories().categories if c.automatic)
        self.assertEqual((people.subcategory, people.transactions), ("People", 2))

    def test_the_transfers_category_only_takes_words(self):
        people = self.find("People")
        edit_category(people, request("Transfers", "People", "tikkie"))
        self.assertEqual(category_of("Tikkie"), ("Transfers", "People"))
        with self.assertRaises(CategoryError):
            edit_category(people, request("Transfers", "Friends", "tikkie"))
        with self.assertRaises(CategoryError):
            remove_category(people)

    def test_own_transfers_come_before_every_category(self):
        create_category(request("Food", "Supermarkets", "market"))
        add_transactions("Market 1", "Sam Doe Market", "Doe Sam", "Samuel Doe")
        self.assertEqual(get_categories().own_transfers, 0)

        save_ignored_phrases(IgnoredPhrases(phrases=["sam doe"]))
        own = ("Own Transfers", "")
        for description in ("Sam Doe Market", "Doe, Sam", "Säm Doe"):
            with self.subTest(description=description):
                self.assertEqual(category_of(description), own)
        self.assertEqual(category_of("Market 1"), ("Food", "Supermarkets"))
        self.assertEqual(category_of("To EUR", "Exchange"), own)
        self.assertEqual(get_categories().own_transfers, 2)
        self.assertEqual([g.word for g in get_uncategorized().groups], ["Samuel Doe"])

    def test_editing_renames_and_changes_only_the_edited_words(self):
        create_category(request("Food", "Supermarkets", "lidl", "spar"))
        create_category(request("Shopping", "Online", "lidl online"))
        edit_category(
            self.find("Supermarkets"), request("Food", "Groceries", "lidl", "jumbo")
        )
        self.assertEqual(listed()[("Food", "Groceries")], (["jumbo", "lidl"], 0))
        self.assertEqual(category_of("Spar"), ("Other", ""))
        self.assertEqual(category_of("Lidl online"), ("Shopping", "Online"))

    def test_a_failed_edit_changes_nothing(self):
        create_category(request("Food", "Supermarkets", "lidl"))
        create_category(request("Food", "Cafe", "coffee"))
        before = listed()
        with self.assertRaises(CategoryError):
            edit_category(self.find("Cafe"), request("Food", "supermarkets", "tea"))
        with self.assertRaises(CategoryError):
            create_category(request("food", "Cafe", "lidl"))
        self.assertEqual(listed(), before)

    def test_other_is_reserved(self):
        with self.assertRaises(CategoryError):
            create_category(request("other", "Shops"))
        with self.assertRaises(CategoryError):
            create_category(request("own transfers", "Savings"))

    def test_uses_the_existing_spelling_of_a_category(self):
        create_category(request("Food", "Supermarkets"))
        create_category(request("food", "Cafe"))
        self.assertEqual(
            list(listed()), [("Food", "Cafe"), ("Food", "Supermarkets")]
        )

    def test_deleting_frees_the_words(self):
        create_category(request("Food", "Supermarkets", "lidl"))
        category_id = self.find("Supermarkets")
        remove_category(category_id)
        self.assertEqual(listed(), {})
        self.assertEqual(category_of("Lidl"), ("Other", ""))
        self.assertIsNone(remove_category(category_id))
        self.assertIsNone(edit_category(category_id, request("Food", "Cafe")))

    def test_repeated_words_are_stored_once(self):
        create_category(request("Food", "Supermarkets", "lidl", "LIDL ", "spar"))
        self.assertEqual(listed()[("Food", "Supermarkets")], (["LIDL", "spar"], 0))
        self.assertEqual(
            save_ignored_phrases(IgnoredPhrases(phrases=["Wise", "wise"])).phrases,
            ["wise"],
        )

    def test_rejects_words_that_would_match_everything(self):
        for word in ("", " ", "a", '""', "--"):
            with self.subTest(word=word), self.assertRaises(ValidationError):
                request("Food", "Supermarkets", word)
