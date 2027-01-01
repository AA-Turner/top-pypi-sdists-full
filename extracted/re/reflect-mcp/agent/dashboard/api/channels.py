# @scry.entry
# id: code.dashboard-api-channels~0f67fab7
# kind: code
# status: active
# weight: 0.65
# tags: ["topic:dashboard", "dashboard", "topic:api", "api",
#        "topic:channels", "channels", "topic:react-migration",
#        "react-migration", "scope:reflect-mcp", "reflect-mcp"]
# summary: >
#   GET /api/v1/channels, GET /api/v1/channels/posts and POST
#   /api/v1/channels/posts (React migration unit P9, design 5.6 rows 25 to
#   27; spec.reflect-dashboard-channels FR1 to FR7). The list returns every
#   channel in the legacy order with its type, closed flag, post count,
#   last post time, header description, instances_posted and members
#   counts and the unread stamps (epoch seconds, the unit of the
#   per-browser chk.seen store), plus `default`, the most recently active
#   channel. Posts are structured items (idx, key, at, track, instance,
#   originator, heads_up, avatar, body), never HTML: with no cursor the
#   last 50, or 20 above a `post` key; `before` gives the 50 older;
#   `after` gives everything newer (the 5 s tail). prev_cursor and
#   next_cursor are the indexes to pass back. The POST appends one
#   originator post (201) through agent.lib.channels.originator_post: 404
#   unknown channel, 400 channel_closed, 422 for an empty or oversized
#   body. All GETs are conditional (ETag from the posts and meta files).
#   Also: channels api, channel posts json, composer post api, tail
#   cursor after, load older before, post permalink window.
# rationale: >
#   The React Channels page reads and posts only through these routes; the
#   read model is core/channels.py, shared with the legacy page.
# applies: >
#   adding a field to a channel or a post, changing the tail or paging of
#   channel posts, debugging a refused composer post, reusing the cursor
#   tail shape for the wake log
# seeded_questions:
#   - "What does GET /api/v1/channels return?"
#   - "How does the React channels page tail new posts?"
#   - "How does the dashboard composer post to a channel through the API?"
#   - "channels posts api after before post cursor"
# @scry.entry.end
# @scry.bind p9-api design.reflect-dashboard-react-migration~5ce94ef1 section 5.6, rows 25 to 27
"""/api/v1/channels: the channel list, a channel's posts, the composer."""
from __future__ import annotations

import datetime as dt
from typing import Literal

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from agent.dashboard.api.http import ApiError, conditional_json, track_selection
from agent.dashboard.core import channels as core
from agent.dashboard.core.paths import PATHS
from agent.lib.channels import is_originator_post


class Channel(BaseModel):
    id: str
    name: str
    type: Literal["live", "topic"]
    closed: bool
    post_count: int
    last_at: str | None
    description: str
    instances_posted: int
    members: int
    member_names: list[str]
    stamps: list[int]


class ChannelList(BaseModel):
    items: list[Channel]
    next_cursor: str | None = None
    default: str | None


class Post(BaseModel):
    idx: int
    key: str
    at: str | None
    track: str
    instance: int
    originator: bool
    heads_up: bool
    avatar: int
    body: str


class PostPage(BaseModel):
    items: list[Post]
    prev_cursor: str | None
    next_cursor: str | None
    total: int
    tag_heads_up: bool


class NewPost(BaseModel):
    channel: str
    body: str


class PostCreated(BaseModel):
    post: Post
    total: int


