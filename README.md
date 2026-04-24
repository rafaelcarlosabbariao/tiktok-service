# tiktok-service

FastAPI wrapper around [davidteather/TikTok-Api](https://github.com/davidteather/TikTok-Api), used by McWhy to pull trending hashtags and sounds without a third-party proxy.

## Endpoints

- `GET /health` — returns `{"ok": true, "ms_token_set": bool}`
- `GET /trending?country=US&count=60` — returns `{source, country, hashtags[], songs[], sample_size}`

## Deploy (Render.com free tier)

1. Push this repo to GitHub
2. render.com → New → Web Service → connect the repo
3. Docker runtime, free plan
4. Set env var `MS_TOKEN` with a fresh value from tiktok.com cookies (F12 → Application → Cookies → msToken)
5. Deploy

First build takes ~5 min (pulls Chromium). Cold starts are 30–60s after 15 min idle.

## When it breaks

- `/trending` returning 502 → msToken expired. Grab a fresh one, update Render env var, redeploy.
- Library signature errors → bump `TikTokApi` version in `requirements.txt`, redeploy.

## Local dev

```
pip install -r requirements.txt
playwright install chromium
MS_TOKEN=... uvicorn app:app --reload
```
