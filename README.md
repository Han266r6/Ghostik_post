# 🛡️ Ghost Proxy - Telegram MTProxy Bot (Render Auto-Wake Edition)

MTProxy postlaryny Telegram kanalyňyza iberýän we **Render.com** mugt sagatlaryny tygşytlaýan **Webhook Awto-Oýanma** režimli Python boty.

## 💤 Render Wagtyny Tygşytlaýan Webhook Awto-Oýanma

- Hemişelik oýaryjy (**Keep-Alive / Self-Pinger**) başlangyçda **öçüriki** (`ENABLE_KEEP_ALIVE=false`). **UptimeRobot gerek däl!**
- Bot boş duranda Render 15 minutdan awtomatiki **uka gidýär** we mugt sagatlaryňyzy boş sarp etmeýär.
- Telegramda ýazan badyňyza Telegram göni Render URL-iňize HTTPS Webhook soragyny iberip, boty **awtomatiki oýarýar** (ilkinji jogap ~20–50 sekunt, soňkylary şol bada).
- Lokal ýa-da HTTPS bolmadyk serwerde (`RENDER_EXTERNAL_URL` ýok bolsa) bot awtomatiki **Polling** režiminde işleýär.

## 🔒 Hemişelik `-100...` Kanal ID Baglanyşygy

1. Boty kanalyňyzda **Administrator** (`Post Messages` açyk) ediň.
2. Botuň içinde **«⚙️ Kanaly Sazlamak»** basyp `/setchannel @täze_username` ýazyň ýa-da kanalyňyzdan islendik bir habary göni bota **Forward (Переслать)** ediň.
3. Bot kanaly barlap, onuň üýtgemeýän **`-100...` ID-sini** ýatda saklaýar.
4. Geljekde kanalyň ady ýa-da `@username`-i üýtgese hem postlar kesilmeýär we postdaky kanal salgysy awtomatiki täzelenýär.
5. Render täzeden deploy edilende ýitmezligi üçin Render → **Environment** → `CHANNEL_ID` = `-100...` goýuň.

## 🚀 GitHub & Render.com-da Täzelemek

1. GitHub repository-ňyza şu täzelenen faýllary ýükläň (`main.py`, `post_config.json`, `requirements.txt`, `Procfile`).
2. Render Environment üýtgeýjileri:
   - `BOT_TOKEN` = BotFather tokeniňiz
   - `ADMIN_ID` = `6640701495`
   - `CHANNEL_ID` = kanalyňyzyň `-100...` ID-si (Forward eden badyňyza bot berýär)
   - `RUN_MODE` = `auto` (başlangyç sazlama)
   - `ENABLE_KEEP_ALIVE` = `false` (wagty tygşytlaýar)
   - `RENDER_EXTERNAL_URL` — Render özbaşdak goşýar (Webhook şunuň arkaly işleýär).
3. Start Command: `python3 main.py`
4. UptimeRobot bar bolsa, indi **öçürip (pause/delete)** bilersiňiz — şonda Render wagtyňyz boş ýere sarp edilmez!
