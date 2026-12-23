# Earning Online KE — unattended YouTube automation

This automation runs in GitHub Actions cloud runners; your PC does not need to be on.

## What it does

- Checks daily at 07:00 Africa/Nairobi and publishes only when at least 70 hours have passed since the channel's latest upload.
- Samples recent Kenyan YouTube search results and the channel's own video/Analytics performance.
- Uses OpenAI Responses with live web search to choose a fresh topic and research current opportunities.
- Requires at least four opportunity pages to pass a live HTTPS/HTTP 2xx check. It refuses to publish a thin episode.
- Builds a narrated 1080p MP4, website screenshots, captions and a custom thumbnail through build.py.
- Uploads directly through the official YouTube Data API with privacy set to public, then applies the thumbnail and attempts playlist insertion.
- Creates/reads YouTube Reporting API's channel_reach_basic_a1 reach report, which supplies thumbnail impressions and click-through rate after reports become available.
- Reads channel Analytics metrics such as views, watch time, average view duration and average view percentage.
- For an existing video with at least 500 reported impressions and CTR below 2.5%, it can update title/description/tags and generate a revised branded thumbnail. This is a conservative heuristic, not a promise of better performance.
- Keeps output artifacts and source checks for 30 days.

The 70-hour check uses the latest uploaded video on the channel, so a video uploaded manually also delays the next automated upload. The GitHub schedule is a daily 07:00 Nairobi check; actual start time can be delayed by GitHub queueing.

## One-time setup still required

The code is committed, but public unattended uploads cannot work until the secrets below are configured. Do not put credentials in source files, workflow YAML, issues, commits or ChatGPT.

### 1. Google Cloud / YouTube APIs

In Google Cloud Console, create or select a project and enable:
- YouTube Data API v3
- YouTube Analytics API
- YouTube Reporting API

Create an OAuth 2.0 Client ID for a Desktop application and download its JSON file. Rename it client_secret.json and keep it on your own computer only.

Use Python 3.11 or newer on your computer:
pip install google-auth-oauthlib

Download authorize_youtube.py from this folder, put it beside client_secret.json, then run:
python authorize_youtube.py

Sign in to the Google account that owns the Earning Online KE YouTube channel and approve the requested scopes. Copy the refresh token printed in the terminal. Never send it to anyone. For unattended operation, the OAuth consent configuration must allow a long-lived refresh token; Google External apps left in Testing can issue refresh tokens that expire after seven days. Publish/configure the consent screen appropriately and complete any verification Google requires for the scopes you request.

### 2. Add GitHub repository secrets

Open https://github.com/Fredymugash/fredteck/settings/secrets/actions and add these repository secrets:

- OPENAI_API_KEY — an OpenAI API key with API billing enabled. ChatGPT subscription does not include API usage.
- YOUTUBE_CLIENT_ID — from the Google OAuth Desktop client.
- YOUTUBE_CLIENT_SECRET — from the same client.
- YOUTUBE_REFRESH_TOKEN — printed by authorize_youtube.py.

Optional repository variables:
- OPENAI_MODEL — defaults to gpt-6.3-astra.
- YOUTUBE_PLAYLIST_ID — playlist ID to receive new videos (the existing playlist ID is used in the episode schema).

Do not commit client_secret.json, refresh tokens or API keys. Do not paste them into ChatGPT.

### 3. Enable the workflow

Open https://github.com/Fredymugash/fredteck/actions. Enable **Earning Online KE - automatic research, video and YouTube publishing** if GitHub shows it as disabled. After the secrets are configured, use **Run workflow** once to test the first end-to-end run. The 72-hour gate still applies unless the channel has never uploaded a video.

## Important operating notes

- Scheduled run: daily at 07:00 Africa/Nairobi; publication only when at least 70 hours have elapsed. GitHub can queue a scheduled run later than its cron time.
- YouTube public publishing is an automatic public action once the OAuth token is configured. There is no per-video approval step in this workflow.
- Research must find at least four pages that respond successfully. Anti-bot pages, closed listings and country eligibility that is not explicitly stated may be excluded. If evidence is weak, the run fails rather than inventing an opportunity.
- YouTube reach reports are delayed; the first Reporting API report can take up to 48 hours after the reporting job is created. Initial runs may show views/watch-time but not impressions/CTR.
- Low-CTR edits are gated by 500 impressions and a 2.5% CTR threshold. A low sample size or unavailable report does not trigger automatic metadata changes.
- GitHub Actions artifacts expire after 30 days. They are for review/recovery, not permanent media storage.
- OpenAI API and Google API usage may incur charges or quota restrictions. Set billing limits and monitor API usage.
- Public GitHub repositories can have scheduled workflows disabled after 60 days without repository activity; check the Actions page if scheduled runs stop.
