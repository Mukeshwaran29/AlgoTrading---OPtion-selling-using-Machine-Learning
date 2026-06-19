"""Check what real market data is available via Kite Connect."""
from datetime import datetime, timedelta
from kiteconnect import KiteConnect

k = KiteConnect(api_key="gr9wcvp2b5289c9t")
k.set_access_token("l9lKBW1hwy55MzpoSDjDw4hoGhnVMYg5")

print("=== Checking Kite Connect Real Data Sources ===\n")

# 1. NIFTY 50 index spot
print("1. NIFTY 50 Spot (last 5 trading days):")
instruments = k.instruments("NSE")
nifty = [i for i in instruments if i["tradingsymbol"] == "NIFTY 50"]
if nifty:
    token = nifty[0]["instrument_token"]
    end = datetime.now()
    start = end - timedelta(days=10)
    data = k.historical_data(token, start, end, "day")
    print(f"   Token: {token}")
    print(f"   Records available: {len(data)}")
    if data:
        for d in data[-5:]:
            print(f"   {d['date']}: Close={d['close']}, Vol={d['volume']}")
else:
    print("   ❌ NIFTY 50 not found in instruments")

# 2. NIFTY futures
print("\n2. NFO Instruments (Futures & Options):")
nfo = k.instruments("NFO")
nifty_futures = [i for i in nfo if "NIFTY" in i["tradingsymbol"] and "FUT" in i["tradingsymbol"]]
print(f"   NIFTY Futures contracts: {len(nifty_futures)}")
if nifty_futures:
    print(f"   Example: {nifty_futures[0]['tradingsymbol']}")

nifty_options = [i for i in nfo if "NIFTY" in i["tradingsymbol"] and i.get("strike", 0) > 0]
print(f"   NIFTY Option contracts: {len(nifty_options)}")
if nifty_options:
    print(f"   Example: {nifty_options[0]['tradingsymbol']} (Strike={nifty_options[0]['strike']})")

# 3. What we can get
print("\n3. What Kite Connect CAN provide vs CANNOT:")
print("   ✅ Real-time spot/futures quotes (LTP, OHLC, volume)")
print("   ✅ Real-time option chain snapshots (via quotes)")
print("   ✅ Historical daily/minute data for spot & futures")
print("   ❌ Historical option chain snapshots (not stored by Kite)")
print("   ❌ Historical option Greeks, IV, OI history (not stored)")
print("\n4. Conclusion:")
print("   - For LIVE trading: Real data is fully available")
print("   - For BACKTESTING: Need synthetic data OR a 3rd party vendor")
print("     (e.g., NSEPro, Bloomberg, TrueData, or self-collected over time)")
