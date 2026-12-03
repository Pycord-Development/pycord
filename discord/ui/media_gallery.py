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

from ..asset import AssetMixin
from ..components import MediaGallery as MediaGalleryComponent
from ..components import MediaGalleryItem
from ..enums import ComponentType
from .item import ViewItem

__all__ = ("MediaGallery",)

if TYPE_CHECKING:
    from typing_extensions import Self

    from ..file import File
    from ..message import Attachment
    from ..types.components import MediaGalleryComponent as MediaGalleryComponentPayload
    from .view import DesignerView


M = TypeVar("M", bound="MediaGallery")
V = TypeVar("V", bound="DesignerView", covariant=True)


class MediaGallery(ViewItem[V]):
    """Represents a UI Media Gallery. Galleries may contain up to 10 :class:`MediaGalleryItem` objects.

    .. versionadded:: 2.7

    Parameters
    ----------
    *items: :class:`~discord.MediaGalleryItem`
        The initial items contained in this gallery, up to 10.
    id: :class:`int` | :obj:`None`
        The gallery's ID.
    """

    __item_repr_attributes__: tuple[str, ...] = (
        "items",
        "id",
    )

    def __init__(self, *items: MediaGalleryItem, id: int | None = None):
        super().__init__()

        self._underlying = self._generate_underlying(id=id, items=items)

    def _generate_underlying(
        self, id: int | None = None, items: list[MediaGalleryItem] | None = None
    ) -> MediaGalleryComponent:
        super()._generate_underlying(MediaGalleryComponent)
        return MediaGalleryComponent._raw_construct(
            type=ComponentType.media_gallery,
            id=id or self.id,
            items=[i for i in items] if items else [i for i in self.items or []],
        )

    @property
    def items(self) -> list[MediaGalleryItem]:
        """The list of media items in this gallery."""
        return self.underlying.items

    @items.setter
    def items(self, value: list[MediaGalleryItem]) -> None:
        if len(value) > 10:
            raise ValueError("may not set more than 10 items in a gallery.")

        if not all(isinstance(i, MediaGalleryItem) for i in value):
            raise TypeError(f"items must be a list of MediaGalleryItem.")

        self.underlying.items = value

    def append_item(self, item: MediaGalleryItem) -> Self:
        """Adds a :attr:`MediaGalleryItem` to the gallery.

        Parameters
        ----------
        item: :class:`MediaGalleryItem`
            The gallery item to add to the gallery.

        Raises
        ------
        TypeError
            A :class:`MediaGalleryItem` was not passed.
        ValueError
            Maximum number of items has been exceeded (10).
        """

        if len(self.items) >= 10:
            raise ValueError("maximum number of items exceeded (10)")

        if not isinstance(item, MediaGalleryItem):
            raise TypeError(f"expected MediaGalleryItem not {item.__class__!r}")

        self.underlying.items.append(item)
        return self

    def add_item(
        self,
        url: str,
        *,
        description: str = None,
        spoiler: bool = False,
    ) -> Self:
        """Adds a new media item to the gallery.

        Parameters
        ----------
        url: :class:`str`
            The URL of the media item. This can either be an arbitrary URL or an ``attachment://`` URL.
        description: :class:`str` | :obj:`None`
            The media item's description, up to 1024 characters.
        spoiler: :class:`bool` | :obj:`None`
            Whether the media item has the spoiler overlay.

        Raises
        ------
        ValueError
            Maximum number of items has been exceeded (10).
        """

        item = MediaGalleryItem(url, description=description, spoiler=spoiler)

        return self.append_item(item)

    def remove_item(self, index: int) -> Self:
        """Removes an item from the gallery.

        Parameters
        ----------
        index: :class:`int`
            The index of the item to remove from the gallery.
        """

        try:
            self.items.pop(index)
        except IndexError:
            pass
        return self

    def replace_item(self, index: int, new_item: MediaGalleryItem) -> Self:
        """Directly replace an item in this gallery by index.

        Parameters
        ----------
        index: :class:`int`
            The index of the item to replace in this gallery.
        new_item: :class:`MediaGalleryItem`
            The new item to insert into the gallery.
        """

        if not isinstance(new_item, MediaGalleryItem):
            raise TypeError(f"expected MediaGalleryItem not {new_item.__class__!r}")
        self._underlying.items[index] = new_item
        return self

    def to_component_dict(self) -> MediaGalleryComponentPayload:
        self._underlying = self._generate_underlying()
        return super().to_component_dict()

    @classmethod
    def from_assets(
        cls: type[M],
        *assets: Attachment | AssetMixin,
        id: int | None = None,
        new: bool = False,
    ) -> M:
        r"""Converts a list of :class:`discord.Attachment` or :class:`discord.Asset` to a gallery.

        Parameters
        ----------
        \*assets: :class:`discord.Attachment` | :class:`discord.AssetMixin`
            An argument list of assets to add to the gallery. These can be attachments, emojis, stickers, avatars, or anything other model served by Discord.
        id: :class:`int` | :obj:`None`
            The gallery's ID.
        new: :class:`bool`
            If ``True``, uses local ``attachment://`` URLs instead of the CDN URLs. Ideal when reuploading assets.
        """
        gallery = cls(id=id)
        for a in assets:
            name = a.cdn_name if isinstance(a, AssetMixin) else a.filename
            url = f"attachment://{name}" if new else a.url
            gallery.add_item(
                url=url,
                description=getattr(a, "description", None),
                spoiler=getattr(a, "spoiler", False),
            )
        return gallery

    @classmethod
    def from_files(cls: type[M], *files: File, id: int | None = None) -> M:
        r"""Converts a list of local :class:`discord.File` to a gallery.

        Parameters
        ----------
        \*files: :class:`discord.File`
            An argument list of :class:`discord.File` to add to the gallery.
        id: :class:`int` | :obj:`None`
            The gallery's ID.
        """
        gallery = cls(id=id)
        for f in files:
            gallery.add_item(
                url=f"attachment://{f.filename}",
                description=f.description,
                spoiler=f.spoiler,
            )
        return gallery

    async def to_files(self) -> list[File]:
        """Converts this gallery to a list of :class:`discord.File` for use with :meth:`abc.Messageable.send`."""
        return [await f.media.to_file() for f in self.items]

    @classmethod
    def from_component(cls: type[M], component: MediaGalleryComponent) -> M:
        return cls(*component.items, id=component.id)

    callback = None
