"""
The MIT License (MIT)

Copyright (c) 2015-2021 Rapptz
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

import io
import os
from typing import TYPE_CHECKING, Any, Literal
from urllib.parse import urlparse

import yarl

from . import utils
from .errors import DiscordException, InvalidArgument

__all__ = ("Asset",)

if TYPE_CHECKING:
    ValidStaticFormatTypes = Literal["avif", "webp", "jpeg", "jpg", "png"]
    ValidAssetFormatTypes = Literal["avif", "webp", "jpeg", "jpg", "png", "gif"]
    from .state import ConnectionState


VALID_STATIC_FORMATS = frozenset({"avif", "jpeg", "jpg", "webp", "png"})
VALID_ASSET_FORMATS = VALID_STATIC_FORMATS | {"gif"}
# Formats that can be either static or animated; the CDN serves a static frame
# unless ``animated=true`` is in the query. Explicitly doesn't work for GIF,
# those are always animated.
ANIMATED_QUERY_FORMATS = frozenset({"avif", "webp"})


MISSING = utils.MISSING


class AssetMixin:
    url: str
    _state: Any | None

    async def read(self) -> bytes:
        """|coro|

        Retrieves the content of this asset as a :class:`bytes` object.

        Returns
        -------
        :class:`bytes`
            The content of the asset.

        Raises
        ------
        DiscordException
            There was no internal connection state.
        HTTPException
            Downloading the asset failed.
        NotFound
            The asset was deleted.
        """
        if self._state is None:
            raise DiscordException("Invalid state (no ConnectionState provided)")

        return await self._state.http.get_from_cdn(self.url)

    async def save(
        self,
        fp: str | bytes | os.PathLike[str] | os.PathLike[bytes] | io.BufferedIOBase,
        *,
        seek_begin: bool = True,
    ) -> int:
        """|coro|

        Saves this asset into a file-like object.

        Parameters
        ----------
        fp: :class:`io.BufferedIOBase` | :class:`os.PathLike`
            The file-like object to save this attachment to or the filename
            to use. If a filename is passed then a file is created with that
            filename and used instead.
        seek_begin: :class:`bool`
            Whether to seek to the beginning of the file after saving is
            successfully done.

        Returns
        -------
        :class:`int`
            The number of bytes written.

        Raises
        ------
        DiscordException
            There was no internal connection state.
        HTTPException
            Downloading the asset failed.
        NotFound
            The asset was deleted.
        """

        data = await self.read()
        if isinstance(fp, io.BufferedIOBase):
            written = fp.write(data)
            if seek_begin:
                fp.seek(0)
            return written
        else:
            with open(fp, "wb") as f:
                return f.write(data)

    @property
    def cdn_name(self) -> str | None:
        """Attempts to return the filename within this asset's URL, if present."""
        parsed = urlparse(self.url)
        return os.path.basename(parsed.path)


