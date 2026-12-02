"""Unit tests for BitVault wallet cryptography, address validation, and market parsing."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from market_service import fetch_btc_prices, format_fiat
from wallet_service import (
    DEMO_TESTNET_MNEMONIC,
    build_signed_transaction,
    btc_to_sats,
    create_simulated_utxo,
    derive_hd_account,
    generate_mnemonic,
    generate_qr_png,
    inspect_address,
    sats_to_btc,
    validate_mnemonic,
)


def test_mnemonic_generation_and_validation() -> None:
    phrase12 = generate_mnemonic(12)
    phrase24 = generate_mnemonic(24)
    assert len(phrase12.split()) == 12
    assert len(phrase24.split()) == 24
    assert validate_mnemonic(phrase12) is True
    assert validate_mnemonic(phrase24) is True
    assert validate_mnemonic("invalid seed words here") is False


def test_deterministic_hd_derivation() -> None:
    acct_a = derive_hd_account(DEMO_TESTNET_MNEMONIC, network="testnet", address_count=3)
    acct_b = derive_hd_account(DEMO_TESTNET_MNEMONIC, network="testnet", address_count=3)
    assert len(acct_a["addresses"]) == 3
    assert acct_a["account_xpub"] == acct_b["account_xpub"]
    assert acct_a["addresses"][0].segwit_address == acct_b["addresses"][0].segwit_address
    assert acct_a["addresses"][0].segwit_address.startswith("tb1")

    mainnet = derive_hd_account(DEMO_TESTNET_MNEMONIC, network="bitcoin", address_count=1)
    assert mainnet["addresses"][0].segwit_address.startswith("bc1")


def test_address_inspection() -> None:
    genesis = inspect_address("1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa")
    assert genesis["valid"] is True
    assert genesis["network"] == "bitcoin"
    assert genesis["script_type"] == "p2pkh"

    testnet_segwit = inspect_address("tb1qw508d6qejxtdg4y5r3zarvary0c5xw7kxpjzsx")
    assert testnet_segwit["valid"] is True
    assert testnet_segwit["network"] == "testnet"
    assert testnet_segwit["script_type"] == "p2wpkh"

    bad = inspect_address("not-a-valid-btc-address")
    assert bad["valid"] is False


def test_build_and_verify_segwit_transaction() -> None:
    acct = derive_hd_account(DEMO_TESTNET_MNEMONIC, network="testnet", address_count=2)
    sender = acct["addresses"][0]
    recipient = acct["addresses"][1].segwit_address

    utxo = create_simulated_utxo(sender.segwit_address, value_sats=500_000)
    signed = build_signed_transaction(
        utxos=[utxo],
        key_map={sender.segwit_address: sender.private_bytes},
        recipient=recipient,
        amount_sats=150_000,
        change_address=sender.segwit_address,
        fee_rate_sat_vb=5,
        network="testnet",
    )
    assert signed["verified"] is True
    assert len(signed["txid"]) == 64
    assert signed["amount_sats"] == 150_000
    assert signed["change_sats"] > 0
    assert signed["fee_sats"] > 0


def test_build_tx_rejects_network_mismatch_and_insufficient_funds() -> None:
    acct = derive_hd_account(DEMO_TESTNET_MNEMONIC, network="testnet", address_count=1)
    sender = acct["addresses"][0]
    utxo = create_simulated_utxo(sender.segwit_address, value_sats=10_000)

    with pytest.raises(ValueError, match="network mismatch"):
        build_signed_transaction(
            utxos=[utxo],
            key_map={sender.segwit_address: sender.private_bytes},
            recipient="1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa",
            amount_sats=5_000,
            change_address=sender.segwit_address,
            fee_rate_sat_vb=2,
            network="testnet",
        )

    with pytest.raises(ValueError, match="Insufficient funds"):
        build_signed_transaction(
            utxos=[utxo],
            key_map={sender.segwit_address: sender.private_bytes},
            recipient=sender.segwit_address,
            amount_sats=500_000,
            change_address=sender.segwit_address,
            fee_rate_sat_vb=2,
            network="testnet",
        )


def test_qr_and_unit_helpers() -> None:
    png = generate_qr_png("bitcoin:tb1qw508d6qejxtdg4y5r3zarvary0c5xw7kxpjzsx?amount=0.01")
    assert png.startswith(b"\x89PNG")
    assert btc_to_sats(0.5) == 50_000_000
    assert sats_to_btc(50_000_000) == 0.5
    assert format_fiat(1234.5, "INR") == "₹1,234.50"


def test_market_snapshot_mocked_coinbase_fallback() -> None:
    session = MagicMock()
    fail_resp = MagicMock()
    fail_resp.raise_for_status.side_effect = RuntimeError("rate limited")

    coinbase_resp = MagicMock()
    coinbase_resp.raise_for_status.return_value = None
    coinbase_resp.json.return_value = {
        "data": {"rates": {"USD": "95000.00", "INR": "8000000.00", "EUR": "88000.00", "GBP": "75000.00"}}
    }

    session.get.side_effect = [fail_resp, coinbase_resp]
    snap = fetch_btc_prices(session=session)
    assert snap.source == "Coinbase"
    assert snap.prices["USD"] == 95000.0
    assert snap.prices["INR"] == 8000000.0
