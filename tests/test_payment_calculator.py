from payment_calculator import calculate_payment


def test_calculate_payment_basic():
    result = calculate_payment("2010-06-15")
    assert isinstance(result, dict)
    for key in ("next_due", "amount", "status", "year"):
        assert key in result
    assert isinstance(result["amount"], float)


def test_calculate_payment_invalid_date():
    result = calculate_payment("invalid-date")
    assert result["next_due"] is None
