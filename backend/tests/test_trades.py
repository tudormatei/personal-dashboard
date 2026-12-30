import unittest

from app.services.trades import build_trades, remove_cancelled_funds


def fill(time, quantity, price, cash, commission=0, side="BUY", symbol="VUAA"):
    return {
        "@dateTime": f"20260401;{time}",
        "@tradeDate": "20260401",
        "@quantity": quantity,
        "@tradePrice": price,
        "@ibCommission": commission,
        "@buySell": side,
        "@netCash": cash,
        "@symbol": symbol,
    }


def fund(code, amount, symbol="VUAA"):
    return {"activityCode": code, "amount": amount, "symbol": symbol}


class TradesTest(unittest.TestCase):
    def test_currency_conversions_are_not_trades(self):
        conversion = fill("112653", -187, 1.17, 0, side="SELL", symbol="EUR.USD")
        trades = build_trades([conversion, fill("112700", 1, 100, -100, symbol="BRK B")])
        self.assertEqual([t["symbol"] for t in trades], ["BRK B"])

    def test_fills_of_one_order_are_shown_together(self):
        [trade] = build_trades(
            [fill("030540", 1, 99, -99), fill("030424", 3, 99.4, -301.2, -3)]
        )
        self.assertEqual(
            trade,
            {
                "date": "2026-04-01",
                "quantity": 4,
                "tradePrice": 99.3,
                "ibCommission": -3,
                "buySell": "BUY",
                "netCash": -400.2,
                "symbol": "VUAA",
            },
        )

    def test_different_orders_stay_apart(self):
        first = fill("112246", 1, 108, -108)
        others = {
            "listing in another currency": fill("112250", 1, 127, -127),
            "later order": fill("112653", 1, 108, -108),
            "sale": fill("112250", -1, 108, 108, side="SELL"),
            "symbol": fill("112250", 1, 108, -108, symbol="CSPX"),
        }
        for name, other in others.items():
            with self.subTest(name=name):
                self.assertEqual(len(build_trades([first, other])), 2)

    def test_a_corrected_trade_is_shown_once_with_its_commission(self):
        [trade] = build_trades(
            [
                fill("112107", 2.5, 120, -303, -3),
                fill("112107", -2.5, 120, 300, side="BUY (Ca.)"),
                fill("112107", 2.5, 120, -300),
            ]
        )
        self.assertEqual(
            (trade["quantity"], trade["ibCommission"], trade["netCash"]),
            (2.5, -3, -303),
        )

    def test_a_cancellation_without_its_trade_stays_visible(self):
        [trade] = build_trades([fill("112107", -1, 100, 100, side="BUY (Ca.)")])
        self.assertEqual(trade["buySell"], "BUY (Ca.)")

    def test_a_corrected_trade_moves_money_once(self):
        funds = [fund("BUY", -351), fund("CA", 346), fund("BUY", -346)]
        self.assertEqual(remove_cancelled_funds(funds), [fund("BUY", -351)])
        self.assertEqual(remove_cancelled_funds([fund("CA", 5)]), [fund("CA", 5)])
