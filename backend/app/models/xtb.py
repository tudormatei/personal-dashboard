from dataclasses import dataclass


@dataclass
class XtbOperation:
    account: str
    id: int
    currency: str
    time: str
    type: str
    symbol: str
    instrument: str
    amount: float
    quantity: float
    price: float

    @property
    def date(self) -> str:
        return self.time[:10]