class Asset(AssetMixin):
    """Represents a CDN asset on Discord.

    .. container:: operations

        .. describe:: str(x)

            Returns the URL of the CDN asset.

        .. describe:: len(x)

            Returns the length of the CDN asset's URL.

        .. describe:: x == y

            Checks if the asset is equal to another asset.

        .. describe:: x != y

            Checks if the asset is not equal to another asset.

        .. describe:: hash(x)

            Returns the asset's url's hash.

            This is equivalent to hash(:attr:`url`).
    """

    __slots__: tuple[str, ...] = (
        "_state",
        "_url",
        "_animated",
        "_key",
    )

    BASE = "https://cdn.discordapp.com"

    def __init__(self, state, *, url: str, key: str, animated: bool = False):
        self._state = state
        self._url = url
        self._animated = animated
        self._key = key

    @classmethod
    def _from_default_avatar(cls, state, index: int) -> Asset:
        return cls(
            state,
            url=f"{cls.BASE}/embed/avatars/{index}.png",
            key=str(index),
            animated=False,
        )

    @classmethod
    def _from_avatar(cls, state, user_id: int, avatar: str) -> Asset:
        animated = avatar.startswith("a_")
        format = "gif" if animated else "png"
        return cls(
            state,
            url=f"{cls.BASE}/avatars/{user_id}/{avatar}.{format}?size=1024",
            key=avatar,
            animated=animated,
        )

    @classmethod
    def _from_avatar_decoration(
        cls, state, user_id: int, avatar_decoration: str
    ) -> Asset:
        animated = avatar_decoration.startswith("a_")
        endpoint = (
            "avatar-decoration-presets"
            # if avatar_decoration.startswith(("v3", "v2"))
            # else f"avatar-decorations/{user_id}"
        )
        return cls(
            state,
            url=f"{cls.BASE}/{endpoint}/{avatar_decoration}.png?size=1024",
            key=avatar_decoration,
            animated=animated,
        )

    @classmethod
    def _from_user_primary_guild_tag(
        cls, state: ConnectionState, identity_guild_id: int, badge_id: str
    ) -> Asset:
        """Creates an Asset for a user's primary guild (tag) badge.

        Parameters
        ----------
        state: ConnectionState
            The connection state.
        identity_guild_id: int
            The ID of the guild.
        badge_id: str
            The badge hash/id.

        Returns
        -------
        :class:`Asset`
            The primary guild badge asset.
        """
        return cls(
            state,
            url=f"{Asset.BASE}/guild-tag-badges/{identity_guild_id}/{badge_id}.png?size=256",
            key=badge_id,
            animated=False,
        )

    @classmethod
    def _from_guild_avatar(
        cls, state, guild_id: int, member_id: int, avatar: str
    ) -> Asset:
        animated = avatar.startswith("a_")
        format = "gif" if animated else "png"
        return cls(
            state,
            url=f"{cls.BASE}/guilds/{guild_id}/users/{member_id}/avatars/{avatar}.{format}?size=1024",
            key=avatar,
            animated=animated,
        )

    @classmethod
    def _from_guild_banner(
        cls, state, guild_id: int, member_id: int, banner: str
    ) -> Asset:
        animated = banner.startswith("a_")
        format = "gif" if animated else "png"
        return cls(
            state,
            url=f"{cls.BASE}/guilds/{guild_id}/users/{member_id}/banners/{banner}.{format}?size=512",
            key=banner,
            animated=animated,
        )

    @classmethod
    def _from_icon(cls, state, object_id: int, icon_hash: str, path: str) -> Asset:
        return cls(
            state,
            url=f"{cls.BASE}/{path}-icons/{object_id}/{icon_hash}.png?size=1024",
            key=icon_hash,
            animated=False,
        )

    @classmethod
    def _from_cover_image(cls, state, object_id: int, cover_image_hash: str) -> Asset:
        return cls(
            state,
            url=f"{cls.BASE}/app-assets/{object_id}/store/{cover_image_hash}.png?size=1024",
            key=cover_image_hash,
            animated=False,
        )

    @classmethod
    def _from_collectible(
        cls, state: ConnectionState, asset: str, animated: bool = False
    ) -> Asset:
        name = "static.png" if not animated else "asset.webm"
        return cls(
            state,
            url=f"{cls.BASE}/assets/collectibles/{asset}{name}",
            key=asset,
            animated=animated,
        )

    @classmethod
    def _from_guild_image(cls, state, guild_id: int, image: str, path: str) -> Asset:
        animated = False
        format = "png"
        if path == "banners":
            animated = image.startswith("a_")
            format = "gif" if animated else "png"

        return cls(
            state,
            url=f"{cls.BASE}/{path}/{guild_id}/{image}.{format}?size=1024",
            key=image,
            animated=animated,
        )

    @classmethod
    def _from_guild_icon(cls, state, guild_id: int, icon_hash: str) -> Asset:
        animated = icon_hash.startswith("a_")
        format = "gif" if animated else "png"
        return cls(
            state,
            url=f"{cls.BASE}/icons/{guild_id}/{icon_hash}.{format}?size=1024",
            key=icon_hash,
            animated=animated,
        )

    @classmethod
    def _from_sticker_banner(cls, state, banner: int) -> Asset:
        return cls(
            state,
            url=f"{cls.BASE}/app-assets/710982414301790216/store/{banner}.png",
            key=str(banner),
            animated=False,
        )

    @classmethod
    def _from_user_banner(cls, state, user_id: int, banner_hash: str) -> Asset:
        animated = banner_hash.startswith("a_")
        format = "gif" if animated else "png"
        return cls(
            state,
            url=f"{cls.BASE}/banners/{user_id}/{banner_hash}.{format}?size=512",
            key=banner_hash,
            animated=animated,
        )

    @classmethod
    def _from_scheduled_event_image(
        cls, state, event_id: int, cover_hash: str
    ) -> Asset:
        return cls(
            state,
            url=f"{cls.BASE}/guild-events/{event_id}/{cover_hash}.png",
            key=cover_hash,
            animated=False,
        )

    @classmethod
    def _from_soundboard_sound(cls, state, sound_id: int) -> Asset:
        return cls(
            state,
            url=f"{cls.BASE}/soundboard-sounds/{sound_id}",
            key=str(sound_id),
        )

    def __str__(self) -> str:
        return self._url

    def __len__(self) -> int:
        return len(self._url)

    def __repr__(self):
        shorten = self._url.replace(self.BASE, "")
        return f"<Asset url={shorten!r}>"

    def __eq__(self, other):
        return isinstance(other, Asset) and self._url == other._url

    def __hash__(self):
        return hash(self._url)

    @property
    def url(self) -> str:
        """Returns the underlying URL of the asset."""
        return self._url

    @property
    def key(self) -> str:
        """Returns the identifying key of the asset."""
        return self._key

    def is_animated(self) -> bool:
        """Returns whether the asset is animated."""
        return self._animated

    def _with_format_url(
        self, url: yarl.URL, format: str, animated: bool = True
    ) -> tuple[yarl.URL, bool]:
        """Return ``url`` converted to ``format``, and the new animated state."""
        path, _ = os.path.splitext(url.path)
        # with_path drops the query, so rebuild it from the original URL.
        query = {k: v for k, v in url.query.items() if k != "animated"}
        is_animated = self._animated
        if self._animated and format in ANIMATED_QUERY_FORMATS:
            if animated:
                query["animated"] = "true"
            else:
                is_animated = False
        return url.with_path(f"{path}.{format}").with_query(query), is_animated

    def replace(
        self,
        *,
        size: int = MISSING,
        format: ValidAssetFormatTypes = MISSING,
        static_format: ValidStaticFormatTypes = MISSING,
        animated: bool = True,
    ) -> Asset:
        """Returns a new asset with the passed components replaced.

        Parameters
        ----------
        size: :class:`int`
            The new size of the asset.
        format: :class:`str`
            The new format to change it to. Must be either
            'avif, 'webp', 'jpeg', 'jpg', 'png', or 'gif' if it's animated.
        static_format: :class:`str`
            The new format to change it to if the asset isn't animated.
            Must be either 'avif', 'webp', 'jpeg', 'jpg', or 'png'.
        animated: :class:`bool`
            Whether an animated asset converted to 'avif' or 'webp' with
            ``format`` stays animated. If ``False``, only the first frame is
            served. Has no effect on other formats or on static assets.
            Defaults to ``True``.

            .. versionadded:: 2.9

        Returns
        -------
        :class:`Asset`
            The newly updated asset.

        Raises
        ------
        InvalidArgument
            An invalid size or format was passed.
        """
        url = yarl.URL(self._url)
        is_animated = self._animated

        if format is not MISSING:
            if self._animated:
                if format not in VALID_ASSET_FORMATS:
                    raise InvalidArgument(
                        f"format must be one of {VALID_ASSET_FORMATS}"
                    )
                url, is_animated = self._with_format_url(url, format, animated)
            elif static_format is MISSING:
                if format not in VALID_STATIC_FORMATS:
                    raise InvalidArgument(
                        f"format must be one of {VALID_STATIC_FORMATS}"
                    )
                url, is_animated = self._with_format_url(url, format)

        if static_format is not MISSING and not self._animated:
            if static_format not in VALID_STATIC_FORMATS:
                raise InvalidArgument(
                    f"static_format must be one of {VALID_STATIC_FORMATS}"
                )
            url, is_animated = self._with_format_url(url, static_format)

        if size is not MISSING:
            if not utils.valid_icon_size(size):
                raise InvalidArgument("size must be a power of 2 between 16 and 4096")
            url = url.update_query(size=size)

        return Asset(
            state=self._state, url=str(url), key=self._key, animated=is_animated
        )

    def with_size(self, size: int, /) -> Asset:
        """Returns a new asset with the specified size.

        Parameters
        ----------
        size: :class:`int`
            The new size of the asset.

        Returns
        -------
        :class:`Asset`
            The new updated asset.

        Raises
        ------
        InvalidArgument
            The asset had an invalid size.
        """
        if not utils.valid_icon_size(size):
            raise InvalidArgument("size must be a power of 2 between 16 and 4096")

        url = str(yarl.URL(self._url).update_query(size=size))
        return Asset(state=self._state, url=url, key=self._key, animated=self._animated)

    def with_format(
        self, format: ValidAssetFormatTypes, /, *, animated: bool = True
    ) -> Asset:
        """Returns a new asset with the specified format.

        Parameters
        ----------
        format: :class:`str`
            The new format of the asset.
        animated: :class:`bool`
            Whether an animated asset converted to 'avif' or 'webp' stays
            animated. If ``False``, only the first frame is served. Has no
            effect on other formats or on static assets. Defaults to ``True``.

            .. versionadded:: 2.9

        Returns
        -------
        :class:`Asset`
            The new updated asset.

        Raises
        ------
        InvalidArgument
            The asset has an invalid format.
        """

        if self._animated:
            if format not in VALID_ASSET_FORMATS:
                raise InvalidArgument(f"format must be one of {VALID_ASSET_FORMATS}")
        elif format not in VALID_STATIC_FORMATS:
            raise InvalidArgument(f"format must be one of {VALID_STATIC_FORMATS}")

        url, is_animated = self._with_format_url(yarl.URL(self._url), format, animated)
        return Asset(
            state=self._state, url=str(url), key=self._key, animated=is_animated
        )

    def with_static_format(self, format: ValidStaticFormatTypes, /) -> Asset:
        """Returns a new asset with the specified static format.

        This only changes the format if the underlying asset is
        not animated. Otherwise, the asset is not changed.

        Parameters
        ----------
        format: :class:`str`
            The new static format of the asset.

        Returns
        -------
        :class:`Asset`
            The new updated asset.

        Raises
        ------
        InvalidArgument
            The asset had an invalid format.
        """

        if self._animated:
            return self
        return self.with_format(format)
