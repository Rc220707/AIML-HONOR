from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Dict, Type
import hashlib
import random


class PaymentGatewayError(Exception):
    """Raised when a simulated gateway cannot process a payment."""


class PaymentStrategy(ABC):
    @abstractmethod
    def authorize(self, amount: float, token: str) -> dict:
        """Authorize a simulated payment using a token, never raw credentials."""


class CardStrategy(PaymentStrategy):
    def authorize(self, amount: float, token: str) -> dict:
        if not token or not token.startswith("tok_"):
            raise PaymentGatewayError("Card payment requires a simulated tok_ token.")
        return {"method": "CARD", "authorization_id": _auth_id(token, amount)}


class UPIStrategy(PaymentStrategy):
    def authorize(self, amount: float, token: str) -> dict:
        if not token or not token.startswith("upi_demo_"):
            raise PaymentGatewayError("UPI payment requires a simulated upi_demo_ token.")
        return {"method": "UPI", "authorization_id": _auth_id(token, amount)}


def _auth_id(token: str, amount: float) -> str:
    return hashlib.sha256(f"{token}:{amount:.2f}".encode()).hexdigest()[:14].upper()


class PaymentGateway(ABC):
    name = "abstract"

    @abstractmethod
    def process(self, amount: float, strategy: PaymentStrategy, token: str) -> dict:
        pass


class StripeMockGateway(PaymentGateway):
    name = "stripe_mock"

    def process(self, amount: float, strategy: PaymentStrategy, token: str) -> dict:
        if amount <= 0:
            raise PaymentGatewayError("Amount must be greater than zero.")
        result = strategy.authorize(amount, token)
        # Deterministic pseudo-decision: suitable for repeatable demonstrations.
        digest = int(hashlib.sha256(token.encode()).hexdigest()[:4], 16)
        success = (digest % 10) != 0
        if not success:
            raise PaymentGatewayError("Simulated Stripe gateway decline.")
        return {**result, "gateway": self.name, "status": "SUCCESS"}


class RazorpayMockGateway(PaymentGateway):
    name = "razorpay_mock"

    def process(self, amount: float, strategy: PaymentStrategy, token: str) -> dict:
        if amount <= 0:
            raise PaymentGatewayError("Amount must be greater than zero.")
        result = strategy.authorize(amount, token)
        digest = int(hashlib.sha256((token + "razorpay").encode()).hexdigest()[:4], 16)
        success = (digest % 12) != 0
        if not success:
            raise PaymentGatewayError("Simulated Razorpay gateway decline.")
        return {**result, "gateway": self.name, "status": "SUCCESS"}


class PaymentGatewayFactory(ABC):
    @abstractmethod
    def create_gateway(self) -> PaymentGateway:
        pass


class StripeFactory(PaymentGatewayFactory):
    def create_gateway(self) -> PaymentGateway:
        return StripeMockGateway()


class RazorpayFactory(PaymentGatewayFactory):
    def create_gateway(self) -> PaymentGateway:
        return RazorpayMockGateway()


FACTORIES: Dict[str, Type[PaymentGatewayFactory]] = {
    "stripe": StripeFactory,
    "razorpay": RazorpayFactory,
}

STRATEGIES: Dict[str, PaymentStrategy] = {
    "card": CardStrategy(),
    "upi": UPIStrategy(),
}


def route_payment(gateway_name: str, method: str, amount: float, token: str) -> dict:
    """Route a simulated payment using Abstract Factory + Strategy patterns."""
    try:
        factory_cls = FACTORIES[gateway_name.lower()]
        strategy = STRATEGIES[method.lower()]
    except KeyError as exc:
        raise PaymentGatewayError(f"Unsupported gateway or method: {exc.args[0]}") from exc
    return factory_cls().create_gateway().process(float(amount), strategy, token)
