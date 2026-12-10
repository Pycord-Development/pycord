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
from typing import TYPE_CHECKING, TypeVar, cast

from typing_extensions import override

from ..components import Collapsible as CollapsibleComponent
from ..components import CollapsibleItem as CollapsibleItemComponent
from ..components import Component, MediaGalleryItem
from ..enums import ComponentType, SeparatorSpacingSize
from ..utils import find
from .action_row import ActionRow
from .button import Button
from .file import File
from .item import ViewItem
from .media_gallery import MediaGallery
from .section import Section
from .select import Select
from .separator import Separator
from .text_display import TextDisplay
from .thumbnail import Thumbnail
from .view import _component_to_item

__all__ = ("Collapsible", "CollapsibleItem")

if TYPE_CHECKING:
    from typing_extensions import Self

    from ..types.components import CollapsibleComponent as CollapsibleComponentPayload
    from ..types.components import CollapsibleItem as CollapsibleItemPayload
    from .view import DesignerView

    CollapsibleItemComponents = (
        ActionRow | Section | TextDisplay | MediaGallery | File | Separator
    )

    CollapsibleItemAllChildren = (
        Button
        | Select
        | ActionRow
        | Section
        | TextDisplay
        | Thumbnail
        | MediaGallery
        | File
        | Separator
    )


V_co = TypeVar("V_co", bound="DesignerView", covariant=True)


