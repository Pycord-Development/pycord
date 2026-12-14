"""
The MIT License (MIT)

Copyright (c) 2021-present Pycord Development

Permission is hereby granted, free of charge, to any person obtaining a
copy of this software and associated documentation files (the "Software"),
to deal in the Software without restriction, including without limitation
the rights to use, copy, modify, merge, publish, distribute, sublicense,
and/or sell copies of the Software, and to permit persons to whom the
Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in
all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS
OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING
FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER
DEALINGS IN THE SOFTWARE.
"""

from discord.embeds import EmbedAuthor, EmbedFooter


def test_embed_author_roundtrip_preserves_proxy_icon_url():
    author_dict = {
        "name": "some name",
        "icon_url": "https://someurl",
        "proxy_icon_url": "https://proxy-url",
        "url": "https://a",
    }
    author = EmbedAuthor.from_dict(author_dict)
    assert author.to_dict() == author_dict


def test_embed_footer_roundtrip_preserves_proxy_icon_url():
    footer_dict = {
        "text": "hi",
        "icon_url": "https://icon",
        "proxy_icon_url": "https://proxy",
    }
    footer = EmbedFooter.from_dict(footer_dict)
    assert footer.to_dict() == footer_dict
