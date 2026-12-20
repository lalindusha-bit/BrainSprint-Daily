# `@BrainSprintAppBot` — BotFather & Adsgram Setup Pack

## 1. `@BotFather` Copy-Paste Settings

Open [@BotFather](https://t.me/BotFather) in Telegram, select `/mybots` -> `@BrainSprintAppBot` -> **Edit Bot**:

### About Text (`/setabouttext`)
```text
⚡ 60-second daily skill quiz! Answer 5 fast questions every day, build your streak, and climb the leaderboard.
```

### Description Text (`/setdescription`)
```text
🧠 Welcome to BrainSprint Daily!

• 5 fast questions in 60 seconds
• Daily streaks & 7-day level map
• Global leaderboard & referral rewards (+50 coins each)

Tap Start or /play below to launch today's sprint!
```

### Bot Commands (`/setcommands`)
```text
start - Launch BrainSprint Daily & open the Mini App
play - Start today's 60-second quiz sprint
```

### Bot Logo (`/setuserpic`)
Upload your square `512x512` PNG logo for `@BrainSprintAppBot` in `@BotFather`.

---

## 2. Register the Telegram Webhook (One Call After Deploy)

Once Render finishes deploying and `TELEGRAM_BOT_TOKEN` + `ADMIN_SECRET` are set in Render Environment Variables, run:

```bash
curl -X POST "https://brainsprint-daily.onrender.com/api/admin/set-webhook" \
  -H "X-Admin-Secret: YOUR_ADMIN_SECRET"
```

---

## 3. Adsgram 3-Step Checklist (`ADSGRAM_BLOCK_ID`)

1. Sign in at **https://partner.adsgram.ai** and add your Telegram Mini App (`@BrainSprintAppBot` / `https://brainsprint-daily.onrender.com`).
2. Create a **Rewarded Video** ad unit and copy its numeric **Block ID** (`ADSGRAM_BLOCK_ID`).
3. Open **Render Dashboard -> BrainSprint-Daily -> Environment**, add `ADSGRAM_BLOCK_ID=<your_block_id>`, and save (Render will auto-redeploy with live rewarded ads enabled).
