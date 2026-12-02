"""BitVault — Modern Bitcoin HD Wallet & Blockchain Explorer built with Streamlit."""

from __future__ import annotations

from datetime import datetime, timezone
import altair as alt
import pandas as pd
import streamlit as st

from market_service import (
    CURRENCY_SYMBOLS,
    SUPPORTED_CURRENCIES,
    fetch_btc_price_history,
    fetch_btc_prices,
    format_fiat,
)
from wallet_service import (
    DEMO_TESTNET_MNEMONIC,
    NETWORK_CONFIG,
    SATOSHI_PER_BTC,
    broadcast_transaction,
    build_signed_transaction,
    btc_to_sats,
    create_simulated_utxo,
    derive_from_wif,
    derive_hd_account,
    fetch_address_summary,
    fetch_address_transactions,
    fetch_address_utxos,
    fetch_recommended_fees,
    generate_mnemonic,
    generate_qr_png,
    inspect_address,
    sats_to_btc,
    validate_mnemonic,
)

st.set_page_config(
    page_title="BitVault · Bitcoin HD Wallet",
    page_icon="₿",
    layout="wide",
    initial_sidebar_state="expanded",
)

CUSTOM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500;600&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap');

html, body, [class*="css"] {
    font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
}

code, pre, .mono {
    font-family: 'JetBrains Mono', monospace !important;
}

.block-container {
    padding-top: 2.75rem;
    padding-bottom: 2.5rem;
    max-width: 1240px;
}

.bv-stat-grid {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 10px;
    margin-bottom: 1rem;
}

.bv-stat-grid-2 {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 10px;
    margin-bottom: 0.75rem;
}

@media (max-width: 640px) {
    .bv-stat-grid, .bv-stat-grid-2 {
        grid-template-columns: 1fr;
    }
}

.bv-stat-tile {
    background: #131823;
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 12px;
    padding: 0.8rem 0.95rem;
}

.bv-stat-label {
    font-size: 0.75rem;
    font-weight: 600;
    color: #9CA3AF;
    margin-bottom: 0.25rem;
}

.bv-stat-val {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.98rem;
    font-weight: 600;
    color: #F9FAFB;
    word-break: break-word;
}

div[data-testid="stMetricValue"] {
    font-size: 1.35rem !important;
}

[data-testid="stToolbarActions"],
[data-testid="stMainMenu"] {
    display: none !important;
}

.bv-header {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
    padding: 1rem 1.25rem;
    margin-bottom: 1.25rem;
    background: linear-gradient(135deg, rgba(247, 147, 26, 0.10), rgba(19, 24, 35, 0.95));
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 16px;
}

.bv-title-wrap {
    display: flex;
    align-items: center;
    gap: 12px;
}

.bv-logo {
    width: 42px;
    height: 42px;
    border-radius: 12px;
    background: #F7931A;
    color: #0B0E14;
    font-weight: 800;
    font-size: 1.35rem;
    display: flex;
    align-items: center;
    justify-content: center;
    box-shadow: 0 0 24px rgba(247, 147, 26, 0.32);
}

.bv-title {
    font-size: 1.3rem;
    font-weight: 700;
    letter-spacing: -0.02em;
    color: #F9FAFB;
    margin: 0;
}

.bv-subtitle {
    font-size: 0.84rem;
    color: #9CA3AF;
    margin: 0;
}

.bv-badges {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
}

.bv-badge {
    font-size: 0.75rem;
    font-weight: 600;
    padding: 0.3rem 0.7rem;
    border-radius: 999px;
    border: 1px solid rgba(255, 255, 255, 0.10);
    background: rgba(255, 255, 255, 0.04);
    color: #E5E7EB;
}

.bv-badge-amber {
    border-color: rgba(247, 147, 26, 0.40);
    background: rgba(247, 147, 26, 0.14);
    color: #FBBF24;
}

.bv-badge-green {
    border-color: rgba(16, 185, 129, 0.40);
    background: rgba(16, 185, 129, 0.14);
    color: #34D399;
}

.bv-card {
    background: #131823;
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 14px;
    padding: 1.15rem 1.25rem;
    margin-bottom: 1rem;
}

.bv-label {
    font-size: 0.78rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: #9CA3AF;
    margin-bottom: 0.35rem;
}

.bv-balance {
    font-family: 'JetBrains Mono', monospace;
    font-size: 2.05rem;
    font-weight: 700;
    letter-spacing: -0.03em;
    color: #F9FAFB;
    font-variant-numeric: tabular-nums;
}

