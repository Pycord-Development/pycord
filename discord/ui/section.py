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

from collections.abc import Iterator
from functools import partial
from typing import TYPE_CHECKING, Any, ClassVar, TypeVar

from ..components import Section as SectionComponent
from ..components import _component_factory
from ..enums import ButtonStyle, ComponentType, ThumbnailSize
from ..utils import find, get
from .button import Button
from .core import _item_getter
from .item import ItemCallbackType, ViewItem
from .text_display import TextDisplay
from .thumbnail import Thumbnail

__all__ = ("Section",)

if TYPE_CHECKING:
    from typing import Self

    from ..emoji import AppEmoji, GuildEmoji, PartialEmoji
    from ..types.components import SectionComponent as SectionComponentPayload
    from .view import DesignerView


S = TypeVar("S", bound="Section")
V = TypeVar("V", bound="DesignerView", covariant=True)


class Section(ViewItem[V]):
    """Represents a UI section. Sections must have 1-3 (inclusive) items and an accessory set.

    .. versionadded:: 2.7

    .. container:: operations

        .. describe:: len(x)

            Returns the total count of all items in this section.
            This includes the section itself, counting towards Discord's component limits.

    Parameters
    ----------
    *items: :class:`ViewItem`
        The initial items contained in this section, up to 3.
        Currently only supports :class:`~discord.ui.TextDisplay`.
        Sections must have at least 1 item before being sent.
    accessory: :class:`ViewItem` | :obj:`None`
        The section's accessory. This is displayed in the top right of the section.
        Currently only supports :class:`~discord.ui.Button` and :class:`~discord.ui.Thumbnail`.
        Sections must have an accessory attached before being sent.
    id: :class:`int` | :obj:`None`
        The section's ID.

    Attributes
    ----------
    items: List[:class:`ViewItem`]
        The list of items in this section.
    accessory: :class:`ViewItem`
        The section's accessory, displayed in the top right of the section.
    """

    __item_repr_attributes__: tuple[str, ...] = (
        "items",
        "accessory",
        "id",
    )

    __section_accessory_item__: ClassVar[ItemCallbackType] = []

    def __init_subclass__(cls) -> None:
        accessory: list[ItemCallbackType] = []
        for base in reversed(cls.__mro__):
            for member in base.__dict__.values():
                if hasattr(member, "__discord_ui_model_type__"):
                    accessory.append(member)

        cls.__section_accessory_item__ = accessory

    def __init__(
        self, *items: ViewItem, accessory: ViewItem = None, id: int | None = None
    ):
        super().__init__()

        self.items: list[ViewItem[V]] = []
        self.accessory: ViewItem[V] | None = None

        self._underlying = self._generate_underlying(
            id=id,
        )
        for func in self.__section_accessory_item__:
            item: ViewItem = func.__discord_ui_model_type__(
                **func.__discord_ui_model_kwargs__
            )
            item.callback = partial(func, self, item)
            self.set_accessory(item)
            setattr(self, func.__name__, item)
        if accessory:
            self.set_accessory(accessory)
        for i in items:
            self.add_item(i)

    def __len__(self) -> int:
        r = sum(len(i) for i in self.items) + 1
        return (r + 1) if self.accessory else r

    def _add_component_from_item(self, item: ViewItem):
        self.underlying.components.append(item.underlying)

    def _set_components(self, items: list[ViewItem]):
        self.underlying.components.clear()
        for item in items:
            self._add_component_from_item(item)

    def _generate_underlying(self, id: int | None = None) -> SectionComponent:
        super()._generate_underlying(SectionComponent)
        section = SectionComponent._raw_construct(
            type=ComponentType.section,
            id=id or self.id,
            components=[],
            accessory=None,
        )
        for i in self.items:
            section.components.append(i._generate_underlying())
        if self.accessory:
            section.accessory = self.accessory._generate_underlying()
        return section

    def add_item(
        self,
        item: ViewItem,
        *,
        index: int | None = None,
        before: ViewItem[V] | str | int | None = None,
        after: ViewItem[V] | str | int | None = None,
    ) -> Self:
        """Adds an item to the section.

        Parameters
        ----------
        item: :class:`ViewItem`
            The item to add to the section.
        index: :class:`int` | :obj:`None`
            Add the new item at the specific index of :attr:`items`. Same behavior as Python's :func:`~list.insert`.
        before: :class:`ViewItem` | :class:`int` | :class:`str` | :obj:`None`
            Add the new item **before** the specified item. If an :class:`int` is provided, the item will be detected by ``id``, otherwise by ``custom_id``.
        after: :class:`ViewItem` | :class:`int` | :class:`str` | :obj:`None`
            Add the new item **after** the specified item. If an :class:`int` is provided, the item will be detected by ``id``, otherwise by ``custom_id``.

        Raises
        ------
        TypeError
            An :class:`ViewItem` was not passed.
        ValueError
            Maximum number of items has been exceeded (3),
            or a searched item could not be found in the section,
            or you specified multiple of before, after, or index.
        """
        if sum(x is not None for x in (before, after, index)) > 1:
            raise ValueError("Can only specify one of before, after, and index.")

        if len(self.items) >= 3:
            raise ValueError("maximum number of children exceeded (3)")

        if not isinstance(item, ViewItem):
            raise TypeError(f"expected ViewItem not {item.__class__!r}")

        if before is not None or after is not None:
            ref = before or after or 0
            if isinstance(ref, (int, str)):
                ref = self.get_item(ref)
            try:
                i = self.items.index(ref)
                item.parent = self
                if before:
                    self.items.insert(i, item)
                else:
                    self.items.insert(i + 1, item)
            except ValueError:
                raise ValueError(f"Could not find {before or after} in section.")
            self._underlying = self._generate_underlying()
            return self

        elif index is not None:
            item.parent = self
            self.items.insert(index, item)
            self._underlying = self._generate_underlying()
            return self

        item.parent = self
        self.items.append(item)
        self._add_component_from_item(item)
        return self

    def remove_item(self, item: ViewItem | str | int) -> Self:
        """Removes an item from the section. If an :class:`int` or :class:`str` is passed,
        the item will be removed by Item ``id`` or ``custom_id`` respectively.

        Parameters
        ----------
        item: :class:`ViewItem` | :class:`int` | :class:`str`
            The item, item ``id``, or item ``custom_id`` to remove from the section.
        """

        target_item: ViewItem[V] | None = (
            self.get_item(item) if isinstance(item, (str, int)) else item
        )
        if not target_item:
            return self
        try:
            if target_item is self.accessory:
                self.accessory = None
            else:
                self.items.remove(target_item)
            target_item.parent = None
        except ValueError:
            pass
        return self

    def replace_item(
        self, original_item: ViewItem | str | int, new_item: ViewItem
    ) -> Self:
        """Directly replace an item in this section.
        If an :class:`int` or :class:`str` is provided, the item will be replaced by ``id`` or ``custom_id`` respectively.

        Parameters
        ----------
        original_item: :class:`ViewItem` | :class:`int` | :class:`str`
            The item, item ``id``, or item ``custom_id`` to replace in the section.
        new_item: :class:`ViewItem`
            The new item to insert into the section.

        Raises
        ------
        TypeError
            A :class:`ViewItem` was not passed.
        ValueError
            A searched item could not be found in the section.
        """

        if not isinstance(new_item, ViewItem):
            raise TypeError(
                f"expected new_item to be ViewItem, not {new_item.__class__!r}"
            )

        if not isinstance(original_item, (ViewItem, str, int)):
            raise ValueError(
                "Must pass an valid ViewItem, id, or custom_id as original_item"
            )
        target_item: ViewItem[V] | None = (
            self.get_item(original_item)
            if isinstance(original_item, (str, int))
            else original_item
        )
        if not target_item:
            raise ValueError(f"Could not find {original_item} in section.")

        try:
            if target_item is self.accessory:
                self.accessory = new_item
            else:
                i = self.items.index(target_item)
                self.items[i] = new_item
            target_item.parent = None
            new_item.parent = self
        except ValueError:
            raise ValueError(f"Could not find {original_item} in section.")
        return self

    def get_item(self, id: int | str | None = None, **attrs: Any) -> ViewItem[V] | None:
        r"""Get an item from this section. Alias for `utils.get(section.walk_items(), ...)`.
        If an ``int`` is provided, it will be retrieved by ``id``, otherwise it will check the accessory's ``custom_id``.
        If ``attrs`` are provided, it will check them by logical AND as done in :func:`~utils.get`.
        To have a nested attribute search (i.e. search by ``x.y``) then pass in ``x__y`` as the keyword argument.

        Parameters
        ----------
        id: :class:`str` | :class:`int` | :obj:`None`
            The id or custom_id of the item to get.
        \*\*attrs
            Keyword arguments that denote attributes to search with.

        Returns
        -------
        :class:`ViewItem` | :obj:`None`
            The item with the matching attributes if it exists.
        """
        iterr: list[ViewItem[V]] = self.items[:]
        if self.accessory:
            iterr.append(self.accessory)
        if id:
            attr = "id" if isinstance(id, int) else "custom_id"
            attrs[attr] = id
        return _item_getter(iterr, **attrs)

    def add_text(self, content: str, *, id: int | None = None) -> Self:
        """Adds a :class:`TextDisplay` to the section.

        Parameters
        ----------
        content: :class:`str`
            The content of the text display.
        id: :class:`int` | :obj:`None`
            The text display's ID.

        Raises
        ------
        ValueError
            Maximum number of items has been exceeded (3).
        """

        if len(self.items) >= 3:
            raise ValueError("maximum number of children exceeded")

        text = TextDisplay(content, id=id)

        return self.add_item(text)

    def set_accessory(self, item: ViewItem) -> Self:
        """Set an item as the section's :attr:`accessory`.

        Parameters
        ----------
        item: :class:`ViewItem`
            The item to set as accessory.
            Currently only supports :class:`~discord.ui.Button` and :class:`~discord.ui.Thumbnail`.

        Raises
        ------
        TypeError
            An :class:`ViewItem` was not passed.
        """

        if not isinstance(item, ViewItem):
            raise TypeError(f"expected ViewItem not {item.__class__!r}")

        item.parent = self

        self.accessory = item
        self.underlying.accessory = item._generate_underlying()
        return self

    def set_thumbnail(
        self,
        url: str,
        *,
        description: str | None = None,
        spoiler: bool = False,
        size: ThumbnailSize = ThumbnailSize.large_responsive,
        id: int | None = None,
    ) -> Self:
        """Sets a :class:`Thumbnail` with the provided URL as the section's :attr:`accessory`.

        Parameters
        ----------
        url: :class:`str`
            The url of the thumbnail.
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

        thumbnail = Thumbnail(
            url, description=description, spoiler=spoiler, size=size, id=id
        )

        return self.set_accessory(thumbnail)

    def set_button(
        self,
        *,
        style: ButtonStyle = ButtonStyle.secondary,
        label: str | None = None,
        disabled: bool = False,
        custom_id: str | None = None,
        url: str | None = None,
        emoji: str | GuildEmoji | AppEmoji | PartialEmoji | None = None,
        sku_id: int | None = None,
        id: int | None = None,
    ) -> Self:
        """Sets a :class:`Button` as the section's :attr:`accessory`.

        Parameters
        ----------
        style: :class:`discord.ButtonStyle`
            The style of the button.
        custom_id: :class:`str` | :obj:`None`
            The custom ID of the button that gets received during an interaction.
            If this button is for a URL, it does not have a custom ID.
        url: :class:`str` | :obj:`None`
            The URL this button sends you to.
        disabled: :class:`bool`
            Whether the button is disabled or not.
        label: :class:`str` | :obj:`None`
            The label of the button, if any. Maximum of 80 chars.
        emoji: :class:`.PartialEmoji` | :class:`GuildEmoji` | :class:`AppEmoji` | :class:`str` | :obj:`None`
            The emoji of the button, if any.
        sku_id: :class:`int` | :obj:`None`
            The ID of the SKU this button refers to.
        id: :class:`int` | :obj:`None`
            The button's ID.
        """

        button = Button(
            style=style,
            label=label,
            disabled=disabled,
            custom_id=custom_id,
            url=url,
            emoji=emoji,
            sku_id=sku_id,
            id=id,
        )

        return self.set_accessory(button)

    def copy_text(self) -> str:
        """Returns the text of all :class:`~discord.ui.TextDisplay` items in this section.
        Equivalent to the `Copy Text` option on Discord clients.
        """
        return "\n".join(t for i in self.items if (t := i.copy_text()))

    def is_dispatchable(self) -> bool:
        return self.accessory and self.accessory.is_dispatchable()

    def is_persistent(self) -> bool:
        if not isinstance(self.accessory, Button):
            return True
        return self.accessory.is_persistent()

    def refresh_component(self, component: SectionComponent) -> None:
        self.underlying = component
        for x, y in zip(self.items, component.components):
            x.refresh_component(y)
        if self.accessory and component.accessory:
            self.accessory.refresh_component(component.accessory)

    def disable_all_items(self, *, exclusions: list[ViewItem] | None = None) -> Self:
        """
        Disables all buttons and select menus in the section.
        At the moment, this only disables :attr:`accessory` if it is a button.

        Parameters
        ----------
        exclusions: List[:class:`ViewItem`] | :obj:`None`
            A list of items in `self.items` to not disable from the view.
        """
        for item in self.walk_items():
            if hasattr(item, "disabled") and (
                exclusions is None or item not in exclusions
            ):
                item.disabled = True
        return self

    def enable_all_items(self, *, exclusions: list[ViewItem] | None = None) -> Self:
        """
        Enables all buttons and select menus in the section.
        At the moment, this only enables :attr:`accessory` if it is a button.

        Parameters
        ----------
        exclusions: List[:class:`ViewItem`] | :obj:`None`
            A list of items in `self.items` to not enable from the view.
        """
        for item in self.walk_items():
            if hasattr(item, "disabled") and (
                exclusions is None or item not in exclusions
            ):
                item.disabled = False
        return self

    def walk_items(self) -> Iterator[ViewItem]:
        r = self.items
        if self.accessory:
            yield from r + [self.accessory]
        else:
            yield from r

    def to_component_dict(self) -> SectionComponentPayload:
        self._underlying = self._generate_underlying()
        return super().to_component_dict()

    @classmethod
    def from_component(cls: type[S], component: SectionComponent) -> S:
        from .view import _component_to_item

        items = [_component_to_item(c) for c in component.components]
        accessory = _component_to_item(component.accessory)
        return cls(*items, accessory=accessory, id=component.id)

    callback = None
