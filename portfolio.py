"""Investment Portfolio Tracker (terminal).

Features
- Enter ticker symbol, buy price and share quantity
- Enter / update the current market price per ticker
- Shows total portfolio value and % gain/loss for each holding
- Automatically logs every transaction to portfolio_transactions.csv
- Automatically writes a snapshot to portfolio_summary.csv
- Reloads previous holdings from the transaction log on startup

Only the Python standard library is used.
"""

import csv
import os
from datetime import datetime

TRANSACTIONS_FILE = "portfolio_transactions.csv"
SUMMARY_FILE = "portfolio_summary.csv"

TRANSACTION_FIELDS = ["timestamp", "ticker", "shares", "buy_price", "cost"]
SUMMARY_FIELDS = [
    "timestamp", "ticker", "shares", "avg_buy_price", "current_price",
    "cost_basis", "market_value", "gain_loss", "gain_loss_pct",
]

# holdings[ticker] = {"shares": float, "cost": float, "price": float | None}
holdings = {}


# ---------- input helpers ----------

def ask_positive_number(prompt, allow_blank=False):
    """Keep asking until the user enters a number > 0."""
    while True:
        raw = input(prompt).strip().replace(",", "")
        if allow_blank and raw == "":
            return None
        try:
            value = float(raw)
            if value > 0:
                return value
            print("  Please enter a number greater than 0.")
        except ValueError:
            print("  Invalid number. Try again.")


def ask_ticker(prompt="Ticker symbol (e.g. AAPL): "):
    while True:
        ticker = input(prompt).strip().upper()
        if ticker.isalpha() and 1 <= len(ticker) <= 6:
            return ticker
        print("  Ticker must be 1-6 letters (A-Z).")


# ---------- CSV logging ----------

def log_transaction(ticker, shares, buy_price):
    """Append one purchase to the transaction log (creates file + header)."""
    new_file = not os.path.exists(TRANSACTIONS_FILE)
    with open(TRANSACTIONS_FILE, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=TRANSACTION_FIELDS)
        if new_file:
            writer.writeheader()
        writer.writerow({
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "ticker": ticker,
            "shares": shares,
            "buy_price": f"{buy_price:.2f}",
            "cost": f"{shares * buy_price:.2f}",
        })