.bv-fiat {
    font-size: 1rem;
    color: #F7931A;
    font-weight: 600;
    margin-top: 0.25rem;
}

.bv-muted {
    font-size: 0.85rem;
    color: #9CA3AF;
}

.stTabs [data-baseweb="tab-list"] {
    gap: 8px;
    background-color: #131823;
    padding: 6px;
    border-radius: 12px;
    border: 1px solid rgba(255, 255, 255, 0.07);
}

.stTabs [data-baseweb="tab"] {
    border-radius: 8px;
    padding: 8px 16px;
    font-weight: 600;
}

.stTabs [aria-selected="true"] {
    background-color: rgba(247, 147, 26, 0.16) !important;
    color: #F7931A !important;
}

div[data-testid="stMetric"] {
    background: #131823;
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 12px;
    padding: 0.85rem 1rem;
}
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Cached API wrappers
# ---------------------------------------------------------------------------

@st.cache_data(ttl=60, show_spinner=False)
def cached_market_snapshot():
    return fetch_btc_prices()


@st.cache_data(ttl=120, show_spinner=False)
def cached_price_history(days: int, currency: str):
    return fetch_btc_price_history(days=days, currency=currency)


@st.cache_data(ttl=30, show_spinner=False)
def cached_chain_data(address: str, network: str):
    summary = fetch_address_summary(address, network=network)
    utxos = fetch_address_utxos(address, network=network)
    txs = fetch_address_transactions(address, network=network)
    return {"summary": summary, "utxos": utxos, "txs": txs, "error": None}


@st.cache_data(ttl=45, show_spinner=False)
def cached_recommended_fees(network: str):
    return fetch_recommended_fees(network=network)


# ---------------------------------------------------------------------------
# Session state initialization
# ---------------------------------------------------------------------------

def _init_session_state() -> None:
    if "network" not in st.session_state:
        st.session_state.network = "testnet"
    if "currency" not in st.session_state:
        st.session_state.currency = "USD"
    if "wallet_mode" not in st.session_state:
        st.session_state.wallet_mode = "Demo HD Wallet"
    if "wallet_account" not in st.session_state:
        st.session_state.wallet_account = derive_hd_account(
            DEMO_TESTNET_MNEMONIC, network=st.session_state.network, address_count=5
        )
    if "watch_address" not in st.session_state:
        st.session_state.watch_address = ""
    if "active_addr_index" not in st.session_state:
        st.session_state.active_addr_index = 0
    if "addr_type" not in st.session_state:
        st.session_state.addr_type = "SegWit (Bech32)"
    if "sandbox_utxos" not in st.session_state:
        first_addr = st.session_state.wallet_account["addresses"][0].segwit_address
        st.session_state.sandbox_utxos = [create_simulated_utxo(first_addr, 5_000_000)]
    if "sandbox_txs" not in st.session_state:
        st.session_state.sandbox_txs = [
            {
                "txid": st.session_state.sandbox_utxos[0]["txid"],
                "direction": "Received",
                "net_sats": 5_000_000,
                "fee_sats": 0,
                "confirmed": True,
                "block_height": 2_890_000,
                "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
                "mode": "Sandbox Faucet",
            }
        ]
    if "pending_signed_tx" not in st.session_state:
        st.session_state.pending_signed_tx = None


def _switch_wallet(account: dict, mode_label: str, seed_sandbox: bool = False) -> None:
    st.session_state.wallet_account = account
    st.session_state.wallet_mode = mode_label
    st.session_state.watch_address = ""
    st.session_state.active_addr_index = 0
    st.session_state.pending_signed_tx = None
    if seed_sandbox and account["addresses"]:
        addr = account["addresses"][0].segwit_address
        faucet_utxo = create_simulated_utxo(addr, 5_000_000)
        st.session_state.sandbox_utxos = [faucet_utxo]
        st.session_state.sandbox_txs = [
            {
                "txid": faucet_utxo["txid"],
                "direction": "Received",
                "net_sats": 5_000_000,
                "fee_sats": 0,
                "confirmed": True,
                "block_height": 2_890_000,
                "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
                "mode": "Sandbox Faucet",
            }
        ]
    else:
        st.session_state.sandbox_utxos = []
        st.session_state.sandbox_txs = []


_init_session_state()


# ---------------------------------------------------------------------------
# Sidebar: Network, Currency, Wallet Loader
# ---------------------------------------------------------------------------

