from risk_rules import label_risk, score_transaction


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def base_tx(**overrides):
    """Return a low-risk baseline transaction, overriding any fields supplied."""
    tx = {
        "device_risk_score": 10,
        "is_international": 0,
        "amount_usd": 50,
        "velocity_24h": 1,
        "failed_logins_24h": 0,
        "prior_chargebacks": 0,
    }
    tx.update(overrides)
    return tx


# ---------------------------------------------------------------------------
# label_risk thresholds
# ---------------------------------------------------------------------------

def test_label_risk_low():
    assert label_risk(0) == "low"
    assert label_risk(29) == "low"

def test_label_risk_medium():
    assert label_risk(30) == "medium"
    assert label_risk(59) == "medium"

def test_label_risk_high():
    assert label_risk(60) == "high"
    assert label_risk(100) == "high"


# ---------------------------------------------------------------------------
# score_transaction — score is always clamped to [0, 100]
# ---------------------------------------------------------------------------

def test_score_never_below_zero():
    assert score_transaction(base_tx()) >= 0

def test_score_never_above_100():
    tx = base_tx(
        device_risk_score=90,
        is_international=1,
        amount_usd=2000,
        velocity_24h=10,
        failed_logins_24h=10,
        prior_chargebacks=5,
    )
    assert score_transaction(tx) <= 100


# ---------------------------------------------------------------------------
# Device risk score
# ---------------------------------------------------------------------------

def test_high_device_risk_raises_score():
    low = score_transaction(base_tx(device_risk_score=10))
    high = score_transaction(base_tx(device_risk_score=75))
    assert high > low

def test_high_device_risk_adds_25():
    baseline = score_transaction(base_tx(device_risk_score=10))
    risky    = score_transaction(base_tx(device_risk_score=70))
    assert risky - baseline == 25

def test_medium_device_risk_adds_10():
    baseline = score_transaction(base_tx(device_risk_score=10))
    medium   = score_transaction(base_tx(device_risk_score=40))
    assert medium - baseline == 10


# ---------------------------------------------------------------------------
# International flag
# ---------------------------------------------------------------------------

def test_international_raises_score():
    domestic      = score_transaction(base_tx(is_international=0))
    international = score_transaction(base_tx(is_international=1))
    assert international > domestic

def test_international_adds_15():
    domestic      = score_transaction(base_tx(is_international=0))
    international = score_transaction(base_tx(is_international=1))
    assert international - domestic == 15


# ---------------------------------------------------------------------------
# Transaction amount
# ---------------------------------------------------------------------------

def test_large_amount_adds_risk():
    assert score_transaction(base_tx(amount_usd=1200)) >= 25

def test_large_amount_adds_25():
    baseline = score_transaction(base_tx(amount_usd=50))
    large    = score_transaction(base_tx(amount_usd=1000))
    assert large - baseline == 25

def test_medium_amount_adds_10():
    baseline = score_transaction(base_tx(amount_usd=50))
    medium   = score_transaction(base_tx(amount_usd=500))
    assert medium - baseline == 10


# ---------------------------------------------------------------------------
# Velocity (transactions in last 24 h)
# ---------------------------------------------------------------------------

def test_high_velocity_raises_score():
    low_vel  = score_transaction(base_tx(velocity_24h=1))
    high_vel = score_transaction(base_tx(velocity_24h=6))
    assert high_vel > low_vel

def test_high_velocity_adds_20():
    baseline = score_transaction(base_tx(velocity_24h=1))
    high_vel = score_transaction(base_tx(velocity_24h=6))
    assert high_vel - baseline == 20

def test_medium_velocity_adds_5():
    baseline = score_transaction(base_tx(velocity_24h=1))
    med_vel  = score_transaction(base_tx(velocity_24h=3))
    assert med_vel - baseline == 5


# ---------------------------------------------------------------------------
# Failed logins
# ---------------------------------------------------------------------------

def test_many_failed_logins_raises_score():
    none = score_transaction(base_tx(failed_logins_24h=0))
    many = score_transaction(base_tx(failed_logins_24h=5))
    assert many > none

def test_high_failed_logins_adds_20():
    baseline = score_transaction(base_tx(failed_logins_24h=0))
    high     = score_transaction(base_tx(failed_logins_24h=5))
    assert high - baseline == 20

def test_medium_failed_logins_adds_10():
    baseline = score_transaction(base_tx(failed_logins_24h=0))
    medium   = score_transaction(base_tx(failed_logins_24h=2))
    assert medium - baseline == 10


# ---------------------------------------------------------------------------
# Prior chargebacks
# ---------------------------------------------------------------------------

def test_prior_chargebacks_raise_score():
    none = score_transaction(base_tx(prior_chargebacks=0))
    some = score_transaction(base_tx(prior_chargebacks=1))
    many = score_transaction(base_tx(prior_chargebacks=2))
    assert some > none
    assert many > some

def test_one_prior_chargeback_adds_5():
    baseline = score_transaction(base_tx(prior_chargebacks=0))
    one      = score_transaction(base_tx(prior_chargebacks=1))
    assert one - baseline == 5

def test_two_plus_prior_chargebacks_add_20():
    baseline = score_transaction(base_tx(prior_chargebacks=0))
    repeat   = score_transaction(base_tx(prior_chargebacks=2))
    assert repeat - baseline == 20


# ---------------------------------------------------------------------------
# End-to-end: known-fraud profile scores high
# ---------------------------------------------------------------------------

def test_known_fraud_profile_scores_high():
    # Mirrors transaction 50003 in the sample data: international, high-risk
    # device, burst velocity, large amount, failed logins.
    tx = base_tx(
        device_risk_score=81,
        is_international=1,
        amount_usd=1250,
        velocity_24h=6,
        failed_logins_24h=5,
        prior_chargebacks=0,
    )
    assert label_risk(score_transaction(tx)) == "high"

def test_clean_profile_scores_low():
    tx = base_tx(
        device_risk_score=8,
        is_international=0,
        amount_usd=45,
        velocity_24h=1,
        failed_logins_24h=0,
        prior_chargebacks=0,
    )
    assert label_risk(score_transaction(tx)) == "low"
