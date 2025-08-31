from binance.client import Client
import pandas as pd
import matplotlib.pyplot as plt
import pytz

# -----------------------------
# Binance API keys (replace with your own)
api_key = ""
api_secret = ""
client = Client(api_key, api_secret)

# -----------------------------
# Function to fetch Binance data
def get_binance_data(symbol, interval, start_date, end_date):
    klines = client.get_historical_klines(
        symbol, interval, start_str=start_date, end_str=end_date
    )
    data = pd.DataFrame(klines, columns=[
        "timestamp", "open", "high", "low", "close", "volume",
        "close_time", "quote_asset_volume", "trades",
        "taker_buy_base", "taker_buy_quote", "ignore"
    ])
    data["timestamp"] = pd.to_datetime(data["timestamp"], unit="ms", utc=True)
    data = data.astype({"open":float,"high":float,"low":float,"close":float,"volume":float})
    return data[["timestamp","open","high","low","close","volume"]]

# -----------------------------
# Fetch BTC data from 2021–2025
btc_data = get_binance_data("BTCUSDT", Client.KLINE_INTERVAL_1H, "1 Jan, 2021", "30 Aug, 2025")

# -----------------------------
# Convert timestamp to New York timezone
ny_tz = pytz.timezone("America/New_York")
btc_data["ny_time"] = btc_data["timestamp"].dt.tz_convert(ny_tz)

# -----------------------------
# Mark rows as Market Hours or Off Hours
def market_session(time):
    if (time.hour > 9 or (time.hour == 9 and time.minute >= 30)) and (time.hour < 16):
        return "Market"
    return "Off"

btc_data["session"] = btc_data["ny_time"].apply(market_session)

# -----------------------------
# Calculate hourly returns
btc_data["return"] = btc_data["close"].pct_change()

# -----------------------------
# Group by session
summary = btc_data.groupby("session")["return"].agg(
    avg_return="mean",
    cum_return=lambda x: (x+1).prod() - 1,
    volatility="std"
)

print(summary)

# -----------------------------
# Plot comparison
plt.figure(figsize=(10,6))
btc_data.groupby("session")["return"].cumsum().plot()
plt.title("BTC Returns: Market vs Off Hours (2021–2025)")
plt.ylabel("Cumulative Return")
plt.xlabel("Time")
plt.legend(["Market Hours","Off Hours"])
plt.show()

# -----------------------------
# Save to Excel
with pd.ExcelWriter("BTC_Market_Comparison.xlsx") as writer:
    btc_data.to_excel(writer, sheet_name="Raw Data", index=False)
    summary.to_excel(writer, sheet_name="Summary")
