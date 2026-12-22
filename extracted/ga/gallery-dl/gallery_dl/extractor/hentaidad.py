# -*- coding: utf-8 -*-

# Copyright 2026 Mike Fährmann
#
# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License version 2 as
# published by the Free Software Foundation.

"""Extractors for https://hentaidad.com/"""

from .common import GalleryExtractor, Extractor, Message
from .. import text

BASE_PATTERN = r"(?:https?://)?(?:www\.)?hentaidad\.com"


class HentaidadExtractor(Extractor):
    category = "hentaidad"
    root = "https://hentaidad.com"

    def items(self):
        data = {"_extractor": HentaidadGalleryExtractor}
        base = self.root

        for path in self.galleries():
            yield Message.Queue, base + path, data

    def _pagination(self, url):
        while True:
            page = self.request(url).text

            yield from text.extract_iter(
                page, 'class="archive-card-link" href="', '"')

            next = text.extr(page, ' rel="next" href="', '"')
            if not next:
                break
            url = text.urljoin(self.root, text.unescape(next))


class HentaidadGalleryExtractor(GalleryExtractor):
    category = "hentaidad"
    root = "https://hentaidad.com"
    directory_fmt = ("{category}", "{gallery_id:?/ /}{title}")
    filename_fmt = "{num:>04}.{extension}"
    archive_fmt = "{gallery_id|slug}_{num}"
    pattern = BASE_PATTERN + r"(/(?!search\b|hentai/)[\w-]*)"
    example = "https://hentaidad.com/SLUG-12345"

    def metadata(self, page):
        graph = self._extract_jsonld(page)["@graph"]
        web = graph[0]
        gal = graph[-1]
        img = self.image = gal["image"]

        name = web["name"]
        if name.endswith(" | Hentaidad"):
            name = name[:-12]

        url = web["url"]
        slug = url[url.rfind("/")+1:]
        try:
            gid = int(slug[slug.rfind("-")+1:])
        except Exception:
            gid = 0

        return {
            "gallery_id": gid,
            "slug" : slug,
            "title": name,
            "description": web["description"],
            "lang" : web["inLanguage"],
            "date" : self.parse_datetime_iso(gal["datePublished"]),
            "cover": img.pop(0),
        }

    def images(self, page):
        return [(url, None) for url in self.image]


class HentaidadSearchExtractor(HentaidadExtractor):
    subcategory = "search"
    pattern = BASE_PATTERN + r"/search/?\?([^#]+)"
    example = "https://hentaidad.com/search?q=QUERY"

    def galleries(self):
        url = f"{self.root}/search?{self.groups[0]}"
        return self._pagination(url)


class HentaidadTagExtractor(HentaidadExtractor):
    subcategory = "tag"
    pattern = BASE_PATTERN + r"/hentai/(.+)"
    example = "https://hentaidad.com/hentai/TAG"

    def galleries(self):
        url = f"{self.root}/hentai/{self.groups[0]}"
        return self._pagination(url)
