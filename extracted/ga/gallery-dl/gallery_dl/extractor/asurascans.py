# -*- coding: utf-8 -*-

# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License version 2 as
# published by the Free Software Foundation.

"""Extractors for https://asurascans.com/"""

from .common import ChapterExtractor, MangaExtractor
from .. import text, util

BASE_PATTERN = r"(?:https?://)?(?:www\.)?asurascans\.com"


class AsurascansBase():
    """Base class for asurascans extractors"""
    category = "asurascans"
    root = "https://asurascans.com"
    cookies_domain = ".asurascans.com"
    browser = "firefox"

    def _extract_islands(self, page):
        results = []
        for match in text.re(
                r'<astro-island[^>]*props="([^"]+)').finditer(page):
            try:
                raw = util.json_loads(text.unescape(match[1]))
                if raw.__class__ is dict:
                    results.append(_unastro(raw))
            except Exception:
                continue
        return results

    def _parse_chapter_number(self, number):
        if number is None:
            return 0, ""
        chapter, sep, minor = str(number).partition(".")
        if minor == "0":
            sep = minor = ""
        return text.parse_int(chapter), sep + minor


class AsurascansChapterExtractor(AsurascansBase, ChapterExtractor):
    """Extractor for manga chapters from asurascans.com"""
    pattern = BASE_PATTERN + r"(/comics/[^/?#]+/chapters?/[^/?#]+)"
    example = "https://asurascans.com/comics/TITLE/chapter/1"

    def metadata(self, page):
        try:
            self._props = props = self._extract_islands(page)[0]
        except Exception:
            raise self.exc.AbortExtraction("Unable to find chapter data")

        chapter, minor = self._parse_chapter_number(props.get("chapterNumber"))

        if props.get("isLocked") and not props.get("pages"):
            self.log.warning(
                "Chapter %s%s is locked (premium/login required)",
                chapter, minor)

        return {
            "manga"        : props.get("seriesName") or "",
            "manga_id"     : props.get("seriesId"),
            "chapter_id"   : props.get("chapterId"),
            "chapter"      : chapter,
            "chapter_minor": minor,
            "title"        : props.get("chapterTitle") or "",
            "date"         : self.parse_datetime_iso(
                props.get("chapterPublishedAt")),
            "locked"       : bool(props.get("isLocked")),
            "premium"      : bool(props.get("isPremium")),
            "lang"         : "en",
        }

    def images(self, _):
        return [
            (url, page)
            for page in self._props.get("pages") or ()
            if page and (url := page.get("url"))
        ]


class AsurascansMangaExtractor(AsurascansBase, MangaExtractor):
    """Extractor for manga from asurascans.com"""
    chapterclass = AsurascansChapterExtractor
    pattern = BASE_PATTERN + r"(/comics/[^/?#]+)/?$"
    example = "https://asurascans.com/comics/TITLE"

    def chapters(self, page):
        series_meta = {}
        raw_chapters = None

        for props in self._extract_islands(page):
            if "title" in props and "genres" in props:
                series_meta = {
                    "manga"   : props.get("title") or "",
                    "manga_id": props.get("seriesId"),
                    "author"  : props.get("author") or "",
                    "artist"  : props.get("artist") or "",
                    "status"  : props.get("status") or "",
                    "type"    : props.get("type") or "",
                    "lang"    : "en",
                    "genres"  : [
                        g["name"] for g in props.get("genres") or ()
                        if g.__class__ is dict and "name" in g
                    ],
                }
            elif "chapters" in props:
                raw_chapters = props.get("chapters") or ()

        if raw_chapters is None:
            raise self.exc.AbortExtraction("Unable to find chapters")

        results = []
        base = self.page_url + "/chapter/"
        for ch in raw_chapters:
            if ch.__class__ is not dict or (num := ch.get("number")) is None:
                continue

            chapter, minor = self._parse_chapter_number(num)
            results.append((base + str(num), {
                **series_meta,
                "chapter"   : chapter,
                "chapter_minor": minor,
                "chapter_id": ch.get("id") or 0,
                "title"     : ch.get("title") or "",
                "premium"   : bool(ch.get("is_premium")),
                "date"      : self.parse_datetime_iso(ch.get("published_at")),
            }))
        return results


def _unastro(val):
    if val.__class__ is list:
        if val[0]:
            return [_unastro(item) for item in val[1]]
        if len(val) < 2:
            return None
        val = val[1]
    if val.__class__ is dict:
        for k, v in val.items():
            val[k] = _unastro(v)
    return val