class Collapsible(ViewItem[V_co]):
    """Represents a UI Collapsible.

    .. note::

        Collapsibles only allow for 10 nested items.

    .. versionadded:: 2.9

    Parameters
    ----------
    *items: :class:`~discord.ui.CollapsibleItem`
        The groups within this overflow menu.
    id: :class:`int` | :obj:`None`
        The collapsible's ID.
    """

    __item_repr_attributes__: tuple[str, ...] = (
        "items",
        "id",
    )

    underlying: CollapsibleComponent  # pyright: ignore[reportRedeclaration]

    def __init__(self, *items: CollapsibleItem, id: int | None = None):
        if len(items) > 10:
            raise ValueError("Coillapsible cannot have more than 10 items")
        super().__init__()

        self.items: list[CollapsibleItem] = []

        self._underlying: CollapsibleComponent = self._generate_underlying(id=id)
        for i in items:
            self.add_item(i)

    @override
    def _generate_underlying(  # pyright: ignore[reportIncompatibleMethodOverride]
        self, id: int | None = None
    ) -> CollapsibleComponent:
        super()._generate_underlying(CollapsibleComponent)
        collapsible = CollapsibleComponent._raw_construct(
            type=ComponentType.collapsible,
            id=id if id is not None else self.id,
            items=[],
        )
        for item in self.items:
            collapsible.items.append(item._generate_underlying())
        return collapsible

    def _add_item_from_item(self, item: CollapsibleItem):
        self.underlying.items.append(item._generate_underlying())

    def _set_groups(self, items: list[CollapsibleItem]):
        self.underlying.items.clear()
        for item in items:
            self._add_item_from_item(item)

    def add_item(self, item: CollapsibleItem) -> Self:
        """Adds a :class:`~discord.ui.CollapsibleItem` to the overflow menu.

        Parameters
        ----------
        item: :class:`~discord.ui.CollapsibleItem`
            The collapsible item to add to the collapsible.

        Raises
        ------
        TypeError
            A :class:`~discord.ui.CollapsibleItem` was not passed.
        """

        if not isinstance(
            item, CollapsibleItem
        ):  # pyright: ignore[reportUnnecessaryIsInstance]
            raise TypeError(
                f"expected CollapsibleItem not {item.__class__!r}"
            )  # pyright: ignore[reportUnreachable]

        if len(self.items) >= 10:
            raise ValueError("Collapsible cannot have more than 10 items")

        item.parent = self

        self.items.append(item)
        self._add_item_from_item(item)
        return self

    def add_items(
        self,
        *components: CollapsibleItemComponents,
        label: str,
        description: str | None = None,
        expanded: bool = False,
    ) -> Self:
        """Adds a :class:`CollapsibleItem` to the menu.

        To append a pre-existing :class:`CollapsibleItem`, use the
        :meth:`add_item` method instead.

        Parameters
        ----------
        *components: :class:`ActionRow` | :class:`Section` | :class:`TextDisplay` | :class:`MediaGallery` | :class:`FileComponent` | :class:`Separator`
            The components of this group.
        label: :class:`str`
            The item's label.
        description: :class:`str` | :obj:`None`
            The item's description.
        expanded: :class:`bool`
            Whether the item is expanded by default. Defaults to ``False``.
        """
        return self.add_item(
            CollapsibleItem(
                *components, label=label, description=description, expanded=expanded
            )
        )

    def remove_item(
        self,
        item: CollapsibleItem | str | int,  # pyright: ignore[reportRedeclaration]
    ) -> Self:
        """Removes an item from the overflow. If an int or str is passed, it will remove by Item :attr:`id` or ``custom_id`` respectively.

        Parameters
        ----------
        item: :class:`discord.ui.CollapsibleItem` | :class:`int` | :class:`str`
            The item, ``id``, or item ``custom_id`` to remove from the overflow.
        """

        if isinstance(item, (str, int)):
            item: CollapsibleItem | None = self.get_item(item)
            if item is None:
                return self
        try:
            if item.parent is self:  # pyright: ignore[reportUnknownMemberType]
                self.items.remove(item)  # pyright: ignore[reportArgumentType]
                item.parent = None
            else:
                item.parent.remove_item(  # pyright: ignore[reportAttributeAccessIssue,reportOptionalMemberAccess,reportUnknownMemberType]
                    item  # pyright: ignore[reportArgumentType]
                )
        except ValueError:
            pass
        return self

    def get_item(self, id: str | int) -> CollapsibleItemAllChildren | None:
        """Get an item from this overflow. Roughly equivalent to `utils.get(overflow.groups, ...)`.
        If an ``int`` is provided, the item will be retrieved by ``id``, otherwise by ``custom_id``.
        This method will also search for nested items.

        Parameters
        ----------
        id: :class:`str` | :class:`int`
            The id or custom_id of the item to get.

        Returns
        -------
        :class:`discord.ui.MenuActionItem` | :obj:`None`
            The item with the matching ``id`` or ``custom_id`` if it exists.
        """
        if not id:
            return None
        for g in self.items:
            if child := g.get_item(id):
                return child  # pyright: ignore[reportReturnType]
        return None

    def disable_all_items(
        self, *, exclusions: list[CollapsibleItemAllChildren] | None = None
    ) -> Self:
        """
        Disables all items in the menu.

        Parameters
        ----------
        exclusions: List[:class:`ViewItem`] | :obj:`None`
            A list of items in `self.items` to not disable.
        """
        for item in self.walk_items():
            if exclusions is None or item not in exclusions:
                item.disabled = True
        return self

    def enable_all_items(
        self, *, exclusions: list[CollapsibleItemAllChildren] | None = None
    ) -> Self:
        """
        Enables all items in the menu.

        Parameters
        ----------
        exclusions: List[:class:`ViewItem`] | :obj:`None`
            A list of items in `self.items` to not enable.
        """
        for item in self.walk_items():
            if exclusions is None or item not in exclusions:
                item.disabled = False
        return self

    def copy_text(self) -> str:
        """Returns the text of all :class:`~discord.ui.TextDisplay` items in this container.
        Equivalent to the `Copy Text` option on Discord clients.
        """
        return "\n".join(t for i in self.items if (t := i.copy_text()))

    @override
    def is_dispatchable(self) -> bool:
        return any(item.is_dispatchable() for item in self.items)

    @override
    def is_persistent(self) -> bool:
        return all(item.is_persistent() for item in self.items)

    @override
    def refresh_component(  # pyright: ignore[reportIncompatibleMethodOverride]
        self, component: CollapsibleComponent
    ) -> None:
        self.underlying: (  # pyright: ignore[reportIncompatibleMethodOverride]
            CollapsibleComponent
        ) = component
        for i, y in enumerate(component.items):
            x = self.items[i]
            x.refresh_component(y)

    def walk_items(self) -> Iterator[CollapsibleItemAllChildren]:
        for item in self.items:
            yield from item.walk_items()

    @override
    def to_component_dict(  # pyright: ignore[reportIncompatibleMethodOverride]
        self,
    ) -> CollapsibleComponentPayload:
        self._underlying = (  # pyright: ignore[reportIncompatibleVariableOverride]
            self._generate_underlying()
        )
        return cast(
            "CollapsibleComponentPayload", cast("object", super().to_component_dict())
        )

    @override
    @classmethod
    def from_component(  # pyright: ignore[reportIncompatibleMethodOverride]
        cls, component: CollapsibleComponent
    ) -> Self:
        items: list[CollapsibleItem] = [
            CollapsibleItem.from_component(i) for i in component.items
        ]
        return cls(
            *items,
            id=component.id,
        )

    callback: None = None  # pyright: ignore[reportIncompatibleMethodOverride]