def _iso(ts: float) -> str | None:
    if ts <= 0:
        return None
    return dt.datetime.fromtimestamp(ts, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _post(ch: dict, idx: int) -> Post:
    p = ch["posts"][idx]
    track, inst = core.sender(p)
    orig = is_originator_post(p)
    return Post(idx=idx, key=str(p.get("at") or ""), at=_iso(core.post_ts(p)),
                track="originator" if orig else track, instance=inst, originator=orig,
                heads_up=bool(p.get("heads_up")) and not orig,
                avatar=core.avatar_class(ch["type"], track, inst),
                body=str(p.get("body") or ""))


def _page(ch: dict, start: int, end: int) -> PostPage:
    n = len(ch["posts"])
    start, end = max(0, start), min(end, n)
    return PostPage(items=[_post(ch, i) for i in range(start, end)],
                    prev_cursor=str(start) if start > 0 else None,
                    next_cursor=str(n - 1), total=n,
                    tag_heads_up=core.show_headsup_tag(ch["posts"]))


def build_router(require_user) -> APIRouter:
    router = APIRouter()

    def find(cid: str) -> dict:
        ch = core.channel_by_id(core.all_channels(PATHS.channels), cid)
        if ch is None:
            raise ApiError(404, "not_found", "No such channel.")
        return ch

    @router.get("/channels", response_model=ChannelList, operation_id="list_channels",
                responses={304: {"description": "Not modified"}})
    def list_channels(request: Request, track: str = "", _email: str = Depends(require_user)):
        root, tracks = PATHS.channels, PATHS.tracks

        def read() -> ChannelList:
            channels = core.all_channels(root)
            # ``track``: one track, or several separated by commas. It keeps
            # the live boards of those tracks and the topic channels one of
            # them is a member of or has posted in. A name with no track
            # folder is ignored.
            picked = track_selection(track, core.track_names(tracks))
            if picked:
                channels = [c for c in channels if core.of_tracks(c, picked)]
            first = core.default_channel(channels)
            items = [Channel(id=c["id"], name=c["name"], type=c["type"], closed=c["closed"],
                             post_count=c["post_count"], last_at=_iso(c["last_at"]),
                             description=core.channel_desc(c, tracks) if c["post_count"] or c["type"] == "topic" else "",
                             instances_posted=core.instances_posted(c),
                             members=len(c["members"]), member_names=core.member_names(c), stamps=core.channel_stamps(c))
                     for c in channels]
            return ChannelList(items=items, default=first["id"] if first else None)

        return conditional_json(request, ["channels", track, core.fingerprint(root)], read)

    @router.get("/channels/posts", response_model=PostPage, operation_id="list_channel_posts",
                responses={304: {"description": "Not modified"},
                           404: {"description": "No such channel"}})
    def list_posts(request: Request, channel: str,
                   after: int | None = Query(None), before: int | None = Query(None),
                   post: str = "", _email: str = Depends(require_user)):
        ch = find(channel)
        n = len(ch["posts"])

        def read() -> PostPage:
            if before is not None:
                end = max(0, min(before, n))
                return _page(ch, end - core.PAGE_SIZE, end)
            if after is not None:
                return _page(ch, after + 1, n)
            return _page(ch, *core.initial_window(ch, post))

        parts = ["channel-posts", channel, str(after), str(before), post, str(n),
                 str(ch["last_at"]), str(core.show_headsup_tag(ch["posts"]))]
        return conditional_json(request, parts, read)

    @router.post("/channels/posts", response_model=PostCreated, status_code=201,
                 operation_id="create_channel_post",
                 responses={400: {"description": "The channel is closed"},
                            404: {"description": "No such channel"}})
    def create_post(new: NewPost, _email: str = Depends(require_user)):
        ch = find(new.channel)
        if ch["closed"]:
            raise ApiError(400, "channel_closed", "This channel is closed.")
        from agent.lib.channels import originator_post
        try:
            rec = originator_post(new.channel, new.body, channels_root=PATHS.channels)
        except ValueError as exc:
            raise ApiError(422, "invalid_request", str(exc))
        ch = find(new.channel)
        posts = ch["posts"]
        idx = next((i for i in range(len(posts) - 1, -1, -1)
                    if posts[i].get("at") == rec["at"] and posts[i].get("body") == rec["body"]
                    and is_originator_post(posts[i])), len(posts) - 1)
        body = PostCreated(post=_post(ch, idx), total=len(posts))
        return JSONResponse(body.model_dump(mode="json"), status_code=201)

    return router
