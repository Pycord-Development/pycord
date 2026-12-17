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

from __future__ import annotations

from collections.abc import Iterable, Sequence
from typing import TYPE_CHECKING, cast

from typing_extensions import override

from discord.channel import TextChannel
from discord.flags import MemberCacheFlags
from discord.guild import Guild
from discord.http import HTTPClient, Route
from discord.utils import _MissingSentinel

if TYPE_CHECKING:
    from discord.file import File
    from discord.state import ConnectionState
    from discord.types.guild import Guild as GuildPayload


def _make_guild_payload(guild_id: int = 999, name: str = "Test Guild") -> GuildPayload:
    return {
        "id": guild_id,
        "name": name,
        "icon": None,
        "splash": None,
        "discovery_splash": None,
        "emojis": [],
        "features": [],
        "description": None,
        "owner_id": 1,
        "afk_channel_id": None,
        "afk_timeout": 300,
        "verification_level": 0,
        "default_message_notifications": 0,
        "explicit_content_filter": 0,
        "roles": [],
        "mfa_level": 0,
        "nsfw_level": 0,
        "application_id": None,
        "system_channel_id": None,
        "system_channel_flags": 0,
        "rules_channel_id": None,
        "vanity_url_code": None,
        "banner": None,
        "premium_tier": 0,
        "preferred_locale": "en-US",
        "public_updates_channel_id": None,
        "safety_alerts_channel_id": None,
        "incidents_data": None,
    }


class _DummyHTTP:
    def __init__(self) -> None:
        self.calls: list[tuple[int, object, dict[str, object]]] = []

    async def edit_guild(
        self,
        guild_id: int,
        *,
        reason: object = None,
        **fields: object,
    ) -> GuildPayload:
        self.calls.append((guild_id, reason, fields))
        updated_name = fields.get("name")
        return _make_guild_payload(
            guild_id=guild_id,
            name=updated_name if isinstance(updated_name, str) else "Test Guild",
        )


class _DummyState:
    def __init__(self, http: _DummyHTTP) -> None:
        self.http: _DummyHTTP = http
        self.member_cache_flags: MemberCacheFlags = MemberCacheFlags.none()
        self.self_id: int = 1


class _CapturingHTTPClient(HTTPClient):
    calls: list[tuple[Route, dict[str, object] | None, str | None]] = []

    @classmethod
    def create(cls) -> _CapturingHTTPClient:
        instance = cls.__new__(cls)
        instance.calls = []
        return instance

    @override
    async def request(
        self,
        route: Route,
        *,
        files: Sequence[File] | None = None,
        form: Iterable[dict[str, object]] | None = None,
        json: dict[str, object] | None = None,
        reason: str | None = None,
        **kwargs: object,
    ) -> dict[str, object]:
        del files, form, kwargs
        self.calls.append((route, json, reason))
        return {}


def _make_guild() -> tuple[Guild, _DummyHTTP]:
    http = _DummyHTTP()
    state = cast("ConnectionState", cast(object, _DummyState(http)))
    guild = Guild(data=_make_guild_payload(), state=state)
    return guild, http


def _make_text_channel(channel_id: int) -> TextChannel:
    channel = TextChannel.__new__(TextChannel)
    channel.id = channel_id
    return channel


async def test_guild_edit_safety_alerts_channel_sets_id() -> None:
    guild, http = _make_guild()
    channel = _make_text_channel(123456)

    updated = await guild.edit(safety_alerts_channel=channel)

    assert len(http.calls) == 1
    guild_id, reason, fields = http.calls[0]
    assert guild_id == 999
    assert isinstance(reason, _MissingSentinel)
    assert fields == {"safety_alerts_channel_id": 123456}
    assert updated.id == 999


async def test_guild_edit_safety_alerts_channel_none_clears() -> None:
    guild, http = _make_guild()

    await guild.edit(safety_alerts_channel=None)

    assert len(http.calls) == 1
    _, _, fields = http.calls[0]
    assert "safety_alerts_channel_id" in fields
    assert fields["safety_alerts_channel_id"] is None


async def test_guild_edit_safety_alerts_channel_omitted_not_sent() -> None:
    guild, http = _make_guild()

    await guild.edit(name="Updated")

    assert len(http.calls) == 1
    _, _, fields = http.calls[0]
    assert "safety_alerts_channel_id" not in fields
    assert fields == {"name": "Updated"}


async def test_guild_edit_safety_alerts_channel_with_reason_and_other_fields() -> None:
    guild, http = _make_guild()
    channel = _make_text_channel(123456)

    await guild.edit(
        safety_alerts_channel=channel,
        name="Updated",
        reason="audit",
    )

    assert len(http.calls) == 1
    _, reason, fields = http.calls[0]
    assert reason == "audit"
    assert fields == {
        "name": "Updated",
        "safety_alerts_channel_id": 123456,
    }
    assert "features" not in fields


async def test_http_edit_guild_allows_safety_alerts_channel_id() -> None:
    http = _CapturingHTTPClient.create()

    await http.edit_guild(999, safety_alerts_channel_id=123456, reason="r")
    await http.edit_guild(999, safety_alerts_channel_id=None, unsupported_key="drop")

    assert len(http.calls) == 2

    route1, json1, reason1 = http.calls[0]
    assert route1.method == "PATCH"
    assert route1.path == "/guilds/{guild_id}"
    assert json1 == {"safety_alerts_channel_id": 123456}
    assert reason1 == "r"

    route2, json2, reason2 = http.calls[1]
    assert route2.method == "PATCH"
    assert route2.path == "/guilds/{guild_id}"
    assert json2 == {"safety_alerts_channel_id": None}
    assert reason2 is None