with st.sidebar:
    st.markdown("### ₿ BitVault Controls")
    selected_net_label = st.selectbox(
        "Network",
        options=["testnet", "bitcoin"],
        format_func=lambda k: NETWORK_CONFIG[k]["label"],
        index=0 if st.session_state.network == "testnet" else 1,
    )
    if selected_net_label != st.session_state.network:
        st.session_state.network = selected_net_label
        acct = st.session_state.wallet_account
        if acct and acct.get("mnemonic"):
            _switch_wallet(
                derive_hd_account(acct["mnemonic"], network=selected_net_label, address_count=5),
                st.session_state.wallet_mode,
                seed_sandbox=(selected_net_label == "testnet" and st.session_state.wallet_mode == "Demo HD Wallet"),
            )
        st.rerun()

    st.session_state.currency = st.selectbox(
        "Display Currency",
        options=list(SUPPORTED_CURRENCIES),
        index=list(SUPPORTED_CURRENCIES).index(st.session_state.currency),
    )

    st.divider()
    st.markdown("#### Wallet Source")

    wallet_action = st.radio(
        "Choose action",
        options=[
            "Active Wallet",
            "Create New HD Wallet",
            "Import Mnemonic / WIF",
            "Watch-Only Address",
        ],
        label_visibility="collapsed",
    )

    if wallet_action == "Active Wallet":
        if st.button("Load Demo Testnet Wallet", use_container_width=True):
            st.session_state.network = "testnet"
            _switch_wallet(
                derive_hd_account(DEMO_TESTNET_MNEMONIC, network="testnet", address_count=5),
                "Demo HD Wallet",
                seed_sandbox=True,
            )
            st.rerun()

    elif wallet_action == "Create New HD Wallet":
        word_cnt = st.selectbox("Seed Length", [12, 24], index=0)
        if st.button("Generate & Activate Wallet", type="primary", use_container_width=True):
            new_phrase = generate_mnemonic(word_count=word_cnt)
            acct = derive_hd_account(new_phrase, network=st.session_state.network, address_count=5)
            _switch_wallet(acct, "Created HD Wallet", seed_sandbox=(st.session_state.network == "testnet"))
            st.success("New BIP-39 HD wallet created! Back up your seed in Security & Tools.")
            st.rerun()

    elif wallet_action == "Import Mnemonic / WIF":
        secret_input = st.text_area(
            "Enter 12/24-word Mnemonic or WIF key",
            height=90,
            placeholder="word1 word2 ... word12",
        )
        if st.button("Restore Wallet", type="primary", use_container_width=True):
            cleaned = secret_input.strip()
            if validate_mnemonic(cleaned):
                acct = derive_hd_account(cleaned, network=st.session_state.network, address_count=5)
                _switch_wallet(acct, "Imported HD Wallet", seed_sandbox=False)
                st.rerun()
            else:
                try:
                    acct = derive_from_wif(cleaned, network=st.session_state.network)
                    _switch_wallet(acct, "Imported WIF Key", seed_sandbox=False)
                    st.rerun()
                except Exception:
                    st.error("Invalid BIP-39 mnemonic or WIF private key for this network.")

    elif wallet_action == "Watch-Only Address":
        watch_input = st.text_input(
            "Bitcoin Address",
            placeholder="bc1q... / 1A1z... / tb1q...",
            value=st.session_state.watch_address,
        )
        col_w1, col_w2 = st.columns(2)
        with col_w1:
            if st.button("Inspect", type="primary", use_container_width=True):
                info = inspect_address(watch_input)
                if info.get("valid"):
                    st.session_state.network = info["network"]
                    st.session_state.watch_address = watch_input.strip()
                    st.session_state.wallet_mode = "Watch-Only"
                    st.session_state.sandbox_utxos = []
                    st.session_state.sandbox_txs = []
                    st.rerun()
                else:
                    st.error("Invalid Bitcoin address.")
        with col_w2:
            if st.button("Satoshi Genesis", use_container_width=True):
                st.session_state.network = "bitcoin"
                st.session_state.watch_address = "1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa"
                st.session_state.wallet_mode = "Watch-Only"
                st.session_state.sandbox_utxos = []
                st.session_state.sandbox_txs = []
                st.rerun()

    st.divider()
    if st.session_state.network == "testnet" and st.session_state.wallet_mode != "Watch-Only":
        st.markdown("#### Testnet Sandbox Faucet")
        st.caption("Mint instant simulated tBTC UTXOs to test real cryptographic signing and transfers.")
        if st.button("+ Claim 0.05 tBTC (Sandbox)", use_container_width=True):
            target_addr = st.session_state.wallet_account["addresses"][0].segwit_address
            new_utxo = create_simulated_utxo(target_addr, 5_000_000)
            st.session_state.sandbox_utxos.append(new_utxo)
            st.session_state.sandbox_txs.insert(
                0,
                {
                    "txid": new_utxo["txid"],
                    "direction": "Received",
                    "net_sats": 5_000_000,
                    "fee_sats": 0,
                    "confirmed": True,
                    "block_height": 2_890_000,
                    "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
                    "mode": "Sandbox Faucet",
                },
            )
            st.rerun()

    st.divider()
    st.caption("Developed by **Prachi Tomar**")

    if st.button("↻ Refresh Live Data", use_container_width=True):
        st.cache_data.clear()
        st.rerun()


