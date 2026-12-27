"""Optimistic Release tests (Neon 70-point variant). Offline, pure logic.

Schedule: LOCKED [.., dispute) -> REVIEW [dispute, release) poster only
-> RELEASE [release, ..) worker only. Windows are disjoint: race=False.
"""
import pytest

from orbit_escrow import (
    MAX_REFUND_WINDOW_SECONDS,
    OrbitEscrow,
    ValidationError,
    optimistic_state,
    validate_optimistic_schedule,
)
W = "GAAZI4TCR3TY5OJHCTJC2A4QSY6CJWJH5IAJTGKIN2ER7LBNVKOCCWN7"
D, R = 1_800_000_000, 1_800_172_800  # dispute start, release (+48h review)

def _poster():
    from stellar_sdk import Keypair
    return Keypair.random().public_key

def test_locked_neither_can_claim():
    s = optimistic_state(D - 1, D, R)
    assert s["state"] == "LOCKED" and not s["worker_can_claim"] \
        and not s["poster_can_claim"] and s["seconds_until_review"] == 1

def test_review_start_poster_only():
    s = optimistic_state(D, D, R)
    assert s["state"] == "REVIEW" and s["poster_can_dispute"] \
        and not s["worker_can_claim"] and not s["race"]

def test_review_last_second_poster_only():
    s = optimistic_state(R - 1, D, R)
    assert s["state"] == "REVIEW" and s["poster_can_claim"] \
        and s["seconds_until_release"] == 1

def test_release_boundary_worker_only():
    s = optimistic_state(R, D, R)
    assert s["state"] == "RELEASE" and s["worker_can_claim"] \
        and not s["poster_can_claim"] and not s["race"]

def test_terminal_claimed_absorbing_in_review():
    s = optimistic_state(D + 10, D, R, settled="CLAIMED")
    assert s["terminal"] and not s["worker_can_claim"] and not s["poster_can_claim"]

def test_terminal_refunded_absorbing_after_release():
    s = optimistic_state(R + 10, D, R, settled="REFUNDED")
    assert s["terminal"] and not s["worker_can_claim"] and not s["poster_can_claim"]

def test_bad_settled_state():
    with pytest.raises(ValidationError) as e:
        optimistic_state(D, D, R, settled="DISPUTED")
    assert e.value.code == "BAD_STATE"

def test_schedule_equal_rejected():
    with pytest.raises(ValidationError) as e:
        validate_optimistic_schedule(D, D)
    assert e.value.code == "BAD_SCHEDULE"

def test_schedule_reversed_rejected():
    with pytest.raises(ValidationError) as e:
        optimistic_state(D, R, D)
    assert e.value.code == "BAD_SCHEDULE"

def test_review_window_over_90d_rejected():
    with pytest.raises(ValidationError) as e:
        validate_optimistic_schedule(D, D + MAX_REFUND_WINDOW_SECONDS + 1)
    assert e.value.code == "WINDOW_TOO_LONG"

def test_bool_timestamp_rejected():
    with pytest.raises(ValidationError) as e:
        optimistic_state(True, D, R)
    assert e.value.code == "BAD_TIMESTAMP_TYPE"

def test_worker_predicate_not_before_release():
    worker, _poster_claimant = OrbitEscrow.build_optimistic_claimants(W, _poster(), D, R)
    pred = worker.predicate
    assert worker.destination == W
    assert pred.not_predicate.abs_before == R and pred.abs_before is None

def test_poster_predicate_and_window():
    poster_key = _poster()
    _, poster = OrbitEscrow.build_optimistic_claimants(W, poster_key, D, R)
    group = poster.predicate.and_predicates
    assert poster.destination == poster_key
    assert group.left.not_predicate.abs_before == D
    assert group.right.abs_before == R

def test_claimants_same_party_rejected():
    with pytest.raises(ValidationError) as e:
        OrbitEscrow.build_optimistic_claimants(W, W, D, R)
    assert e.value.code == "SAME_PARTY"

def test_claimants_bad_key_rejected():
    with pytest.raises(ValueError):
        OrbitEscrow.build_optimistic_claimants("not-a-key", _poster(), D, R)
