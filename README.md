# GOLD MASTER farex jahani

نسخه اولیه ربات تلگرام برای دریافت تحلیل تکنیکال طلا (XAU/USD).

## فرمان‌ها
- `/start`
- `/help`
- `/gold`

## راه‌اندازی در Render
این مخزن را به‌عنوان یک **Background Worker** از روی فایل `render.yaml` مستقر کنید.
در بخش Environment دو مقدار محرمانه را وارد کنید:
- `BOT_TOKEN`: توکن ربات تلگرام از BotFather
- `TWELVE_DATA_API_KEY`: کلید API از Twelve Data

متغیرهای اختیاری:
- `GOLD_SYMBOL` پیش‌فرض `XAU/USD`
- `GOLD_INTERVAL` پیش‌فرض `15min`

## نکات
- توکن‌ها را داخل کد یا GitHub قرار ندهید.
- این نسخه فقط تحلیل تکنیکال ارائه می‌دهد و به MetaTrader متصل نیست و معامله خودکار انجام نمی‌دهد.
- کیفیت و تأخیر داده‌ها به سرویس داده بازار و محدودیت پلن API وابسته است.