# ---------------------------------------------------------------------------
# Resolve active address & live chain + market data
# ---------------------------------------------------------------------------

net = st.session_state.network
net_cfg = NETWORK_CONFIG[net]
symbol = net_cfg["symbol"]
currency = st.session_state.currency
is_watch_only = st.session_state.wallet_mode == "Watch-Only" and bool(st.session_state.watch_address)

account = st.session_state.wallet_account
addresses = account["addresses"]

if is_watch_only:
    active_address = st.session_state.watch_address
    active_legacy_address = active_address
else:
    idx = min(st.session_state.active_addr_index, len(addresses) - 1)
    active_derived = addresses[idx]
    active_address = (
        active_derived.segwit_address
        if st.session_state.addr_type.startswith("SegWit")
        else active_derived.legacy_address
    )
    active_legacy_address = active_derived.legacy_address

market = cached_market_snapshot()
spot_price = market.prices.get(currency, 0.0)
change_24h = market.change_24h.get(currency, 0.0)

chain_error = None
try:
    chain_data = cached_chain_data(active_address, net)
except Exception as exc:
    chain_error = str(exc)
    chain_data = {
        "summary": {"confirmed_sats": 0, "unconfirmed_sats": 0, "total_sats": 0, "tx_count": 0},
        "utxos": [],
        "txs": [],
    }

onchain_summary = chain_data["summary"]
onchain_utxos = chain_data["utxos"]
onchain_txs = chain_data["txs"]

sandbox_utxos = st.session_state.sandbox_utxos if not is_watch_only and net == "testnet" else []
sandbox_sats = sum(int(u["value"]) for u in sandbox_utxos)

total_sats = int(onchain_summary["total_sats"]) + sandbox_sats
total_btc = sats_to_btc(total_sats)
total_fiat = total_btc * spot_price

all_txs = (st.session_state.sandbox_txs if not is_watch_only and net == "testnet" else []) + onchain_txs
fees = cached_recommended_fees(net)


# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------

short_addr = f"{active_address[:10]}...{active_address[-8:]}" if len(active_address) > 22 else active_address
net_badge_class = "bv-badge-green" if net == "testnet" else "bv-badge-amber"

