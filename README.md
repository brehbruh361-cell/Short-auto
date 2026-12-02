# Short-auto

Automated YouTube Shorts pipeline running on GitHub Actions (no phone needs to stay on).

## What it does
1. Creates a new Indonesian short-video idea, narration, title, description and visual prompt with Agnes AI when `AGNES_API_KEY` is configured.
2. Rotates generators round-robin after every successful upload; if one provider is unavailable or out of quota, it skips to the next.
3. Adds Indonesian voice-over (Edge TTS), subtitles, vertical 9:16 formatting and a thumbnail.
4. Uploads the finished Short to the connected YouTube channel.

## GitHub Actions secrets
Keep API keys in **Settings → Secrets and variables → Actions → New repository secret**. Never put keys in source files or chat.

Required (existing YouTube connection):
- `YT_CLIENT_ID`
- `YT_CLIENT_SECRET`
- `YT_REFRESH_TOKEN`

Video generator:
- `AGNES_API_KEY` — create a key at the [Agnes AI platform](https://platform.agnes-ai.com/). Free/default video access is rate-limited; provider limits can change.
- Repository variable `AGNES_VIDEO_MODEL` — optional model ID; default `agnes-video-2.5-flash`.

Optional fallback:
- `BIGMODEL_API_KEY` — BigModel.io key.
- `BIGMODEL_MAX_COST_USD` — maximum allowed estimated cost per video, for example `0.10`. Leave unset or set `0` to disable this provider. The script runs a dry-run price estimate first and skips if the estimate exceeds this cap. BigModel video is pay-as-you-go; signup trial credit is not a permanent free tier.
- Repository variable `BIGMODEL_VIDEO_MODELS` — optional comma-separated model IDs tried in order, for example `seedance-2.0-fast,kling-2.6-pro,minimax-h3,vidu-q3`. Only models actually available to your key will work.
- Or use `BIGMODEL_VIDEO_MODEL` for one model ID; default `seedance-2.0-fast`.

## Schedule
Runs daily at 00:00 UTC (07:00 WIB) and can also be started manually from Actions → Shorts Auto → Run workflow.

## Important
- No provider offers guaranteed unlimited free video generation. Each successful upload advances the rotation, so the next scheduled video starts with the next configured generator. If a provider fails or runs out of quota, the script skips it and tries the next one. If all fail, it stops without uploading a fake video and retries at the next daily run.
- Never enable a paid fallback unless you understand and accept its per-video cost.
- Generated videos are set to public by default. Change `YOUTUBE_PRIVACY` in the workflow if needed.
