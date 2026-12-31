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

from typing import TYPE_CHECKING, TypeVar

from typing_extensions import override

from ..components import Thumbnail as ThumbnailComponent
from ..components import UnfurledMediaItem
from ..enums import ComponentType, ThumbnailSize
from .item import ViewItem

__all__ = ("Thumbnail",)

if TYPE_CHECKING:
    from ..types.components import ThumbnailComponent as ThumbnailComponentPayload
    from .view import DesignerView


T = TypeVar("T", bound="Thumbnail")
V = TypeVar("V", bound="DesignerView", covariant=True)


class Thumbnail(ViewItem[V]):
    """Represents a UI Thumbnail.

    .. versionadded:: 2.7

    Parameters
    ----------
    url: :class:`str`
        The url of the thumbnail. This can either be an arbitrary URL or an ``attachment://`` URL to work with local files.
    description: :class:`str` | :obj:`None`
        The thumbnail's description, up to 1024 characters.
    spoiler: :class:`bool` | :obj:`None`
        Whether the thumbnail has the spoiler overlay. Defaults to ``False``.
    size: :class:`ThumbnailSize`
        The size and scaling behavior of the thumbnail. Defaults to :attr:`~discord.ThumbnailSize.large_responsive`.

        .. versionadded:: 2.9

    id: :class:`int` | :obj:`None`
        The thumbnail's ID.
    """

    __item_repr_attributes__: tuple[str, ...] = (
        "url",
        "description",
        "spoiler",
        "size",
        "id",
    )

    def __init__(
        self,
        url: str,
        *,
        description: str | None = None,
        spoiler: bool = False,
        size: ThumbnailSize = ThumbnailSize.large_responsive,
        id: int | None = None,
    ):
        super().__init__()

        media = UnfurledMediaItem(url)

        self._underlying: ThumbnailComponent = self._generate_underlying(
            id=id,
            media=media,
            description=description,
            spoiler=spoiler,
            size=size,
        )

    def _generate_underlying(
        self,
        media: UnfurledMediaItem | None = None,
        description: str | None = None,
        spoiler: bool | None = None,
        size: ThumbnailSize | None = None,
        id: int | None = None,
    ) -> ThumbnailComponent:
        super()._generate_underlying(ThumbnailComponent)
        return ThumbnailComponent._raw_construct(
            type=ComponentType.thumbnail,
            id=id or self.id,
            media=media or self.media,
            description=description or self.description,
            spoiler=spoiler if spoiler is not None else self.spoiler,
            size=size or self.size,
        )

    @property
    def media(self) -> UnfurledMediaItem:
        """The thumbnail's underlying media item."""
        return self.underlying.media

    @media.setter
    def media(self, value: UnfurledMediaItem) -> None:
        self.underlying.media = value

    @property
    def url(self) -> str:
        """The URL of this thumbnail's media. This can either be an arbitrary URL or an ``attachment://`` URL."""
        return self.underlying.media and self.underlying.media.url

    @url.setter
    def url(self, value: str) -> None:
        self.underlying.media.url = value

    @property
    def description(self) -> str | None:
        """The thumbnail's description, up to 1024 characters."""
        return self.underlying.description

    @description.setter
    def description(self, description: str | None) -> None:
        self.underlying.description = description

    @property
    def spoiler(self) -> bool:
        """Whether the thumbnail has the spoiler overlay. Defaults to ``False``."""

        return self.underlying.spoiler

    @spoiler.setter
    def spoiler(self, spoiler: bool) -> None:
        self.underlying.spoiler = spoiler

    @property
    def size(self) -> ThumbnailSize:
        """The size and scaling behavior of the thumbnail. Defaults to :attr:`~discord.ThumbnailSize.large_responsive`.

        .. versionadded:: 2.9
        """
        return self.underlying.size

    @size.setter
    def size(self, value: ThumbnailSize) -> None:
        if not isinstance(value, ThumbnailSize):
            raise ValueError(
                f"size must be of type ThumbnailSize, not {value.__class__!r}"
            )
        self.underlying.size = value

    def to_component_dict(self) -> ThumbnailComponentPayload:
        return super().to_component_dict()

    @override
    @classmethod
    def from_component(cls: type[T], component: ThumbnailComponent) -> T:
        return cls(
            component.media and component.media.url,
            description=component.description,
            spoiler=component.spoiler,
            size=component.size,
            id=component.id,
        )

    callback = None