def load_transactions():
    """Rebuild holdings from the transaction log, if it exists."""
    if not os.path.exists(TRANSACTIONS_FILE):
        return
    with open(TRANSACTIONS_FILE, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            try:
                apply_purchase(row["ticker"], float(row["shares"]),
                               float(row["buy_price"]))
            except (KeyError, ValueError):
                continue  # skip malformed rows


def save_summary():
    """Overwrite the summary CSV with the current portfolio snapshot."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    total_cost = total_value = 0.0
    with open(SUMMARY_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=SUMMARY_FIELDS)
        writer.writeheader()
        for ticker, h in sorted(holdings.items()):
            row = holding_stats(ticker)
            total_cost += row["cost"]
            if row["value"] is not None:
                total_value += row["value"]
            writer.writerow({
                "timestamp": now,
                "ticker": ticker,
                "shares": f"{h['shares']:g}",
                "avg_buy_price": f"{row['avg_price']:.2f}",
                "current_price": "" if h["price"] is None else f"{h['price']:.2f}",
                "cost_basis": f"{row['cost']:.2f}",
                "market_value": "" if row["value"] is None else f"{row['value']:.2f}",
                "gain_loss": "" if row["gain"] is None else f"{row['gain']:.2f}",
                "gain_loss_pct": "" if row["pct"] is None else f"{row['pct']:.2f}",
            })
        if holdings:
            gain = total_value - total_cost
            pct = (gain / total_cost * 100) if total_cost else 0.0
            writer.writerow({
                "timestamp": now, "ticker": "TOTAL",
                "cost_basis": f"{total_cost:.2f}",
                "market_value": f"{total_value:.2f}",
                "gain_loss": f"{gain:.2f}",
                "gain_loss_pct": f"{pct:.2f}",
            })


# ---------- portfolio logic ----------

def apply_purchase(ticker, shares, buy_price):
    h = holdings.setdefault(ticker, {"shares": 0.0, "cost": 0.0, "price": None})
    h["shares"] += shares
    h["cost"] += shares * buy_price


def holding_stats(ticker):
    h = holdings[ticker]
    avg_price = h["cost"] / h["shares"]
    if h["price"] is None:
        return {"avg_price": avg_price, "cost": h["cost"],
                "value": None, "gain": None, "pct": None}
    value = h["shares"] * h["price"]
    gain = value - h["cost"]
    pct = gain / h["cost"] * 100 if h["cost"] else 0.0
    return {"avg_price": avg_price, "cost": h["cost"],
            "value": value, "gain": gain, "pct": pct}


def add_holding():
    ticker = ask_ticker()
    shares = ask_positive_number("Number of shares: ")
    buy_price = ask_positive_number("Buy price per share: ")
    current = ask_positive_number(
        "Current price per share (Enter to skip): ", allow_blank=True)

    apply_purchase(ticker, shares, buy_price)
    if current is not None:
        holdings[ticker]["price"] = current
    log_transaction(ticker, shares, buy_price)
    save_summary()
    print(f"  Added {shares:g} share(s) of {ticker} at {buy_price:,.2f}. "
          f"Logged to {TRANSACTIONS_FILE}.")


def update_price():
    if not holdings:
        print("  No holdings yet.")
        return
    ticker = ask_ticker("Ticker to update: ")
    if ticker not in holdings:
        print(f"  {ticker} is not in your portfolio.")
        return
    holdings[ticker]["price"] = ask_positive_number("New current price: ")
    save_summary()
    print(f"  Updated {ticker}.")


def show_portfolio():
    if not holdings:
        print("\n  Your portfolio is empty.")
        return
    header = (f"{'Ticker':<8}{'Shares':>10}{'Avg Buy':>11}{'Current':>11}"
              f"{'Cost':>13}{'Value':>13}{'Gain/Loss':>13}{'%':>9}")
    print("\n" + header)
    print("-" * len(header))

    total_cost = total_value = 0.0
    missing_price = False
    for ticker in sorted(holdings):
        h = holdings[ticker]
        s = holding_stats(ticker)
        total_cost += s["cost"]
        if s["value"] is None:
            missing_price = True
            print(f"{ticker:<8}{h['shares']:>10g}{s['avg_price']:>11,.2f}"
                  f"{'N/A':>11}{s['cost']:>13,.2f}{'N/A':>13}{'N/A':>13}{'N/A':>9}")
        else:
            total_value += s["value"]
            print(f"{ticker:<8}{h['shares']:>10g}{s['avg_price']:>11,.2f}"
                  f"{h['price']:>11,.2f}{s['cost']:>13,.2f}{s['value']:>13,.2f}"
                  f"{s['gain']:>+13,.2f}{s['pct']:>+8.2f}%")

    print("-" * len(header))
    print(f"Total invested:        {total_cost:>12,.2f}")
    print(f"Total portfolio value: {total_value:>12,.2f}")
    if not missing_price:
        gain = total_value - total_cost
        pct = gain / total_cost * 100 if total_cost else 0.0
        print(f"Overall gain/loss:     {gain:>+12,.2f}  ({pct:+.2f}%)")
    else:
        print("Some holdings have no current price (N/A). "
              "Use option 3 to set them; they are excluded from the value above.")


def main():
    load_transactions()
    print("=== PORTFOLIO TRACKER ===")
    if holdings:
        print(f"Loaded {len(holdings)} holding(s) from {TRANSACTIONS_FILE}.")
        print("(Current prices are not stored - use option 3 to set them.)")

    while True:
        print("\n1) Add stock purchase\n2) View portfolio\n"
              "3) Update current price\n4) Quit")
        choice = input("Choose an option: ").strip()
        if choice == "1":
            add_holding()
        elif choice == "2":
            show_portfolio()
        elif choice == "3":
            update_price()
        elif choice == "4":
            save_summary()
            print(f"Summary saved to {SUMMARY_FILE}. Goodbye!")
            break
        else:
            print("  Please choose 1-4.")


if __name__ == "__main__":
    main()