# this is not an actual component (it has no type), but stores actual components with callbacks
# so we can't just use the discord model
# but it is made to closely mimic an item
class CollapsibleItem:
    """Represents a UI Collapsible item.

    .. versionadded:: 2.9

    Parameters
    ----------
    *components: :class:`ActionRow` | :class:`Section` | :class:`TextDisplay` | :class:`MediaGallery` | :class:`FileComponent` | :class:`Separator`
        The items within this item.
    label: :class:`str` | :obj:`None`
        The label of this item.
    description: :class:`str` | :obj:`None`
        The description of this item.
    expanded: :class:`bool`
        Whether this item is expanded by default. Defaults to ``False``.
    """

    __item_repr_attributes__: tuple[str, ...] = (
        "components",
        "label",
        "description",
        "expanded",
    )

    def __init__(
        self,
        *components: CollapsibleItemComponents,
        label: str | None = None,
        description: str | None = None,
        expanded: bool = False,
    ):
        super().__init__()

        self.components: list[CollapsibleItemComponents] = []
        self.parent: Collapsible[DesignerView] | DesignerView | None = None

        self._underlying: CollapsibleItemComponent = self._generate_underlying(
            label=label, description=description, expanded=expanded
        )
        for c in components:
            self.add_item(c)

    @override
    def __repr__(self) -> str:
        attrs = " ".join(
            f"{key}={getattr(self, key)!r}" for key in self.__item_repr_attributes__
        )
        return f"<{self.__class__.__name__} {attrs}>"

    @property
    def label(self) -> str | None:
        """The label of the group, if available."""
        return self.underlying.label

    @label.setter
    def label(self, value: str | None):
        self.underlying.label = str(value) if value is not None else value

    @property
    def description(self) -> str | None:
        """The property of the group, if available."""
        return self.underlying.description

    @description.setter
    def description(self, value: str | None):
        self.underlying.description = str(value) if value is not None else value

    @property
    def expanded(self) -> bool:
        """Whether this item is expanded by default."""
        return self.underlying.expanded

    @expanded.setter
    def expanded(self, value: bool):
        self.underlying.expanded = bool(value)

    def add_item(self, item: CollapsibleItemComponents) -> Self:
        """Adds an :class:`~discord.ui.MenuActionItem` to the overflow group.

        Parameters
        ----------
        item: :class:`~discord.ui.MenuActionItem`
            The gallery item to add to the gallery.

        Raises
        ------
        TypeError
            A :class:`~discord.ui.MenuActionItem` was not passed.
        """
        if not isinstance(
            item, ViewItem
        ):  # pyright: ignore[reportUnnecessaryIsInstance]
            raise TypeError(
                f"expected ViewItem not {item.__class__!r}"
            )  # pyright: ignore[reportUnreachable]

        if isinstance(item, (Button, Select)):
            raise TypeError(
                f"{item.__class__!r} cannot be added directly. Use ActionRow instead."
            )

        if len(self.components) >= 10:
            raise ValueError("OverflowMenuGroup cannot have more than 8 components")

        item.parent = self  # pyright: ignore[reportAttributeAccessIssue]

        self.components.append(item)
        self._add_component_from_item(item)
        return self

    def remove_item(self, item: ViewItem | str | int) -> Self:
        """Removes a component from the item. If an int or str is passed, it will remove by Item :attr:`id` or ``custom_id`` respectively.

        Parameters
        ----------
        item: :class:`ViewItem` | :class:`int` | :class:`str`
            The item, ``id``, or item ``custom_id`` to remove from the item.
        """

        if isinstance(item, (str, int)):
            item = self.get_item(item)
        try:
            if item.parent is self:
                self.items.remove(item)
                item.parent = None
            else:
                item.parent.remove_item(item)
        except ValueError:
            pass
        return self

    def get_item(self, id: str | int) -> ViewItem | None:
        """Get an item from this item. Roughly equivalent to `utils.get(item.components, ...)`.
        If an ``int`` is provided, the item will be retrieved by ``id``, otherwise by ``custom_id``.
        This method will also search for nested items.

        Parameters
        ----------
        id: :class:`str` | :class:`int`
            The id or custom_id of the item to get.

        Returns
        -------
        :class:`ViewItem` | :obj:`None`
            The item with the matching ``id`` or ``custom_id`` if it exists.
        """
        if not id:
            return None
        attr = "id" if isinstance(id, int) else "custom_id"
        child = find(lambda i: getattr(i, attr, None) == id, self.components)
        if not child:
            for i in self.components:
                if hasattr(i, "get_item") and (child := i.get_item(id)):
                    return child
        return child

    def add_row(
        self,
        *items: ViewItem,
        id: int | None = None,
    ) -> Self:
        """Adds an :class:`ActionRow` to the item.

        To append a pre-existing :class:`ActionRow`, use :meth:`add_item` instead.

        Parameters
        ----------
        *items: :class:`Button` | :class:`Select`
            The items this action row contains.
        id: :class:`int` | :obj:`None`
            The action row's ID.
        """

        return self.add_item(ActionRow(*items, id=id))

    def add_section(
        self,
        *items: ViewItem,
        accessory: ViewItem,
        id: int | None = None,
    ) -> Self:
        """Adds a :class:`Section` to the item.

        To append a pre-existing :class:`Section`, use the
        :meth:`add_item` method, instead.

        Parameters
        ----------
        *items: :class:`ViewItem`
            The items contained in this section, up to 3.
            Currently only supports :class:`~discord.ui.TextDisplay`.
        accessory: :class:`ViewItem` | :obj:`None`
            The section's accessory. This is displayed in the top right of the section.
            Currently only supports :class:`~discord.ui.Button` and :class:`~discord.ui.Thumbnail`.
        id: :class:`int` | :obj:`None`
            The section's ID.
        """
        return self.add_item(Section(*items, accessory=accessory, id=id))

    def add_text(self, content: str, id: int | None = None) -> Self:
        """Adds a :class:`TextDisplay` to the item.

        Parameters
        ----------
        content: :class:`str`
            The content of the TextDisplay
        id: :class:`int` | :obj:`None`
            The text displays' ID.
        """
        return self.add_item(TextDisplay(content, id=id))

    def add_gallery(
        self,
        *items: MediaGalleryItem,
        id: int | None = None,
    ) -> Self:
        """Adds a :class:`MediaGallery` to the item.

        To append a pre-existing :class:`MediaGallery`, use :meth:`add_item` instead.

        Parameters
        ----------
        *items: :class:`MediaGalleryItem`
            The media this gallery contains.
        id: :class:`int` | :obj:`None`
            The gallery's ID.
        """
        return self.add_item(MediaGallery(*items, id=id))

    def add_file(self, url: str, spoiler: bool = False, id: int | None = None) -> Self:
        """Adds a :class:`File` to the item.

        Parameters
        ----------
        url: :class:`str`
            The URL of this file's media. This must be an ``attachment://`` URL that references a :class:`~discord.File`.
        spoiler: :class:`bool` | :obj:`None`
            Whether the file has the spoiler overlay. Defaults to ``False``.
        id: :class:`int` | :obj:`None`
            The file's ID.
        """
        return self.add_item(File(url, spoiler=spoiler, id=id))

    def add_separator(
        self,
        *,
        divider: bool = True,
        spacing: SeparatorSpacingSize = SeparatorSpacingSize.small,
        id: int | None = None,
    ) -> Self:
        """Adds a :class:`Separator` to the item.

        Parameters
        ----------
        divider: :class:`bool`
            Whether the separator is a divider. Defaults to ``True``.
        spacing: :class:`~discord.SeparatorSpacingSize`
            The spacing size of the separator. Defaults to :attr:`~discord.SeparatorSpacingSize.small`.
        id: :class:`int` | :obj:`None`
            The separator's ID.
        """
        return self.add_item(Separator(divider=divider, spacing=spacing, id=id))

    def copy_text(self) -> str:
        """Returns the text of all :class:`~discord.ui.TextDisplay` items in this container.
        Equivalent to the `Copy Text` option on Discord clients.
        """
        return "\n".join(t for i in self.components if (t := i.copy_text()))

    def disable_all_items(
        self, *, exclusions: list[CollapsibleItemAllChildren] | None = None
    ) -> Self:
        """
        Disables all items in the item.

        Parameters
        ----------
        exclusions: List[:class:`MenuActionItem`] | :obj:`None`
            A list of items in `self.items` to not disable.
        """
        for item in self.walk_items():
            if exclusions is None or item not in exclusions:
                item.disabled = True
        return self

    def enable_all_items(
        self, *, exclusions: list[CollapsibleItemAllChildren] | None = None
    ) -> Self:
        """
        Enables all items in the item.

        Parameters
        ----------
        exclusions: List[:class:`MenuActionItem`] | :obj:`None`
            A list of items in `self.items` to not enable.
        """
        for item in self.walk_items():
            if exclusions is None or item not in exclusions:
                item.disabled = False
        return self

    def _generate_underlying(
        self,
        label: str | None = None,
        description: str | None = None,
        expanded: bool | None = None,
    ) -> CollapsibleItemComponent:
        components: list[Component] = []
        for component in self.components:
            components.append(component._generate_underlying())
        payload = {
            "components": [],
        }
        if label:
            payload["label"] = label
        elif hasattr(self, "_underlying") and self.label:
            payload["label"] = self.label
        if description:
            payload["description"] = description
        elif hasattr(self, "_underlying") and self.description:
            payload["description"] = self.description
        if expanded is not None:
            payload["expanded"] = expanded
        elif hasattr(self, "_underlying") and self.expanded is not None:
            payload["expanded"] = self.expanded
        item = CollapsibleItemComponent(cast("CollapsibleItemPayload", payload))
        item.components = components
        return item

    def _add_component_from_item(self, item: CollapsibleItemComponent):
        self.underlying.components.append(item._generate_underlying())

    def _set_components(self, components: list[CollapsibleItemComponent]):
        self.underlying.components.clear()
        for component in components:
            self._add_component_from_item(item=component)

    @property
    def view(self) -> DesignerView | None:
        """Gets the parent view associated with this item.

        The view refers to the structure that holds this item. This is typically set
        automatically when the item is added to a view.

        Returns
        -------
        :class:`BaseView` | :obj:`None`
            The parent view of this item, or ``None`` if the item is not attached to any view.
        """
        if self.parent:
            from .view import BaseView

            if isinstance(self.parent, BaseView):
                return self.parent
            return self.parent.view
        return None

    @property
    def underlying(self) -> CollapsibleItemComponent:
        return self._underlying

    @underlying.setter
    def underlying(self, value: CollapsibleItemComponent) -> None:
        self._underlying = value

    def is_dispatchable(self) -> bool:
        return any(component.is_dispatchable() for component in self.components)

    def is_persistent(self) -> bool:
        return all(component.is_persistent() for component in self.components)

    def is_storable(self) -> bool:
        return self.is_dispatchable()

    def refresh_component(self, component: CollapsibleItemComponent) -> None:
        self.underlying = component
        for i, y in enumerate(component.components):
            x = self.components[i]
            x.refresh_component(y)

    def walk_items(self) -> Iterator[CollapsibleItemAllChildren]:
        for component in self.components:
            if hasattr(component, "walk_items"):
                yield from component.walk_items()
            else:
                yield component

    def to_component_dict(self) -> CollapsibleItemPayload:
        self._underlying = self._generate_underlying()
        return self.underlying.to_dict()

    @classmethod
    def from_component(cls, component: CollapsibleItemComponent) -> Self:
        components: list[CollapsibleItemComponents] = [
            _component_to_item(c) for c in component.components
        ]
        return cls(
            *components,
            label=component.label,
            description=component.description,
            expanded=component.expanded,
        )

    callback: None = None
