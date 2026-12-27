"""Offline tests for issued-asset support (no network)."""
import pytest
from stellar_sdk import Keypair

from orbit_escrow import OrbitEscrow, ValidationError

ISSUER = Keypair.random().public_key


def test_native_default():
    a = OrbitEscrow.parse_asset()
    assert a.is_native()
    assert OrbitEscrow.asset_label(a) == "native"


def test_issued_asset_parse():
    a = OrbitEscrow.parse_asset("tUSD", ISSUER)
    assert a.code == "tUSD" and a.issuer == ISSUER
    assert OrbitEscrow.asset_label(a) == f"tUSD:{ISSUER}"


@pytest.mark.parametrize("code,issuer", [
    ("tUSD", None), (None, ISSUER), ("", ISSUER), ("tUSD", ""),
    ("toolongassetcode", ISSUER), ("bad-code!", ISSUER),
    ("tUSD", "not-a-key"), ("tUSD", "GSHORT"),
])
def test_bad_asset_rejected_offline(code, issuer):
    with pytest.raises((ValidationError, ValueError)):
        OrbitEscrow.parse_asset(code, issuer)


def test_create_rejects_half_asset_before_network():
    esc = OrbitEscrow("testnet")
    with pytest.raises((ValidationError, ValueError)):
        esc.create_optimistic_escrow(
            Keypair.random().secret, Keypair.random().public_key,
            "50", 60, 60, "task", asset_code="tUSD")
