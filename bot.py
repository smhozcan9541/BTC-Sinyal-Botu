import os
import requests
import pandas as pd
import numpy as np

STRATEGY_NAME = "BTC APEX QUANT V7 (5m)"
TELEGRAM_TOKEN = os.environ["TELEGRAM_TOKEN"]
CHAT_ID = os.environ["CHAT_ID"]

def rma(series, length):
    return series.ewm(alpha=1.0 / length, adjust=False).mean()

def send_telegram(msg):
    tg_host = "api.telegram." + "org"
    url = f"https://{tg_host}/bot{TELEGRAM_TOKEN}/sendMessage"
    requests.post(url, data={"chat_id": CHAT_ID, "text": msg}, timeout=10)

def get_binance_data():
    bn_host = "data-api.binance." + "vision"
    url = f"https://{bn_host}/api/v3/klines"
    params = {"symbol": "BTCUSDT", "interval": "5m", "limit": 300}
    data = requests.get(url, params=params, timeout=10).json()
    cols = ["time", "open", "high", "low", "close", "volume", "ct", "qv", "tr", "tb", "tq", "ig"]
    df = pd.DataFrame(data, columns=cols)
    for col in ["open", "high", "low", "close", "volume"]:
        df[col] = df[col].astype(float)
    return df

def check_v7_5m():
    df = get_binance_data()
    df["ema200"] = df["close"].ewm(span=200, adjust=False).mean()
    df["ema21"] = df["close"].ewm(span=21, adjust=False).mean()
    df["vol_avg"] = df["volume"].rolling(20).mean()

    delta = df["close"].diff()
    gain = rma(delta.where(delta > 0, 0.0), 14)
    loss = rma(-delta.where(delta < 0, 0.0), 14)
    rs = gain / loss
    df["rsi"] = 100.0 - (100.0 / (1.0 + rs))

    high_low = df["high"] - df["low"]
    high_close = np.abs(df["high"] - df["close"].shift())
    low_close = np.abs(df["low"] - df["close"].shift())
    tr = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
    atr14 = rma(tr, 14)

    plus_dm = df["high"].diff()
    minus_dm = -df["low"].diff()
    plus_dm = plus_dm.where((plus_dm > minus_dm) & (plus_dm > 0.0), 0.0)
    minus_dm = minus_dm.where((minus_dm > plus_dm) & (minus_dm > 0.0), 0.0)
    plus_di = 100.0 * (rma(plus_dm, 14) / atr14)
    minus_di = 100.0 * (rma(minus_dm, 14) / atr14)
    dx = (np.abs(plus_di - minus_di) / (plus_di + minus_di)) * 100.0
    adx = rma(dx, 14)

    hl2 = (df["high"] + df["low"]) / 2.0
    atr10 = rma(tr, 10)
    basic_ub = hl2 + (3.0 * atr10)
    basic_lb = hl2 - (3.0 * atr10)

    final_ub = basic_ub.copy()
    final_lb = basic_lb.copy()
    st_dir = [1] * len(df)

    for idx in range(1, len(df)):
        if basic_ub.iloc[idx] < final_ub.iloc[idx - 1] or df["close"].iloc[idx - 1] > final_ub.iloc[idx - 1]:
            final_ub.iloc[idx] = basic_ub.iloc[idx]
        else:
            final_ub.iloc[idx] = final_ub.iloc[idx - 1]

        if basic_lb.iloc[idx] > final_lb.iloc[idx - 1] or df["close"].iloc[idx - 1] < final_lb.iloc[idx - 1]:
            final_lb.iloc[idx] = basic_lb.iloc[idx]
        else:
            final_lb.iloc[idx] = final_lb.iloc[idx - 1]

        if st_dir[idx - 1] == 1 and df["close"].iloc[idx] > final_ub.iloc[idx]:
            st_dir[idx] = -1
        elif st_dir[idx - 1] == -1 and df["close"].iloc[idx] < final_lb.iloc[idx]:
            st_dir[idx] = 1
        else:
            st_dir[idx] = st_dir[idx - 1]

    for i in [-2]:
        c = df["close"].iloc[i]
        o = df["open"].iloc[i]
        c_prev = df["close"].iloc[i - 1]
        e200 = df["ema200"].iloc[i]
        e21 = df["ema21"].iloc[i]
        e21_prev = df["ema21"].iloc[i - 1]
        v = df["volume"].iloc[i]
        v_avg = df["vol_avg"].iloc[i]
        r = df["rsi"].iloc[i]
        a = adx.iloc[i]
        p_di = plus_di.iloc[i]
        m_di = minus_di.iloc[i]

        ema_dist = abs(c - e21) / e21 * 100.0
        vol_ok = v >= v_avg * 0.95

        long_pullback = (c_prev <= e21_prev) and (c > e21) and (c > o)
        long_switch = (st_dir[i] < 0) and (st_dir[i - 1] > 0)
        if a >= 21.0 and vol_ok and ema_dist <= 0.85 and c > e200 and st_dir[i] < 0 and p_di > m_di and 51.0 < r < 68.0 and (long_pullback or long_switch):
            stop = round(c * (1.0 - 0.014), 2)
            stop_limit = round(stop - 20.0, 2)
            be = round(c * (1.0 + 0.013), 2)
            tp = round(c * (1.0 + 0.022), 2)
            msg_al = (
                f"🟢 {STRATEGY_NAME} - AL SİNYALİ!\n"
                f"1) Giriş: {c}\n"
                f"2) TP Limit (%2.2): {tp}\n"
                f"3) SL Trigger (%1.4): {stop}\n"
                f"4) SL Limit (Satış Sınırı): {stop_limit}\n"
                f"🛡️ Maliyet Kilidi (%1.3): {be}"
            )
            send_telegram(msg_al)

        short_pullback = (c_prev >= e21_prev) and (c < e21) and (c < o)
        short_switch = (st_dir[i] > 0) and (st_dir[i - 1] < 0)
        if a >= 21.0 and vol_ok and ema_dist <= 0.85 and c < e200 and st_dir[i] > 0 and m_di > p_di and 32.0 < r < 49.0 and (short_pullback or short_switch):
            stop = round(c * (1.0 + 0.014), 2)
            stop_limit = round(stop + 20.0, 2)
            be = round(c * (1.0 - 0.013), 2)
            tp = round(c * (1.0 - 0.022), 2)
            msg_sat = (
                f"🔴 {STRATEGY_NAME} - SAT SİNYALİ!\n"
                f"1) Giriş: {c}\n"
                f"2) TP Limit (%2.2): {tp}\n"
                f"3) SL Trigger (%1.4): {stop}\n"
                f"4) SL Limit (Alış Sınırı): {stop_limit}\n"
                f"🛡️ Maliyet Kilidi (%1.3): {be}"
            )
            send_telegram(msg_sat)

if __name__ == "__main__":
    check_v7_5m()
    
