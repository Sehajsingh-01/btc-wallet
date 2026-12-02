"""Core Bitcoin HD wallet, cryptography, explorer, and transaction signing service."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from io import BytesIO
import secrets
from typing import Any

from bitcoinlib.keys import Address, HDKey, Key
from bitcoinlib.mnemonic import Mnemonic
from bitcoinlib.transactions import Transaction
import qrcode
import requests

SATOSHI_PER_BTC = 100_000_000
DUST_LIMIT_SATS = 546
DEFAULT_TIMEOUT = 8

# Public Testnet-only demonstration seed (never use for Mainnet funds)
DEMO_TESTNET_MNEMONIC = (
    "abandon abandon abandon abandon abandon abandon "
    "abandon abandon abandon abandon abandon about"
)

NETWORK_CONFIG: dict[str, dict[str, Any]] = {
    "testnet": {
        "label": "Bitcoin Testnet",
        "symbol": "tBTC",
        "coin_type": 1,
        "explorer_base": "https://mempool.space/testnet",
        "api_bases": (
            "https://mempool.space/testnet/api",
            "https://blockstream.info/testnet/api",
        ),
    },
    "bitcoin": {
        "label": "Bitcoin Mainnet",
        "symbol": "BTC",
        "coin_type": 0,
        "explorer_base": "https://mempool.space",
        "api_bases": (
            "https://mempool.space/api",
            "https://blockstream.info/api",
        ),
    },
}


@dataclass(frozen=True)
class DerivedAddress:
    """Represents one derived HD address and its metadata."""

    index: int
    path: str
    segwit_address: str
    legacy_address: str
    public_hex: str
    private_bytes: bytes
    wif: str


def sats_to_btc(sats: int | float) -> float:
    """Convert satoshis to BTC."""
    return float(sats) / SATOSHI_PER_BTC


def btc_to_sats(btc: float) -> int:
    """Convert BTC to integer satoshis."""
    return int(round(float(btc) * SATOSHI_PER_BTC))


def generate_mnemonic(word_count: int = 12) -> str:
    """Generate a BIP-39 mnemonic phrase (12 or 24 words)."""
    strength = 256 if word_count == 24 else 128
    return Mnemonic().generate(strength=strength)


def validate_mnemonic(phrase: str) -> bool:
    """Check whether a BIP-39 mnemonic phrase has valid words and checksum."""
    cleaned = " ".join(phrase.strip().split())
    if not cleaned:
        return False
    words = cleaned.split(" ")
    if len(words) not in (12, 15, 18, 21, 24):
        return False
    try:
        Mnemonic().to_entropy(cleaned)
        return True
    except Exception:
        return False


def derive_hd_account(
    mnemonic: str,
    network: str = "testnet",
    address_count: int = 5,
) -> dict[str, Any]:
    """Derive BIP-84 (SegWit) and BIP-44 (Legacy) receiving addresses from a mnemonic."""
    if network not in NETWORK_CONFIG:
        raise ValueError(f"Unsupported network: {network}")
    cleaned = " ".join(mnemonic.strip().split())
    if not validate_mnemonic(cleaned):
        raise ValueError("Invalid BIP-39 mnemonic phrase.")

    coin_type = NETWORK_CONFIG[network]["coin_type"]
    seed = Mnemonic().to_seed(cleaned)
    root = HDKey.from_seed(seed, network=network, witness_type="segwit")
    account_path = f"m/84'/{coin_type}'/0'"
    account_key = root.key_for_path(account_path)

    addresses: list[DerivedAddress] = []
    for idx in range(max(1, address_count)):
        segwit_path = f"m/84'/{coin_type}'/0'/0/{idx}"
        segwit_key = root.key_for_path(segwit_path)
        legacy_key = root.key_for_path(f"m/44'/{coin_type}'/0'/0/{idx}")
        addresses.append(
            DerivedAddress(
                index=idx,
                path=segwit_path,
                segwit_address=segwit_key.address(encoding="bech32", script_type="p2wpkh"),
                legacy_address=legacy_key.address(encoding="base58", script_type="p2pkh"),
                public_hex=segwit_key.public_hex,
                private_bytes=segwit_key.private_byte,
                wif=segwit_key.wif(is_private=True),
            )
        )

    return {
        "mnemonic": cleaned,
        "network": network,
        "account_path": account_path,
        "account_xpub": account_key.wif(is_private=False),
        "fingerprint": root.fingerprint.hex(),
        "addresses": addresses,
    }


def derive_from_wif(wif: str, network: str = "testnet") -> dict[str, Any]:
    """Import a single WIF private key and derive its SegWit/Legacy addresses."""
    key = Key(wif.strip(), network=network)
    segwit_addr = key.address(encoding="bech32", script_type="p2wpkh")
    legacy_addr = key.address(encoding="base58", script_type="p2pkh")
    return {
        "mnemonic": None,
        "network": network,
        "account_path": "WIF Single Key",
        "account_xpub": key.public_hex,
        "fingerprint": "single-key",
        "addresses": [
            DerivedAddress(
                index=0,
                path="WIF",
                segwit_address=segwit_addr,
                legacy_address=legacy_addr,
                public_hex=key.public_hex,
                private_bytes=key.private_byte,
                wif=key.wif(is_private=True),
            )
        ],
    }


def inspect_address(address: str) -> dict[str, Any]:
    """Validate and classify any Bitcoin Mainnet or Testnet address."""
    cleaned = address.strip()
    if not cleaned:
        return {"valid": False, "error": "Address is empty."}
    try:
        parsed = Address.parse(cleaned)
        return {
            "valid": True,
            "address": cleaned,
            "network": parsed.network.name,
            "script_type": parsed.script_type,
            "encoding": parsed.encoding,
        }
    except Exception as exc:
        return {"valid": False, "error": str(exc)}


def _explorer_get(
    path: str,
    network: str = "testnet",
    session: requests.Session | None = None,
) -> Any:
    """Query Mempool.space with Blockstream.info fallback."""
    client = session or requests
    last_error: Exception | None = None
    for base in NETWORK_CONFIG[network]["api_bases"]:
        try:
            resp = client.get(f"{base}{path}", timeout=DEFAULT_TIMEOUT)
            resp.raise_for_status()
            return resp.json()
        except Exception as exc:
            last_error = exc
    raise RuntimeError(f"Explorer request failed: {last_error}")


def fetch_address_summary(
    address: str,
    network: str = "testnet",
    session: requests.Session | None = None,
) -> dict[str, Any]:
    """Fetch confirmed, unconfirmed, and transaction count metrics for an address."""
    data = _explorer_get(f"/address/{address}", network=network, session=session)
    chain = data.get("chain_stats", {})
    mempool = data.get("mempool_stats", {})
    confirmed = int(chain.get("funded_txo_sum", 0)) - int(chain.get("spent_txo_sum", 0))
    unconfirmed = int(mempool.get("funded_txo_sum", 0)) - int(mempool.get("spent_txo_sum", 0))
    return {
        "confirmed_sats": confirmed,
        "unconfirmed_sats": unconfirmed,
        "total_sats": confirmed + unconfirmed,
        "tx_count": int(chain.get("tx_count", 0)) + int(mempool.get("tx_count", 0)),
    }


def fetch_address_utxos(
    address: str,
    network: str = "testnet",
    session: requests.Session | None = None,
) -> list[dict[str, Any]]:
    """Fetch spendable UTXOs for an address from the blockchain explorer."""
    raw = _explorer_get(f"/address/{address}/utxo", network=network, session=session)
    utxos: list[dict[str, Any]] = []
    for item in raw:
        status = item.get("status", {})
        utxos.append(
            {
                "txid": item["txid"],
                "vout": int(item["vout"]),
                "value": int(item["value"]),
                "confirmed": bool(status.get("confirmed", False)),
                "block_height": status.get("block_height"),
                "address": address,
            }
        )
    return utxos


def fetch_address_transactions(
    address: str,
    network: str = "testnet",
    limit: int = 15,
    session: requests.Session | None = None,
) -> list[dict[str, Any]]:
    """Fetch and normalize recent on-chain transactions involving an address."""
    raw_txs = _explorer_get(f"/address/{address}/txs", network=network, session=session)
    normalized: list[dict[str, Any]] = []
    for tx in raw_txs[:limit]:
        received = sum(
            int(vout.get("value", 0))
            for vout in tx.get("vout", [])
            if vout.get("scriptpubkey_address") == address
        )
        spent = sum(
            int(vin.get("prevout", {}).get("value", 0))
            for vin in tx.get("vin", [])
            if (vin.get("prevout") or {}).get("scriptpubkey_address") == address
        )
        net_sats = received - spent
        status = tx.get("status", {})
        block_time = status.get("block_time")
        dt_str = (
            datetime.fromtimestamp(block_time, tz=timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
            if block_time
            else "Pending (Mempool)"
        )
        normalized.append(
            {
                "txid": tx["txid"],
                "direction": "Received" if net_sats >= 0 else "Sent",
                "net_sats": net_sats,
                "fee_sats": int(tx.get("fee", 0)),
                "confirmed": bool(status.get("confirmed", False)),
                "block_height": status.get("block_height"),
                "timestamp": dt_str,
                "mode": "On-Chain",
            }
        )
    return normalized


def fetch_recommended_fees(
    network: str = "testnet",
    session: requests.Session | None = None,
) -> dict[str, int]:
    """Fetch recommended fee rates (sat/vB) from Mempool.space."""
    try:
        data = _explorer_get("/v1/fees/recommended", network=network, session=session)
        return {
            "fastest": max(1, int(data.get("fastestFee", 15))),
            "standard": max(1, int(data.get("halfHourFee", 8))),
            "economy": max(1, int(data.get("economyFee", 3))),
        }
    except Exception:
        return {"fastest": 12, "standard": 6, "economy": 2}


def estimate_vsize(num_inputs: int, num_outputs: int, witness_type: str = "segwit") -> int:
    """Estimate transaction virtual size in vbytes."""
    if witness_type == "segwit":
        return int(11 + (num_inputs * 68) + (num_outputs * 31))
    return int(10 + (num_inputs * 148) + (num_outputs * 34))


def build_signed_transaction(
    utxos: list[dict[str, Any]],
    key_map: dict[str, bytes],
    recipient: str,
    amount_sats: int,
    change_address: str,
    fee_rate_sat_vb: int,
    network: str = "testnet",
) -> dict[str, Any]:
    """Select UTXOs, build a SegWit transaction, sign all inputs, and verify."""
    if amount_sats < DUST_LIMIT_SATS:
        raise ValueError(f"Amount must be at least {DUST_LIMIT_SATS} satoshis.")

    addr_info = inspect_address(recipient)
    if not addr_info.get("valid"):
        raise ValueError(f"Invalid recipient address: {addr_info.get('error', 'unknown')}")
    if addr_info.get("network") != network:
        raise ValueError(
            f"Address network mismatch: address is {addr_info.get('network')}, "
            f"active wallet is {network}."
        )

    if not utxos:
        raise ValueError("No spendable UTXOs available in this wallet.")

    sorted_utxos = sorted(utxos, key=lambda u: int(u["value"]), reverse=True)
    selected: list[dict[str, Any]] = []
    total_in = 0
    fee_sats = 0

    for utxo in sorted_utxos:
        selected.append(utxo)
        total_in += int(utxo["value"])
        vsize_with_change = estimate_vsize(len(selected), 2, "segwit")
        fee_sats = vsize_with_change * max(1, int(fee_rate_sat_vb))
        if total_in >= amount_sats + fee_sats:
            break

    if total_in < amount_sats + fee_sats:
        raise ValueError(
            f"Insufficient funds: have {total_in:,} sats, need {amount_sats + fee_sats:,} sats "
            f"(including {fee_sats:,} sats fee)."
        )

    change_sats = total_in - amount_sats - fee_sats
    outputs: list[dict[str, Any]] = [{"address": recipient, "value": amount_sats}]
    if change_sats >= DUST_LIMIT_SATS:
        outputs.append({"address": change_address, "value": change_sats})
    else:
        # Absorb tiny dust change into miner fee
        fee_sats += change_sats
        change_sats = 0

    tx = Transaction(network=network, witness_type="segwit")
    for utxo in selected:
        addr = utxo["address"]
        priv_bytes = key_map.get(addr)
        if not priv_bytes:
            raise ValueError(f"Missing private key for input address {addr}.")
        tx.add_input(
            prev_txid=utxo["txid"],
            output_n=int(utxo["vout"]),
            keys=priv_bytes,
            witness_type="segwit",
            value=int(utxo["value"]),
            address=addr,
        )

    for out in outputs:
        tx.add_output(value=int(out["value"]), address=out["address"])

    tx.sign()
    verified = bool(tx.verify())
    raw_hex = tx.raw_hex()
    return {
        "txid": tx.txid,
        "raw_hex": raw_hex,
        "vsize": len(raw_hex) // 2,
        "fee_sats": fee_sats,
        "amount_sats": amount_sats,
        "change_sats": change_sats,
        "inputs_used": selected,
        "outputs": outputs,
        "verified": verified,
    }


def broadcast_transaction(
    raw_hex: str,
    network: str = "testnet",
    session: requests.Session | None = None,
) -> dict[str, Any]:
    """Broadcast a signed raw transaction hex to the Bitcoin network."""
    client = session or requests
    errors: list[str] = []
    for base in NETWORK_CONFIG[network]["api_bases"]:
        try:
            resp = client.post(
                f"{base}/tx",
                data=raw_hex,
                headers={"Content-Type": "text/plain"},
                timeout=DEFAULT_TIMEOUT,
            )
            if resp.status_code in (200, 201):
                return {"success": True, "txid": resp.text.strip(), "error": None}
            errors.append(f"{base}: {resp.status_code} {resp.text.strip()}")
        except Exception as exc:
            errors.append(f"{base}: {exc}")
    return {"success": False, "txid": None, "error": " | ".join(errors)}


def create_simulated_utxo(address: str, value_sats: int = 5_000_000) -> dict[str, Any]:
    """Generate a deterministic-format simulated UTXO for Sandbox testing."""
    return {
        "txid": secrets.token_hex(32),
        "vout": 0,
        "value": int(value_sats),
        "confirmed": True,
        "block_height": 2_890_000,
        "address": address,
        "simulated": True,
    }


def generate_qr_png(payload: str) -> bytes:
    """Render a crisp PNG QR code in memory for any Bitcoin address or BIP-21 URI."""
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=8,
        border=2,
    )
    qr.add_data(payload)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#111827", back_color="#FFFFFF")
    buf = BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()
