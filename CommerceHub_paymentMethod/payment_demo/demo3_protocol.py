from typing import Protocol, runtime_checkable


@runtime_checkable
class PaymentMethod(Protocol):
    def pay(self, amount: float) -> str: ...


# No inheritance needed: matching the method signature is enough.
class CreditCard:
    def pay(self, amount: float) -> str:
        return f"Paid ${amount:.2f} with credit card"


class CryptoWallet:
    def pay(self, amount: float) -> str:
        return f"Paid ${amount:.2f} with crypto"


class GiftCard:
    def redeem(self, amount: float) -> str:
        return f"Redeemed ${amount:.2f} from gift card"


def checkout(method: PaymentMethod, amount: float) -> None:
    print(method.pay(amount))


if __name__ == "__main__":
    checkout(CreditCard(), 49.99)
    checkout(CryptoWallet(), 120.00)

    for obj in (CreditCard(), CryptoWallet(), GiftCard()):
        print(f"{type(obj).__name__} is PaymentMethod: {isinstance(obj, PaymentMethod)}")
