import pytest
from src.payment_fraud.gateways import route_payment, PaymentGatewayError


def test_card_payment_routes():
    result = route_payment("stripe", "card", 250.0, "tok_test_123")
    assert result["gateway"] == "stripe_mock"
    assert result["method"] == "CARD"
    assert result["status"] == "SUCCESS"


def test_invalid_method_raises():
    with pytest.raises(PaymentGatewayError):
        route_payment("stripe", "cash", 100, "tok_test")


def test_invalid_token_raises():
    with pytest.raises(PaymentGatewayError):
        route_payment("razorpay", "upi", 100, "wrong_token")