st.markdown(
    f"""
    <div class="bv-header">
        <div class="bv-title-wrap">
            <div class="bv-logo">₿</div>
            <div>
                <p class="bv-title">BitVault Wallet</p>
                <p class="bv-subtitle">By Prachi Tomar · BIP-39 / BIP-84 HD Wallet · Live Blockchain Explorer &amp; TX Signer</p>
            </div>
        </div>
        <div class="bv-badges">
            <span class="bv-badge {net_badge_class}">{net_cfg['label']}</span>
            <span class="bv-badge">{st.session_state.wallet_mode}</span>
            <span class="bv-badge mono">{short_addr}</span>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

if chain_error:
    st.warning(f"Live blockchain API temporarily unreachable ({chain_error}). Sandbox & offline signing still work.")


# ---------------------------------------------------------------------------
# Main Navigation Tabs
# ---------------------------------------------------------------------------

tab_overview, tab_send, tab_receive, tab_history, tab_tools = st.tabs(
    ["Overview", "Send BTC", "Receive BTC", "Transactions & UTXOs", "Security & Tools"]
)


# === TAB 1: OVERVIEW ===
with tab_overview:
    col_left, col_right = st.columns([1.35, 1], gap="large")

    with col_left:
        st.markdown(
            f"""
            <div class="bv-card">
                <div class="bv-label">Total Portfolio Balance</div>
                <div class="bv-balance">{total_btc:.8f} {symbol}</div>
                <div class="bv-fiat">{format_fiat(total_fiat, currency)} {currency}</div>
                <p class="bv-muted" style="margin-top:0.65rem;margin-bottom:0;">
                    {total_sats:,} satoshis · Active Address: <span class="mono">{active_address}</span>
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown(
            f"""
            <div class="bv-stat-grid">
                <div class="bv-stat-tile">
                    <div class="bv-stat-label">On-Chain Confirmed</div>
                    <div class="bv-stat-val">{sats_to_btc(onchain_summary['confirmed_sats']):.6f} {symbol}</div>
                </div>
                <div class="bv-stat-tile">
                    <div class="bv-stat-label">Pending Mempool</div>
                    <div class="bv-stat-val">{sats_to_btc(onchain_summary['unconfirmed_sats']):.6f} {symbol}</div>
                </div>
                <div class="bv-stat-tile">
                    <div class="bv-stat-label">Sandbox Balance</div>
                    <div class="bv-stat-val">{sats_to_btc(sandbox_sats):.6f} {symbol}</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with col_right:
        st.metric(
            label=f"Bitcoin Spot Price ({currency}) · {market.source}",
            value=format_fiat(spot_price, currency),
            delta=f"{change_24h:+.2f}% (24h)" if change_24h else None,
        )
        mc_text = f"${market.market_cap_usd / 1e9:,.1f}B" if market.market_cap_usd else "—"
        vol_text = f"${market.volume_24h_usd / 1e9:,.1f}B" if market.volume_24h_usd else "—"
        st.markdown(
            f"""
            <div class="bv-stat-grid-2">
                <div class="bv-stat-tile">
                    <div class="bv-stat-label">Market Cap (USD)</div>
                    <div class="bv-stat-val">{mc_text}</div>
                </div>
                <div class="bv-stat-tile">
                    <div class="bv-stat-label">24h Volume (USD)</div>
                    <div class="bv-stat-val">{vol_text}</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.caption(f"Recommended Fees ({net_cfg['label']}): Fast {fees['fastest']} · Std {fees['standard']} · Eco {fees['economy']} sat/vB")

    st.markdown(f"#### Bitcoin Price Trend ({currency})")
    c_range, _ = st.columns([2, 2])
    with c_range:
        days_choice = st.radio("Range", [1, 7, 30, 90], index=1, horizontal=True, format_func=lambda d: f"{d}D")

    history = cached_price_history(days_choice, currency)
    if history:
        df_hist = pd.DataFrame(history)
        y_min = float(df_hist["price"].min()) * 0.992
        y_max = float(df_hist["price"].max()) * 1.008
        chart = (
            alt.Chart(df_hist)
            .mark_area(
                line={"color": "#F7931A", "width": 2.2},
                color=alt.Gradient(
                    gradient="linear",
                    stops=[
                        alt.GradientStop(color="rgba(247, 147, 26, 0.32)", offset=0),
                        alt.GradientStop(color="rgba(247, 147, 26, 0.01)", offset=1),
                    ],
                    x1=1,
                    x2=1,
                    y1=1,
                    y2=0,
                ),
            )
            .encode(
                x=alt.X("timestamp:T", title=None, axis=alt.Axis(grid=False)),
                y=alt.Y(
                    "price:Q",
                    title=None,
                    scale=alt.Scale(domain=[y_min, y_max]),
                    axis=alt.Axis(
                        format=",.0f",
                        labelPadding=8,
                        gridColor="rgba(255,255,255,0.06)",
                    ),
                ),
                tooltip=[
                    alt.Tooltip("timestamp:T", title="Time", format="%b %d, %H:%M"),
                    alt.Tooltip("price:Q", title=currency, format=",.2f"),
                ],
            )
            .properties(
                height=290,
                padding={"left": 64, "top": 12, "right": 16, "bottom": 12},
            )
            .configure(background="#131823")
            .configure_axis(
                labelColor="#9CA3AF",
                labelFontSize=11,
                domainColor="rgba(255,255,255,0.12)",
                tickColor="rgba(255,255,255,0.12)",
            )
            .configure_view(strokeWidth=0)
        )
        st.altair_chart(chart, use_container_width=True, theme=None)
    else:
        st.info("Historical chart data temporarily unavailable from public API.")

    st.markdown("#### Recent Activity")
    if all_txs:
        preview_df = pd.DataFrame(all_txs[:6])
        preview_df["Amount"] = preview_df["net_sats"].apply(lambda s: f"{sats_to_btc(s):+.8f} {symbol}")
        st.dataframe(
            preview_df[["direction", "Amount", "mode", "confirmed", "timestamp", "txid"]],
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.info("No transactions found for this address yet.")


# === TAB 2: SEND BTC ===
with tab_send:
    if is_watch_only:
        st.warning("You are currently in **Watch-Only** mode. Create or import a wallet in the sidebar to sign & send transactions.")
    else:
        send_col, preview_col = st.columns([1.2, 1], gap="large")
        available_utxos = onchain_utxos + sandbox_utxos
        spendable_sats = sum(int(u["value"]) for u in available_utxos)

        with send_col:
            st.markdown("#### Create & Sign Transaction")
            recipient_addr = st.text_input(
                "Recipient Bitcoin Address",
                placeholder="tb1q... (Testnet) or bc1q... (Mainnet)",
                key="send_recipient",
            )
            if recipient_addr.strip():
                addr_check = inspect_address(recipient_addr)
                if not addr_check["valid"]:
                    st.error("Invalid Bitcoin address checksum or format.")
                elif addr_check["network"] != net:
                    st.error(
                        f"Network mismatch: entered address belongs to **{addr_check['network']}**, "
                        f"but active wallet is **{net}**."
                    )
                else:
                    st.success(
                        f"Valid {addr_check['network']} address · Script: `{addr_check['script_type'].upper()}` "
                        f"({addr_check['encoding']})"
                    )

            amt_c1, amt_c2 = st.columns([1.7, 1.3])
            with amt_c1:
                amount_btc = st.number_input(
                    f"Amount ({symbol})",
                    min_value=0.0,
                    max_value=max(0.00001, sats_to_btc(spendable_sats)),
                    value=min(0.001, sats_to_btc(spendable_sats)) if spendable_sats >= 100_000 else 0.0,
                    step=0.0001,
                    format="%.8f",
                )
            with amt_c2:
                st.markdown(
                    f"""
                    <div class="bv-stat-tile" style="margin-top:0.15rem;">
                        <div class="bv-stat-label">Fiat Equivalent ({currency})</div>
                        <div class="bv-stat-val">{format_fiat(amount_btc * spot_price, currency)}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

            fee_tier = st.select_slider(
                "Fee Priority (Mempool.space live rates)",
                options=["Economy", "Standard", "Fastest"],
                value="Standard",
            )
            fee_rate = {
                "Economy": fees["economy"],
                "Standard": fees["standard"],
                "Fastest": fees["fastest"],
            }[fee_tier]
            st.caption(f"Selected Fee Rate: **{fee_rate} sat/vB** · Spendable Balance: **{sats_to_btc(spendable_sats):.8f} {symbol}**")

            if st.button("Build & Sign Raw Transaction", type="primary", use_container_width=True):
                key_map = {}
                for d in addresses:
                    key_map[d.segwit_address] = d.private_bytes
                    key_map[d.legacy_address] = d.private_bytes

                try:
                    signed = build_signed_transaction(
                        utxos=available_utxos,
                        key_map=key_map,
                        recipient=recipient_addr.strip(),
                        amount_sats=btc_to_sats(amount_btc),
                        change_address=addresses[0].segwit_address,
                        fee_rate_sat_vb=fee_rate,
                        network=net,
                    )
                    st.session_state.pending_signed_tx = signed
                except Exception as exc:
                    st.session_state.pending_signed_tx = None
                    st.error(str(exc))

        with preview_col:
            st.markdown("#### Signed Transaction Inspector")
            pending = st.session_state.pending_signed_tx
            if pending:
                using_sim = any(u.get("simulated") for u in pending["inputs_used"])
                st.markdown(
                    f"""
                    <div class="bv-card">
                        <div class="bv-label">Cryptographic Signature Verified: {pending['verified']}</div>
                        <p class="bv-muted"><strong>TXID:</strong> <span class="mono">{pending['txid']}</span></p>
                        <p class="bv-muted"><strong>Amount:</strong> {sats_to_btc(pending['amount_sats']):.8f} {symbol} ({pending['amount_sats']:,} sats)</p>
                        <p class="bv-muted"><strong>Miner Fee:</strong> {pending['fee_sats']:,} sats ({pending['vsize']} bytes)</p>
                        <p class="bv-muted"><strong>Change Returned:</strong> {sats_to_btc(pending['change_sats']):.8f} {symbol}</p>
                        <p class="bv-muted"><strong>Execution Mode:</strong> {'Sandbox Simulator' if using_sim else 'Live Network Broadcast'}</p>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                with st.expander("View Raw Signed Transaction Hex"):
                    st.code(pending["raw_hex"], language="text")

                if using_sim:
                    if st.button("Execute Transaction in Sandbox", type="primary", use_container_width=True):
                        spent_keys = {(u["txid"], u["vout"]) for u in pending["inputs_used"]}
                        st.session_state.sandbox_utxos = [
                            u
                            for u in st.session_state.sandbox_utxos
                            if (u["txid"], u["vout"]) not in spent_keys
                        ]
                        if pending["change_sats"] > 0:
                            st.session_state.sandbox_utxos.append(
                                {
                                    "txid": pending["txid"],
                                    "vout": 1,
                                    "value": pending["change_sats"],
                                    "confirmed": True,
                                    "block_height": 2_890_001,
                                    "address": addresses[0].segwit_address,
                                    "simulated": True,
                                }
                            )
                        st.session_state.sandbox_txs.insert(
                            0,
                            {
                                "txid": pending["txid"],
                                "direction": "Sent",
                                "net_sats": -(pending["amount_sats"] + pending["fee_sats"]),
                                "fee_sats": pending["fee_sats"],
                                "confirmed": True,
                                "block_height": 2_890_001,
                                "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
                                "mode": "Sandbox TX",
                            },
                        )
                        st.session_state.pending_signed_tx = None
                        st.success(f"Sandbox TX confirmed! TXID: {pending['txid'][:18]}...")
                        st.rerun()
                else:
                    if st.button(f"Broadcast to {net_cfg['label']}", type="primary", use_container_width=True):
                        res = broadcast_transaction(pending["raw_hex"], network=net)
                        if res["success"]:
                            st.success(f"Broadcast successful! TXID: {res['txid']}")
                            st.markdown(f"[View on Mempool Explorer]({net_cfg['explorer_base']}/tx/{res['txid']})")
                            st.session_state.pending_signed_tx = None
                            st.cache_data.clear()
                        else:
                            st.error(f"Broadcast rejected: {res['error']}")
            else:
                st.info(
                    "Enter a valid recipient address and amount, then click **Build & Sign Raw Transaction** "
                    "to inspect the signed SegWit transaction hex before broadcasting."
                )


# === TAB 3: RECEIVE BTC ===
with tab_receive:
    rc_left, rc_right = st.columns([1.2, 1], gap="large")
    with rc_left:
        st.markdown("#### Receiving Address & Payment Request")
        if not is_watch_only and len(addresses) > 1:
            c_idx, c_fmt = st.columns(2)
            with c_idx:
                st.session_state.active_addr_index = st.selectbox(
                    "HD Derivation Index",
                    options=list(range(len(addresses))),
                    index=st.session_state.active_addr_index,
                    format_func=lambda i: f"#{i} · {addresses[i].segwit_address[:8]}...{addresses[i].segwit_address[-6:]}",
                )
            with c_fmt:
                st.session_state.addr_type = st.radio(
                    "Address Format",
                    options=["SegWit (Bech32)", "Legacy (Base58)"],
                    index=0 if st.session_state.addr_type.startswith("SegWit") else 1,
                    horizontal=True,
                )
            chosen = addresses[st.session_state.active_addr_index]
            recv_addr = (
                chosen.segwit_address
                if st.session_state.addr_type.startswith("SegWit")
                else chosen.legacy_address
            )
        else:
            recv_addr = active_address

        req_amt = st.number_input(
            f"Optional Request Amount ({symbol}) — generates BIP-21 Payment URI",
            min_value=0.0,
            value=0.0,
            step=0.001,
            format="%.8f",
        )
        payment_uri = f"bitcoin:{recv_addr}" + (f"?amount={req_amt:.8f}" if req_amt > 0 else "")

        st.markdown("##### Address")
        st.code(recv_addr, language="text")
        if req_amt > 0:
            st.markdown("##### BIP-21 Payment URI")
            st.code(payment_uri, language="text")
        st.markdown(f"[Open Address in Mempool Explorer ↗]({net_cfg['explorer_base']}/address/{recv_addr})")

    with rc_right:
        st.markdown("#### Scannable QR Code")
        qr_bytes = generate_qr_png(payment_uri)
        st.image(qr_bytes, caption=f"{net_cfg['label']} QR", width=260)
        st.download_button(
            "Download QR PNG",
            data=qr_bytes,
            file_name=f"btc_qr_{recv_addr[:10]}.png",
            mime="image/png",
        )


# === TAB 4: TRANSACTIONS & UTXOs ===
with tab_history:
    st.markdown("#### Transaction Ledger")
    if all_txs:
        tx_rows = []
        for t in all_txs:
            tx_rows.append(
                {
                    "Direction": t["direction"],
                    f"Net ({symbol})": f"{sats_to_btc(t['net_sats']):+.8f}",
                    "Fee (sats)": t["fee_sats"],
                    "Status": "Confirmed" if t["confirmed"] else "Mempool",
                    "Source": t["mode"],
                    "Timestamp": t["timestamp"],
                    "TXID": t["txid"],
                    "Explorer": (
                        f"{net_cfg['explorer_base']}/tx/{t['txid']}"
                        if t["mode"] == "On-Chain"
                        else ""
                    ),
                }
            )
        st.dataframe(
            pd.DataFrame(tx_rows),
            use_container_width=True,
            hide_index=True,
            column_config={"Explorer": st.column_config.LinkColumn("Mempool Link", display_text="Open ↗")},
        )
    else:
        st.info("No transactions recorded yet for the active address.")

    st.divider()
    st.markdown("#### Unspent Transaction Outputs (UTXOs)")
    combined_utxos = onchain_utxos + sandbox_utxos
    if combined_utxos:
        utxo_df = pd.DataFrame(
            [
                {
                    "TXID": u["txid"],
                    "vout": u["vout"],
                    "Value (sats)": int(u["value"]),
                    f"Value ({symbol})": f"{sats_to_btc(u['value']):.8f}",
                    "Confirmed": u["confirmed"],
                    "Origin": "Sandbox" if u.get("simulated") else "On-Chain",
                }
                for u in combined_utxos
            ]
        )
        st.dataframe(utxo_df, use_container_width=True, hide_index=True)
    else:
        st.info("Zero spendable UTXOs on this address.")


# === TAB 5: SECURITY & DEVELOPER TOOLS ===
with tab_tools:
    sec_col, tool_col = st.columns(2, gap="large")

    with sec_col:
        st.markdown("#### Key & Recovery Vault")
        if is_watch_only:
            st.info("Watch-Only mode does not store private keys or recovery phrases.")
        else:
            st.caption(f"Account Path: `{account['account_path']}` · Master Fingerprint: `{account['fingerprint']}`")
            st.text_input("Extended Public Key (xpub / vpub)", value=account["account_xpub"], disabled=True)

            if account.get("mnemonic"):
                reveal = st.toggle("Reveal BIP-39 Recovery Seed Phrase", value=False)
                if reveal:
                    st.warning("Keep your recovery phrase offline and secret. Never share real Mainnet seeds.")
                    st.code(account["mnemonic"], language="text")
                    st.download_button(
                        "Download Seed Backup (.txt)",
                        data=f"BitVault BIP-39 Seed ({net})\n{account['mnemonic']}\n",
                        file_name="bitvault_seed_backup.txt",
                        mime="text/plain",
                    )
            with st.expander("Derived HD Addresses (BIP-84 & BIP-44)"):
                addr_table = pd.DataFrame(
                    [
                        {
                            "Index": d.index,
                            "Path": d.path,
                            "SegWit (Bech32)": d.segwit_address,
                            "Legacy (Base58)": d.legacy_address,
                        }
                        for d in addresses
                    ]
                )
                st.dataframe(addr_table, use_container_width=True, hide_index=True)

    with tool_col:
        st.markdown("#### Address Inspector")
        inspect_input = st.text_input(
            "Check any Bitcoin Address",
            placeholder="Paste bc1q..., tb1q..., 1..., or 3...",
            key="inspector_input",
        )
        if inspect_input.strip():
            res = inspect_address(inspect_input)
            if res["valid"]:
                st.success(
                    f"Valid **{res['network'].upper()}** address · Script: `{res['script_type']}` · Encoding: `{res['encoding']}`"
                )
                try:
                    info_sum = cached_chain_data(inspect_input.strip(), res["network"])["summary"]
                    st.caption(
                        f"Live Balance: **{sats_to_btc(info_sum['total_sats']):.8f} BTC** · "
                        f"Transactions: **{info_sum['tx_count']}**"
                    )
                except Exception:
                    pass
            else:
                st.error(f"Invalid address: {res.get('error')}")

        st.divider()
        st.markdown("#### Bitcoin Unit Converter")
        conv_btc = st.number_input("BTC", min_value=0.0, value=1.0, step=0.01, format="%.8f", key="conv_btc")
        st.markdown(
            f"""
            <div class="bv-stat-grid">
                <div class="bv-stat-tile">
                    <div class="bv-stat-label">mBTC</div>
                    <div class="bv-stat-val">{conv_btc * 1_000:,.2f}</div>
                </div>
                <div class="bv-stat-tile">
                    <div class="bv-stat-label">Satoshis</div>
                    <div class="bv-stat-val">{int(round(conv_btc * SATOSHI_PER_BTC)):,}</div>
                </div>
                <div class="bv-stat-tile">
                    <div class="bv-stat-label">{currency}</div>
                    <div class="bv-stat-val">{format_fiat(conv_btc * spot_price, currency)}</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
