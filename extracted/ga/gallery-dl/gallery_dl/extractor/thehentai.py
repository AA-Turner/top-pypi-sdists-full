# -*- coding: utf-8 -*-

# Copyright 2026 Mike Fährmann
#
# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License version 2 as
# published by the Free Software Foundation.

"""Extractors for https://thehentai.net/"""

from .common import GalleryExtractor, Extractor, Message
from .. import text

BASE_PATTERN = r"(?:https?://)?((?:en\.|www\.)?thehentai\.net)"


class ThehentaiGalleryExtractor(GalleryExtractor):
    category = "thehentai"
    subcategory = "gallery"
    root = "https://thehentai.net"
    filename_fmt = "{num:>03}.{extension}"
    directory_fmt = ("{category}", "{title}")
    archive_fmt = "{slug}_{num}"
    pattern = BASE_PATTERN + r"/(?!tag/|category/)([^/?#]+)"
    example = "https://thehentai.net/TITLE"

    def __init__(self, match):
        domain, path = match.groups()
        self.root = "https://" + domain
        self.lang = "en" if domain.startswith("en.") else "pt"
        url = f"https://{domain}/{path}/"
        GalleryExtractor.__init__(self, match, url)

    def metadata(self, page):
        extr = text.extract_from(page)
        return {
            "slug": self.groups[1],
            "title": ((v := extr('class="post_title', "</")) and
                      text.unescape(v[v.rfind(">")+1:])),
            "cover": (self.root + extr('<img src="', '"')
                      .replace("-300x400.", ".")),
            "date": ((v := extr('class="ico-date"></i><', '</')) and
                     self._parse_datetime(v[v.rfind(">")+1:])),
            "date_updated": ((v := extr('class="ico-update"></i><', '</')) and
                             self._parse_datetime(v[v.rfind(">")+1:])),
            "categories": [t[1:] for t in text.split_html(extr(
                'class="ico-category"></i></div>', '</div'))],
            "tags": [t[1:] for t in text.split_html(
                     extr('class="ico-tags"></i></div>', '</div>'))],
            "artist": ((v := extr('class="ico-artist"></i><', '</div')) and
                       text.extr(v, '">@', "<")),
            "group": ((v := extr('class="ico-group"></i><', '</div')) and
                      text.extr(v, '">#', "<")),
            "series": ((v := extr('class="ico-serie"></i><', '</div')) and
                       text.extr(v, '">#', "<")),
            "parody": [t[1:] for t in text.split_html(
                       extr('class="ico-parody"></i></div>', '</div'))],
            "characters": [t[1:] for t in text.split_html(
                           extr('class="ico-character"></i></div>', '</div'))],
            "views": ((v := extr('class="ico-views"></i><', '</')) and
                      text.parse_int(v[v.rfind(">")+1:])),
            "lang": self.lang,
        }

    def _parse_datetime(self, dt_string):
        if self.lang == "pt":
            for pt, en in (
                ("jan", "Jan"), ("fev", "Feb"), ("mar", "Mar"),
                ("abr", "Apr"), ("mai", "May"), ("jun", "Jun"),
                ("jul", "Jul"), ("ago", "Aug"), ("set", "Sep"),
                ("out", "Oct"), ("nov", "Nov"), ("dez", "Dec"),
            ):
                if pt in dt_string:
                    dt_string = dt_string.replace(pt, en)
                    break
        return self.parse_datetime(dt_string, "%d %b %Y")

    def images(self, page):
        root = self.root
        html = text.extr(page, 'class="post_imgs', 'class="clearfix')
        return [
            (root + path.replace("-300x400.", "."), None)
            for path in text.extract_iter(html, '<img src="', '"')
        ]


class ThehentaiTagExtractor(Extractor):
    category = "thehentai"
    subcategory = "tag"
    root = "https://thehentai.net"
    pattern = BASE_PATTERN + r"(/(?:tag|category)/[^/?#]+)(?:/page/(\d+))?"
    example = "https://thehentai.net/tag/TAG"

    def items(self):
        domain, path, pnum = self.groups
        root = "https://" + domain
        base = f"{root}{path}/page/"
        data = {"_extractor": ThehentaiGalleryExtractor}
        if not pnum:
            pnum = "1"

        while True:
            page = self.request(f"{base}{pnum}/").text
            extr = text.extract_from(page)

            while extr('class="gridPosts', ">"):
                path = text.unescape(extr('href="', '"'))
                yield Message.Queue, root + path, data

            pnum_last = pnum
            pos = page.find('> > </a>')
            href = text.rextr(page, 'href="', '"', pos)
            pnum = text.extr(href, "/page/", "/")
            if not pnum or pnum == pnum_last:
                break
