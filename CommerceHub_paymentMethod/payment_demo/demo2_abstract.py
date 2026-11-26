from abc import ABC, abstractmethod


class PaymentMethod(ABC):
    @abstractmethod
    def pay(self, amount: float) -> str: ...


class CreditCard(PaymentMethod):
    def pay(self, amount: float) -> str:
        return f"Paid ${amount:.2f} with credit card"


class PayPal(PaymentMethod):
    def pay(self, amount: float) -> str:
        return f"Paid ${amount:.2f} with PayPal"


class BrokenMethod(PaymentMethod):
    pass


def checkout(method: PaymentMethod, amount: float) -> None:
    print(method.pay(amount))


if __name__ == "__main__":
    checkout(CreditCard(), 49.99)
    checkout(PayPal(), 15.00)

    # Abstract classes fail at instantiation, not at call time.
    for cls in (PaymentMethod, BrokenMethod):
        try:
            cls()
        except TypeError as e:
            print(f"Error: {e}")
