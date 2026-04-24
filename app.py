import os
import re
from collections import defaultdict
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query
from TikTokApi import TikTokApi

MS_TOKEN = os.environ.get("MS_TOKEN", "")
HASHTAG_RE = re.compile(r"#[\wÀ-￿]+")

api: TikTokApi | None = None


@asynccontextmanager
async def lifespan(_app: FastAPI):
    global api
    api = TikTokApi()
    await api.create_sessions(
        ms_tokens=[MS_TOKEN] if MS_TOKEN else None,
        num_sessions=1,
        sleep_after=3,
        headless=True,
    )
    yield
    if api:
        await api.close_sessions()


app = FastAPI(lifespan=lifespan)


@app.get("/health")
async def health():
    return {"ok": True, "ms_token_set": bool(MS_TOKEN)}


@app.get("/trending")
async def trending(
    country: str = Query("US"),
    count: int = Query(60, ge=1, le=100),
):
    if not api:
        raise HTTPException(503, "api not ready")
    tag_counts: dict[str, int] = defaultdict(int)
    tag_views: dict[str, int] = defaultdict(int)
    sounds: dict[tuple[str, str], dict] = {}
    sample_size = 0
    try:
        async for video in api.trending.videos(count=count):
            sample_size += 1
            text = video.as_dict.get("desc", "") or ""
            views = video.as_dict.get("stats", {}).get("playCount", 0) or 0
            for raw in HASHTAG_RE.findall(text):
                tag = raw.lower()
                tag_counts[tag] += 1
                tag_views[tag] += views
            music = video.as_dict.get("music", {}) or {}
            title = music.get("title") or ""
            author = music.get("authorName") or ""
            if title:
                key = (title, author)
                prev = sounds.setdefault(
                    key,
                    {
                        "title": title,
                        "author": author,
                        "count": 0,
                        "total_views": 0,
                        "url": music.get("playUrl") or "",
                    },
                )
                prev["count"] += 1
                prev["total_views"] += views
    except Exception as e:
        raise HTTPException(502, f"tiktok-api error: {e}")

    hashtags = [
        {
            "tag": tag,
            "rank": i + 1,
            "publish_count": tag_counts[tag],
            "video_views": tag_views[tag],
            "url": f"https://www.tiktok.com/tag/{tag[1:]}",
        }
        for i, tag in enumerate(
            sorted(tag_counts, key=tag_counts.get, reverse=True)[:40]
        )
    ]
    songs = [
        {
            "title": s["title"],
            "author": s["author"],
            "rank": i + 1,
            "uses": s["count"],
            "total_views": s["total_views"],
            "url": s["url"],
        }
        for i, s in enumerate(
            sorted(
                sounds.values(),
                key=lambda x: (x["count"], x["total_views"]),
                reverse=True,
            )[:40]
        )
    ]
    return {
        "source": "tiktok-selfhost",
        "country": country,
        "hashtags": hashtags,
        "songs": songs,
        "sample_size": sample_size,
    }
