import os
import time
import logging
from typing import List, Dict, Optional

import requests
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
TWELVE_DATA_API_KEY = os.getenv("TWELVE_DATA_API_KEY", "").strip()
SYMBOL = os.getenv("GOLD_SYMBOL", "XAU/USD").strip()
INTERVAL = os.getenv("GOLD_INTERVAL", "15min").strip()
TWELVE_DATA_URL = "https://api.twelvedata.com/time_series"

logging.basicConfig(
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    level=logging.INFO,
)
log = logging.getLogger("gold-master")


def fetch_candles() -> List[Dict[str, float]]:
    if not TWELVE_DATA_API_KEY:
        raise RuntimeError("کلید API داده‌های بازار هنوز در تنظیمات Render ثبت نشده است.")
    response = requests.get(
        TWELVE_DATA_URL,
        params={
            "symbol": SYMBOL,
            "interval": INTERVAL,
            "outputsize": 100,
            "apikey": TWELVE_DATA_API_KEY,
            "format": "JSON",
        },
        timeout=20,
    )
    response.raise_for_status()
    payload = response.json()
    if "values" not in payload:
        message = payload.get("message") or payload.get("code") or "پاسخ نامعتبر از ارائه‌دهنده داده"
        raise RuntimeError(str(message))
    candles = []
    for row in reversed(payload["values"]):
        candles.append({
            "open": float(row["open"]),
            "high": float(row["high"]),
            "low": float(row["low"]),
            "close": float(row["close"]),
            "datetime": row.get("datetime", ""),
        })
    if len(candles) < 55:
        raise RuntimeError("تعداد کندل‌های دریافتی برای تحلیل کافی نیست.")
    return candles


def ema(values: List[float], period: int) -> float:
    alpha = 2 / (period + 1)
    result = values[0]
    for value in values[1:]:
        result = alpha * value + (1 - alpha) * result
    return result


def rsi(values: List[float], period: int = 14) -> float:
    gains, losses = [], []
    for i in range(1, len(values)):
        change = values[i] - values[i - 1]
        gains.append(max(change, 0))
        losses.append(max(-change, 0))
    avg_gain = sum(gains[-period:]) / period
    avg_loss = sum(losses[-period:]) / period
    if avg_loss == 0:
        return 100.0
    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))


def analyze() -> str:
    candles = fetch_candles()
    closes = [c["close"] for c in candles]
    highs = [c["high"] for c in candles]
    lows = [c["low"] for c in candles]
    current = closes[-1]
    ema20 = ema(closes[-60:], 20)
    ema50 = ema(closes[-100:], 50)
    rsi14 = rsi(closes)
    recent_high = max(highs[-20:])
    recent_low = min(lows[-20:])
    prior_high = max(highs[-21:-1])
    prior_low = min(lows[-21:-1])

    if current > ema20 > ema50 and rsi14 < 70:
        bias = "تمایل صعودی"
    elif current < ema20 < ema50 and rsi14 > 30:
        bias = "تمایل نزولی"
    else:
        bias = "خنثی / نیازمند تأیید"

    if current > prior_high:
        structure = "شکست سقف ۲۰ کندل اخیر؛ منتظر تثبیت یا پولبک بمانید."
    elif current < prior_low:
        structure = "شکست کف ۲۰ کندل اخیر؛ منتظر تثبیت یا پولبک بمانید."
    else:
        structure = "قیمت هنوز داخل محدوده ۲۰ کندل اخیر است."

    return (
        f"🟡 تحلیل تکنیکال GOLD MASTER\n"
        f"نماد: {SYMBOL} | تایم‌فریم: {INTERVAL}\n"
        f"آخرین قیمت دریافتی: {current:.2f}\n\n"
        f"جهت EMA20: {ema20:.2f}\n"
        f"جهت EMA50: {ema50:.2f}\n"
        f"RSI(14): {rsi14:.1f}\n"
        f"تمایل بازار: {bias}\n\n"
        f"مقاومت محدوده اخیر: {recent_high:.2f}\n"
        f"حمایت محدوده اخیر: {recent_low:.2f}\n"
        f"وضعیت ساختار: {structure}\n\n"
        f"⚠️ این خروجی تحلیل خودکار و آموزشی است، نه توصیه قطعی خرید یا فروش. "
        f"پیش از هر معامله، حدضرر و ریسک را مستقل بررسی کنید."
    )


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "سلام! به ربات GOLD MASTER farex jahani خوش آمدید.\\n\\n"
        "برای دریافت تحلیل طلا دستور /gold را بفرستید.\\n"
        "برای راهنما /help را بزنید."
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "دستورها:\\n"
        "/start - شروع ربات\\n"
        "/gold - تحلیل تکنیکال XAU/USD\\n"
        "/help - راهنما\\n\\n"
        "در نسخه فعلی، ربات فقط تحلیل و سطوح تکنیکال ارائه می‌کند و معامله‌ای باز نمی‌کند."
    )


async def gold(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text("در حال دریافت داده‌های طلا و محاسبه تحلیل...")
    try:
        report = analyze()
        await update.message.reply_text(report)
    except Exception as exc:
        log.exception("Gold analysis failed")
        await update.message.reply_text(
            "فعلاً تحلیل آماده نشد. علت: " + str(exc) +
            "\\nاگر کلید API را تازه ثبت کرده‌اید، چند لحظه صبر کنید و دوباره /gold را بزنید."
        )


def main() -> None:
    if not BOT_TOKEN:
        raise RuntimeError("متغیر BOT_TOKEN تنظیم نشده است.")
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("gold", gold))
    log.info("GOLD MASTER bot is starting")
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
