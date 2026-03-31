# 🤖 Job Alert Bot — LinkedIn & Naukri → Telegram

Automatically monitors LinkedIn and Naukri for Data Science fresher jobs in Bengaluru
and sends new listings to your Telegram every 30 minutes.

---

## 📁 Files
```
job-bot/
├── bot.py            # Main bot script
├── requirements.txt  # Python dependencies
├── render.yaml       # Render deployment config
└── README.md
```

---

## ⚡ Setup Guide (Step by Step)

### Step 1 — Create your Telegram Bot
1. Open Telegram → search **@BotFather**
2. Send `/newbot`
3. Give it a name: `JobAlertBot`
4. Give it a username: `myjobalert_bot` (must end in _bot)
5. BotFather gives you a **TOKEN** → copy it 📋

### Step 2 — Get your Chat ID
1. Search your new bot in Telegram → click **START**
2. Open this URL in your browser (replace TOKEN):
   ```
   https://api.telegram.org/bot<TOKEN>/getUpdates
   ```
3. You'll see a JSON response → find `"chat":{"id": 123456789}`
4. That number is your **CHAT_ID** → copy it 📋

### Step 3 — Test locally (optional)
```bash
# Install dependencies
pip install -r requirements.txt

# Set env variables (Mac/Linux)
export TELEGRAM_TOKEN="your_token_here"
export TELEGRAM_CHAT_ID="your_chat_id_here"

# Run
python bot.py
```

### Step 4 — Deploy on Render (FREE, runs 24/7)
1. Push this folder to a **GitHub repo** (even private works)
2. Go to [render.com](https://render.com) → Sign up free
3. Click **New → Background Worker**
4. Connect your GitHub repo
5. Render auto-detects `render.yaml` ✅
6. Go to **Environment** tab → Add:
   - `TELEGRAM_TOKEN` = your token
   - `TELEGRAM_CHAT_ID` = your chat id
7. Click **Deploy** 🚀

Your bot is now live 24/7 for FREE!

---

## 🎛 Customization

Edit `bot.py` to change:
```python
KEYWORDS = ["data science fresher", ...]  # add/remove keywords
LOCATION = "Bengaluru"                    # change city
CHECK_INTERVAL_MINUTES = 30              # change frequency
```

---

## 🛠 How It Works
```
Every 30 min
    ↓
Scrape LinkedIn (public job search, no login)
Scrape Naukri (public job search, no login)
    ↓
Compare with seen_jobs.json
    ↓
New job found? → Send Telegram message
    ↓
Sleep until next cycle
```

---

## ⚠️ Notes
- LinkedIn/Naukri may occasionally block scrapers. If alerts stop, re-deploy.
- Seen jobs are stored in `seen_jobs.json` — delete it to reset and re-send all jobs.
- Free Render plan spins down after inactivity — use the **Background Worker** type (not Web Service) to avoid this.
