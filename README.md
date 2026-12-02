# BitVault — Modern Bitcoin HD Wallet (Streamlit)

**Developed by Prachi Tomar**

A clean, modular Python Bitcoin HD Wallet and live blockchain explorer built with **Streamlit** and **bitcoinlib**. Upgraded from an initial Kivy desktop prototype into a responsive, cloud-ready web application.

## Features

- **BIP-39 / BIP-84 & BIP-44 HD Wallet**: Generate 12-word or 24-word recovery phrases, derive SegWit (`bc1q...` / `tb1q...`) and Legacy (`1...` / `m...`) addresses, or restore from Mnemonic / WIF private keys.
- **Testnet & Mainnet Support**: Switch between Bitcoin Testnet and Bitcoin Mainnet, or inspect any live address in Watch-Only mode (including Satoshi's Genesis address).
- **Live Market & Price Charts**: Real-time BTC pricing in `USD`, `INR`, `EUR`, and `GBP` with 24h change, market cap, volume, and interactive 1D/7D/30D/90D price charts.
- **Cryptographic Transaction Builder & Signer**: Select UTXOs, choose live Mempool.space recommended fee rates (`sat/vB`), inspect the signed raw transaction hex and `TXID`, and broadcast to Testnet or execute in the built-in Sandbox Faucet simulator.
- **BIP-21 Receive QR Codes**: Locally generated high-contrast QR codes with optional payment request amounts and downloadable PNGs.
- **Security & Developer Tools**: Seed phrase vault with reveal/download controls, `xpub`/`vpub` inspector, Bitcoin address validator, and BTC/mBTC/Satoshi/Fiat converter.

## Project Structure

```text
btc-wallet/
├── app.py                  # Streamlit UI & session state orchestration
├── wallet_service.py       # BIP-39/84 HD derivation, QR codes, UTXO & TX signing
├── market_service.py       # Live BTC spot rates & historical price APIs
├── tests/
│   └── test_wallet.py      # Pytest unit tests for cryptography, TXs, and market APIs
├── .streamlit/
│   └── config.toml         # Dark fintech theme configuration
├── requirements.txt        # Python dependencies
└── LICENSE                 # Apache-2.0 License
```

## Quick Start (Local)

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
# source .venv/bin/activate

pip install -r requirements.txt
streamlit run app.py
```

## Run Tests

```bash
pytest -v
```

> **Note**: Testnet Sandbox Faucet mode simulates UTXOs locally inside the browser session so anyone can test transaction signing and portfolio updates safely without spending real Bitcoin.
