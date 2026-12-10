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
from typing import TYPE_CHECKING, ClassVar, TypeVar

from typing_extensions import deprecated

from ..components import Section as SectionComponent
from ..enums import ComponentType
from ..utils import find, warn_deprecated
from .button import Button
from .item import ItemCallbackType, ViewItem
from .text_display import TextDisplay
from .thumbnail import Thumbnail

__all__ = ("Section",)

if TYPE_CHECKING:
    from typing_extensions import Self

    from ..types.components import SectionComponent as SectionComponentPayload
    from .view import DesignerView


S = TypeVar("S", bound="Section")
V_co = TypeVar("V_co", bound="DesignerView", covariant=True)


class Section(ViewItem[V_co]):
    """Represents a UI section. Sections must have 1-3 (inclusive) items and an accessory set.

    .. versionadded:: 2.7

    .. versionchanged:: 2.9

        :attr:`Section.accessory` has been deprecated in favor of :attr:`Section.leading_accessory`.

    Parameters
    ----------
    *items: :class:`ViewItem`
        The initial items contained in this section, up to 3.
        Currently only supports :class:`~discord.ui.TextDisplay`.
        Sections must have at least 1 item before being sent.
    leading_accessory: :class:`Thumbnail` | :obj:`None`
        The section's leading accessory. This is displayed in the top left of the section.
        Currently only supports :class:`~discord.ui.Thumbnail`.
        Sections must have either ``leading_accessory`` or ``trailing_accessory`` attached before being sent.

        .. versionadded:: 2.9
    trailing_accessory: :class:`ViewItem` | :obj:`None`
        The section's trailing accessory. This is displayed in the top right of the section.
        Currently only supports :class:`~discord.ui.Button` and :class:`~discord.ui.Thumbnail`.
        Sections must have either ``leading_accessory`` or ``trailing_accessory`` attached before being sent.

        .. versionadded:: 2.9
    id: :class:`int` | :obj:`None`
        The section's ID.

    Attributes
    ----------
    items: List[:class:`ViewItem`]
        The list of items in this section.
    leading_accessory: :class:`ViewItem`
        The section's leading accessory, displayed in the top left of the section.

        .. versionadded:: 2.9
    trailing_accessory: :class:`ViewItem`
        The section's trailing accessory, displayed in the top right of the section.

        .. versionadded:: 2.9
    """

    __item_repr_attributes__: tuple[str, ...] = (
        "items",
        "leading_accessory",
        "trailing_accessory",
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

    underlying: SectionComponent

    def __init__(
        self,
        *items: ViewItem,
        accessory: ViewItem | None = None,
        leading_accessory: Thumbnail | None = None,
        trailing_accessory: ViewItem | None = None,
        id: int | None = None,
    ):
        if accessory and (leading_accessory or trailing_accessory):
            raise ValueError(
                "cannot pass accessory with leading_accessory or trailing_accessory"
            )

        super().__init__()

        self.items: list[ViewItem] = []
        self.leading_accessory: ViewItem | None = None
        self.trailing_accessory: ViewItem | None = None

        self._underlying = self._generate_underlying(
            id=id,
        )
        for func in self.__section_accessory_item__:
            item: ViewItem = func.__discord_ui_model_type__(
                **func.__discord_ui_model_kwargs__
            )
            item.callback = partial(func, self, item)
            self.set_trailing_accessory(item)
            setattr(self, func.__name__, item)
        if accessory:
            warn_deprecated("accessory", "trailing_accessory", "2.9", "3.0")
            self.set_trailing_accessory(accessory)
        if leading_accessory:
            self.set_leading_accessory(leading_accessory)
        if trailing_accessory:
            self.set_trailing_accessory(trailing_accessory)
        for i in items:
            self.add_item(i)

    @property
    @deprecated(
        "Section.accessory is deprecated since version 2.9 and will be removed in version 3.0. Consider using Section.trailing_accessory instead."
    )
    def accessory(self) -> ViewItem | None:
        """
        The section's trailing accessory, displayed in the top right of the section.

        .. deprecated:: 2.9

            :attr:`accessory` has been deprecated by Discord. Use :attr:`trailing_accessory` instead.
        """
        return self.trailing_accessory

    @accessory.setter
    @deprecated(
        "Section.accessory is deprecated since version 2.9 and will be removed in version 3.0. Consider using Section.trailing_accessory instead."
    )
    def accessory(self, value: ViewItem | None) -> None:
        self.trailing_accessory = value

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
        if self.leading_accessory:
            section.leading_accessory = self.leading_accessory._generate_underlying()
        if self.trailing_accessory:
            section.trailing_accessory = self.trailing_accessory._generate_underlying()
        return section

    def add_item(self, item: ViewItem) -> Self:
        """Adds an item to the section.

        Parameters
        ----------
        item: :class:`ViewItem`
            The item to add to the section.

        Raises
        ------
        TypeError
            An :class:`ViewItem` was not passed.
        ValueError
            Maximum number of items has been exceeded (3).
        """

        if len(self.items) >= 3:
            raise ValueError("maximum number of children exceeded")

        if not isinstance(item, ViewItem):
            raise TypeError(f"expected ViewItem not {item.__class__!r}")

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

        if isinstance(item, (str, int)):
            item = self.get_item(item)
        try:
            if item is self.leading_accessory:
                self.leading_accessory = None
            elif item is self.trailing_accessory:
                self.trailing_accessory = None
            else:
                self.items.remove(item)
            item.parent = None
        except ValueError:
            pass
        return self

    def get_item(self, id: int | str) -> ViewItem | None:
        """Get an item from this section. Alias for `utils.get(section.walk_items(), ...)`.
        If an ``int`` is provided, it will be retrieved by ``id``, otherwise it will check the accessories' ``custom_id``s.

        Parameters
        ----------
        id: :class:`str` | :class:`int`
            The id or custom_id of the item to get.

        Returns
        -------
        :class:`ViewItem` | :obj:`None`
            The item with the matching ``id`` if it exists.
        """
        if not id:
            return None
        attr = "id" if isinstance(id, int) else "custom_id"
        if self.leading_accessory and id == getattr(self.leading_accessory, attr, None):
            return self.leading_accessory
        if self.trailing_accessory and id == getattr(
            self.trailing_accessory, attr, None
        ):
            return self.trailing_accessory
        child = find(lambda i: getattr(i, attr, None) == id, self.items)
        return child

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

    def set_leading_accessory(self, item: ViewItem) -> Self:
        """Set an item as the section's :attr:`leading_accessory`.

        .. versionadded:: 2.9

        Parameters
        ----------
        item: :class:`ViewItem`
            The item to set as accessory.
            Currently only supports :class:`~discord.ui.Thumbnail`.

        Raises
        ------
        TypeError
            An :class:`ViewItem` was not passed.
        """

        if not isinstance(item, ViewItem):
            raise TypeError(f"expected ViewItem not {item.__class__!r}")

        item.parent = self

        self.leading_accessory = item
        self.underlying.leading_accessory = item._generate_underlying()
        return self

    def set_trailing_accessory(self, item: ViewItem) -> Self:
        """Set an item as the section's :attr:`trailing_accessory`.

        .. versionadded:: 2.9

        Parameters
        ----------
        item: :class:`ViewItem`
            The item to set as accessory.
            Currently only supports :class:`~discord.ui.Thumbnail` and :class:`~discord.ui.Button`.

        Raises
        ------
        TypeError
            An :class:`ViewItem` was not passed.
        """

        if not isinstance(item, ViewItem):
            raise TypeError(f"expected ViewItem not {item.__class__!r}")

        item.parent = self

        self.trailing_accessory = item
        self.underlying.trailing_accessory = item._generate_underlying()
        return self

    @deprecated(
        "Section.set_accessory is deprecated since version 2.9 and will be removed in version 3.0. Consider using Section.set_trailing_accessory instead."
    )
    def set_accessory(self, item: ViewItem) -> Self:
        """Set an item as the section's :attr:`accessory`.

        .. deprecated:: 2.9

            Use :meth:`set_trailing_accessory` instead.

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
        return self.set_trailing_accessory(item)

    def set_leading_thumbnail(
        self,
        url: str,
        *,
        description: str | None = None,
        spoiler: bool = False,
        id: int | None = None,
    ) -> Self:
        """Sets a :class:`Thumbnail` with the provided URL as the section's :attr:`leading_accessory`.

        .. versionadded:: 2.9

        Parameters
        ----------
        url: :class:`str`
            The url of the thumbnail.
        description: :class:`str` | :obj:`None`
            The thumbnail's description, up to 1024 characters.
        spoiler: :class:`bool` | :obj:`None`
            Whether the thumbnail has the spoiler overlay. Defaults to ``False``.
        id: :class:`int` | :obj:`None`
            The thumbnail's ID.
        """

        return self.set_leading_accessory(
            Thumbnail(url, description=description, spoiler=spoiler, id=id)
        )

    def set_trailing_thumbnail(
        self,
        url: str,
        *,
        description: str | None = None,
        spoiler: bool = False,
        id: int | None = None,
    ) -> Self:
        """Sets a :class:`Thumbnail` with the provided URL as the section's :attr:`trailing_accessory`.

        .. versionadded:: 2.9

        Parameters
        ----------
        url: :class:`str`
            The url of the thumbnail.
        description: :class:`str` | :obj:`None`
            The thumbnail's description, up to 1024 characters.
        spoiler: :class:`bool` | :obj:`None`
            Whether the thumbnail has the spoiler overlay. Defaults to ``False``.
        id: :class:`int` | :obj:`None`
            The thumbnail's ID.
        """
        return self.set_trailing_accessory(
            Thumbnail(url, description=description, spoiler=spoiler, id=id)
        )

    @deprecated(
        "Section.set_thumbnail is deprecated since version 2.9 and will be removed in version 3.0. Consider using Section.set_trailing_thumbnail instead."
    )
    def set_thumbnail(
        self,
        url: str,
        *,
        description: str | None = None,
        spoiler: bool = False,
        id: int | None = None,
    ) -> Self:
        """Sets a :class:`Thumbnail` with the provided URL as the section's :attr:`trailing_accessory`.

        .. deprecated:: 2.9

            Use :meth:`set_trailing_thumbnail` instead.

        Parameters
        ----------
        url: :class:`str`
            The url of the thumbnail.
        description: :class:`str` | :obj:`None`
            The thumbnail's description, up to 1024 characters.
        spoiler: :class:`bool` | :obj:`None`
            Whether the thumbnail has the spoiler overlay. Defaults to ``False``.
        id: :class:`int` | :obj:`None`
            The thumbnail's ID.
        """
        return self.set_trailing_thumbnail(
            url, description=description, spoiler=spoiler, id=id
        )

    def copy_text(self) -> str:
        """Returns the text of all :class:`~discord.ui.TextDisplay` items in this section.
        Equivalent to the `Copy Text` option on Discord clients.
        """
        return "\n".join(t for i in self.items if (t := i.copy_text()))

    def is_dispatchable(self) -> bool:
        return (
            self.leading_accessory and self.leading_accessory.is_dispatchable()
        ) or (self.trailing_accessory and self.trailing_accessory.is_dispatchable())

    def is_persistent(self) -> bool:
        if not (
            isinstance(self.leading_accessory, Button)
            or isinstance(self.trailing_accessory, Button)
        ):
            return True
        return bool(
            self.leading_accessory and self.leading_accessory.is_persistent()
        ) or bool(self.trailing_accessory and self.trailing_accessory.is_persistent())

    def refresh_component(self, component: SectionComponent) -> None:
        self.underlying = component
        for x, y in zip(self.items, component.components):
            x.refresh_component(y)
        if self.leading_accessory and component.leading_accessory:
            self.leading_accessory.refresh_component(component.leading_accessory)
        if self.trailing_accessory and component.trailing_accessory:
            self.trailing_accessory.refresh_component(component.trailing_accessory)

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
        yield from r + [
            a
            for a in (self.leading_accessory, self.trailing_accessory)
            if a is not None
        ]

    def to_component_dict(self) -> SectionComponentPayload:
        self._underlying = self._generate_underlying()
        return super().to_component_dict()

    @classmethod
    def from_component(cls: type[S], component: SectionComponent) -> S:
        from .view import _component_to_item

        items = [_component_to_item(c) for c in component.components]
        leading_accessory = _component_to_item(component.leading_accessory)
        trailing_accessory = _component_to_item(component.trailing_accessory)
        return cls(
            *items,
            leading_accessory=leading_accessory,
            trailing_accessory=trailing_accessory,
            id=component.id,
        )

    callback = None
