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

import asyncio
import contextlib
import logging
import os
import sys
import time
from collections.abc import Iterator, Sequence
from functools import partial
from itertools import groupby
from typing import (
    TYPE_CHECKING,
    Any,
    ClassVar,
    TypeVar,
)

from typing_extensions import Self, override

from ..components import ActionRow as ActionRowComponent
from ..components import Button as ButtonComponent
from ..components import Checkbox as CheckboxComponent
from ..components import CheckboxGroup as CheckboxGroupComponent
from ..components import Component
from ..components import Container as ContainerComponent
from ..components import FileComponent
from ..components import FileUpload as FileUploadComponent
from ..components import InputText as InputTextComponent
from ..components import Label as LabelComponent
from ..components import MediaGallery as MediaGalleryComponent
from ..components import RadioGroup as RadioGroupComponent
from ..components import Section as SectionComponent
from ..components import SelectMenu as SelectComponent
from ..components import Separator as SeparatorComponent
from ..components import TextDisplay as TextDisplayComponent
from ..components import Thumbnail as ThumbnailComponent
from ..components import _component_factory
from ..embeds import Embed
from ..enums import ChannelType, SeparatorSpacingSize
from ..errors import Forbidden, InvalidArgument, NotFound
from ..utils import find
from .core import ItemInterface, _item_getter
from .item import Item, ItemCallbackType, ModalItem, ViewItem

__all__ = (
    "BaseView",
    "View",
    "DesignerView",
    "_component_to_item",
    "_walk_all_components",
)


if TYPE_CHECKING:
    from ..components import MediaGalleryItem
    from ..interactions import Interaction, InteractionMessage
    from ..message import Message
    from ..state import ConnectionState
    from ..types.components import Component as ComponentPayload

_log = logging.getLogger(__name__)

V = TypeVar("V", bound="BaseView", covariant=True)


def _walk_all_components(components: list[Component]) -> Iterator[Component]:
    for item in components:
        if isinstance(item, ActionRowComponent):
            yield from item.children
        else:
            yield item


def _walk_all_components_v2(components: list[Component]) -> Iterator[Component]:
    for item in components:
        if isinstance(item, ActionRowComponent):
            yield from item.children
        elif isinstance(item, (SectionComponent, ContainerComponent)):
            yield from item.walk_components()
        else:
            yield item


def _component_to_item(component: Component) -> ViewItem[V] | ModalItem | Item:

    if isinstance(component, ButtonComponent):
        from .button import Button

        return Button.from_component(component)
    if isinstance(component, SelectComponent):
        from .select import Select

        return Select.from_component(component)
    if isinstance(component, SectionComponent):
        from .section import Section

        return Section.from_component(component)
    if isinstance(component, TextDisplayComponent):
        from .text_display import TextDisplay

        return TextDisplay.from_component(component)
    if isinstance(component, ThumbnailComponent):
        from .thumbnail import Thumbnail

        return Thumbnail.from_component(component)
    if isinstance(component, MediaGalleryComponent):
        from .media_gallery import MediaGallery

        return MediaGallery.from_component(component)
    if isinstance(component, FileComponent):
        from .file import File

        return File.from_component(component)
    if isinstance(component, SeparatorComponent):
        from .separator import Separator

        return Separator.from_component(component)
    if isinstance(component, ContainerComponent):
        from .container import Container

        return Container.from_component(component)
    if isinstance(component, ActionRowComponent):
        from .action_row import ActionRow

        return ActionRow.from_component(component)
    if isinstance(component, LabelComponent):
        from .label import Label

        return Label.from_component(component)
    if isinstance(component, InputTextComponent):
        from .input_text import InputText

        return InputText.from_component(component)
    if isinstance(component, FileUploadComponent):
        from .file_upload import FileUpload

        return FileUpload.from_component(component)
    if isinstance(component, RadioGroupComponent):
        from .radio_group import RadioGroup

        return RadioGroup.from_component(component)
    if isinstance(component, CheckboxGroupComponent):
        from .checkbox_group import CheckboxGroup

        return CheckboxGroup.from_component(component)
    if isinstance(component, CheckboxComponent):
        from .checkbox import Checkbox

        return Checkbox.from_component(component)
    return Item.from_component(component)


class _ViewWeights:
    __slots__ = ("weights",)

    def __init__(self, children: list[ViewItem[V]]):
        self.weights: list[int] = [0, 0, 0, 0, 0]

        def key(i):
            return sys.maxsize if i.row is None else i.row

        children = sorted(children, key=key)
        for row, group in groupby(children, key=key):
            for item in group:
                self.add_item(item)

    def find_open_space(self, item: ViewItem[V]) -> int:
        for index, weight in enumerate(self.weights):
            # check if open space AND (next row has no items OR this is the last row)
            if (weight + item.width <= 5) and (
                (index < len(self.weights) - 1 and self.weights[index + 1] == 0)
                or index == len(self.weights) - 1
            ):
                return index

        raise ValueError("could not find open space for item")

    def add_item(self, item: ViewItem[V]) -> None:
        if item.row is not None:
            total = self.weights[item.row] + item.width
            if total > 5:
                raise ValueError(
                    f"item would not fit at row {item.row} ({total} > 5 width)"
                )
            self.weights[item.row] = total
            item._rendered_row = item.row
        else:
            index = self.find_open_space(item)
            self.weights[index] += item.width
            item._rendered_row = index

    def remove_item(self, item: ViewItem[V]) -> None:
        if item._rendered_row is not None:
            self.weights[item._rendered_row] -= item.width
            item._rendered_row = None

    def clear(self) -> None:
        self.weights = [0, 0, 0, 0, 0]


class BaseView(ItemInterface):
    """The base class for UI views used in messages.

    .. versionadded:: 2.7
    """

    __discord_ui_view__: ClassVar[bool] = True
    MAX_ITEMS: int

    def __init__(
        self,
        *items: ViewItem[V],
        timeout: float | None = 180.0,
        disable_on_timeout: bool = False,
        store: bool = True,
    ):
        super().__init__(*items, timeout=timeout, store=store)
        self.disable_on_timeout = disable_on_timeout
        self.id: str = os.urandom(16).hex()
        self._message: Message | InteractionMessage | None = None
        self.parent: Interaction | None = None

    def add_item(self, item: ViewItem[V]) -> Self:
        """Adds an item to the view.

        Parameters
        ----------
        item: :class:`ViewItem`
            The item to add to the view.

        Raises
        ------
        TypeError
            An :class:`ViewItem` was not passed.
        ValueError
            Maximum number of children has been exceeded
        """

        if len(self) >= self.MAX_ITEMS:
            raise ValueError("maximum number of children exceeded")

        if not isinstance(item, ViewItem):
            raise TypeError(f"expected ViewItem not {item.__class__!r}")

        item.parent = self
        self.children.append(item)
        return self

    def remove_item(self, item: ViewItem[V] | int | str) -> Self:
        """Removes an item from the view. If an :class:`int` or :class:`str` is passed,
        the item will be removed by ViewItem ``id`` or ``custom_id`` respectively.

        Parameters
        ----------
        item: :class:`ViewItem` | :class:`int` | :class:`str`
            The item, item ``id``, or item ``custom_id`` to remove from the view.

        Returns
        -------
        :class:`BaseView`
            The view instance.
        """

        if isinstance(item, (str, int)):
            item = self.get_item(item)
            if not item:
                return self
        try:
            if item.parent is self:
                self.children.remove(item)
                item.parent = None
            else:
                item.parent.remove_item(item)
        except ValueError:
            pass
        return self

    def clear_items(self) -> Self:
        """Removes all items from this view."""
        for child in self.children:
            child.parent = None
        self.children.clear()
        return self

    async def interaction_check(self, interaction: Interaction) -> bool:
        """|coro|

        A callback that is called when an interaction happens within the view
        that checks whether the view should process item callbacks for the interaction.

        This is useful to override if, for example, you want to ensure that the
        interaction author is a given user.

        The default implementation of this returns ``True``.

        If this returns ``False``, :meth:`on_check_failure` is called.

        .. note::

            If an exception occurs within the body then the check
            is considered a failure and :meth:`on_error` is called.

        Parameters
        ----------
        interaction: :class:`~discord.Interaction`
            The interaction that occurred.

        Returns
        -------
        :class:`bool`
            Whether the view children's callbacks should be called.
        """
        return True

    async def on_timeout(self) -> None:
        """|coro|

        A callback that is called when a view's timeout elapses without being explicitly stopped.
        """
        if self.disable_on_timeout:
            self.disable_all_items()

            if (
                not self._message
                or self._message.flags.ephemeral
                or (self._message.channel.type == ChannelType.private)
            ):
                message = self.parent
            else:
                message = self.message

            if message:
                with contextlib.suppress(NotFound, Forbidden):
                    m = await message.edit(view=self)
                    if m:
                        self._message = m

    async def on_check_failure(self, interaction: Interaction) -> None:
        """|coro|
        A callback that is called when a :meth:`BaseView.interaction_check` returns ``False``.
        This can be used to send a response when a check failure occurs.

        Parameters
        ----------
        interaction: :class:`~discord.Interaction`
            The interaction that occurred.
        """

    async def on_error(
        self, error: Exception, item: ViewItem[V], interaction: Interaction
    ) -> None:
        """|coro|

        A callback that is called when an item's callback or :meth:`interaction_check`
        fails with an error.

        The default implementation prints the traceback to stderr.

        Parameters
        ----------
        error: :class:`Exception`
            The exception that was raised.
        item: :class:`ViewItem`
            The item that failed the dispatch.
        interaction: :class:`~discord.Interaction`
            The interaction that led to the failure.
        """
        interaction.client.dispatch("view_error", error, item, interaction)

    def is_components_v2(self) -> bool:
        """Whether the view contains V2 components.

        A view containing V2 components cannot be sent alongside message content or embeds.
        """
        return any(item.underlying.is_v2() for item in self.children)

    async def _scheduled_task(self, item: ViewItem[V], interaction: Interaction):
        try:
            if self.timeout:
                self._timeout_expiry = time.monotonic() + self.timeout

            allow = await self.interaction_check(interaction)
            if not allow:
                return await self.on_check_failure(interaction)

            await item.callback(interaction)
        except Exception as e:
            return await self.on_error(e, item, interaction)

    def _start_listening_from_store(self, store: ViewStore) -> None:
        self._cancel_callback = partial(store.remove_view)
        if self.timeout:
            loop = asyncio.get_running_loop()
            if self._timeout_task is not None:
                self._timeout_task.cancel()

            self._timeout_expiry = time.monotonic() + self.timeout
            self._timeout_task = loop.create_task(self._timeout_task_impl())

    def _dispatch_timeout(self):
        if self._stopped.done():
            return

        self._stopped.set_result(True)
        if self._cancel_callback:
            self._cancel_callback(self)
            self._cancel_callback = None

        asyncio.create_task(
            self.on_timeout(), name=f"discord-ui-view-timeout-{self.id}"
        )

    def _dispatch_item(self, item: ViewItem[V], interaction: Interaction):
        if self._stopped.done():
            return

        if interaction.message:
            self.message = interaction.message

        asyncio.create_task(
            self._scheduled_task(item, interaction),
            name=f"discord-ui-view-dispatch-{self.id}",
        )

    def is_finished(self) -> bool:
        """Whether the view has finished interacting."""
        return self._stopped.done()

    def is_dispatchable(self) -> bool:
        return any(item.is_dispatchable() for item in self.children)

    def is_dispatching(self) -> bool:
        """Whether the view has been added for dispatching purposes."""
        return self._cancel_callback is not None

    def is_persistent(self) -> bool:
        """Whether the view is set up as persistent.

        A persistent view has all their components with a set ``custom_id`` and
        a :attr:`timeout` set to ``None``.
        """
        return self.timeout is None and all(
            item.is_persistent() for item in self.children
        )

    def stop(self) -> None:
        """Stops listening to interaction events from this view.

        This operation cannot be undone.
        """
        if not self._stopped.done():
            self._stopped.set_result(False)

        self._timeout_expiry = None
        if self._timeout_task is not None:
            self._timeout_task.cancel()
            self._timeout_task = None

        if self._cancel_callback:
            self._cancel_callback(self)
            self._cancel_callback = None

    async def wait(self) -> bool:
        """Waits until the view has finished interacting.

        A view is considered finished when :meth:`stop`
        is called, or it times out.

        Returns
        -------
        :class:`bool`
            If ``True``, then the view timed out. If ``False`` then
            the view finished normally.
        """
        return await self._stopped

    def disable_all_items(self, *, exclusions: list[ViewItem[V]] | None = None) -> Self:
        """
        Disables all buttons and select menus in the view.

        Parameters
        ----------
        exclusions: List[:class:`ViewItem`] | :obj:`None`
            A list of items in `self.children` to not disable from the view.
        """
        for child in self.children:
            if hasattr(child, "disabled") and (
                exclusions is None or child not in exclusions
            ):
                child.disabled = True
            if hasattr(child, "disable_all_items"):
                child.disable_all_items(exclusions=exclusions)
        return self

    def enable_all_items(self, *, exclusions: list[ViewItem[V]] | None = None) -> Self:
        """
        Enables all buttons and select menus in the view.

        Parameters
        ----------
        exclusions: List[:class:`ViewItem`] | :obj:`None`
            A list of items in `self.children` to not enable from the view.
        """
        for child in self.children:
            if hasattr(child, "disabled") and (
                exclusions is None or child not in exclusions
            ):
                child.disabled = False
            if hasattr(child, "enable_all_items"):
                child.enable_all_items(exclusions=exclusions)
        return self

    def copy_text(self) -> str:
        """Returns the text of all :class:`~discord.ui.TextDisplay` items in this View.
        Equivalent to the `Copy Text` option on Discord clients.
        """
        return "\n".join(t for i in self.children if (t := i.copy_text()))

    def walk_children(self) -> Iterator[ViewItem]:
        for item in self.children:
            if hasattr(item, "walk_items"):
                yield from item.walk_items()
            else:
                yield item

    @property
    def message(self):
        return self._message

    @message.setter
    def message(self, value):
        self._message = value

    @classmethod
    def from_message(
        cls,
        message: Message,
        /,
        *,
        timeout: float | None = 180.0,
        disable_on_timeout: bool = False,
        store: bool = True,
    ) -> BaseView:
        view = cls(timeout=timeout, disable_on_timeout=disable_on_timeout, store=store)
        for component in message.components:
            view.add_item(_component_to_item(component))
        return view


class View(BaseView):
    """Represents a legacy UI view for V1 components :class:`~discord.ui.Button` and :class:`~discord.ui.Select`.

    This object must be inherited to create a UI within Discord.

    .. versionadded:: 2.0

    .. versionchanged:: 2.7

        Now inherits from :class:`BaseView`

    Parameters
    ----------
    *items: :class:`ViewItem`
        The initial items attached to this view.
    timeout: :class:`float` | :obj:`None`
        Timeout in seconds from last interaction with the UI before no longer accepting input. Defaults to 180.0.
        If ``None`` then there is no timeout.
    disable_on_timeout: :class:`bool`
        Whether to disable the view when the timeout is reached. Defaults to ``False``.
    store: :class:`bool` | :obj:`None`
        Whether this view should be stored for callback listening. Setting it to ``False`` will ignore item callbacks and prevent their values from being refreshed. Defaults to ``True``.

    Attributes
    ----------
    timeout: :class:`float` | :obj:`None`
        Timeout from last interaction with the UI before no longer accepting input.
        If ``None`` then there is no timeout.
    children: List[:class:`ViewItem`]
        The list of children attached to this view.
    disable_on_timeout: :class:`bool`
        Whether to disable the view when the timeout is reached. Defaults to ``False``.
    message: :class:`.Message` | :obj:`None`
        The message that this view is attached to.
        If ``None`` then the view has not been sent with a message.
    parent: :class:`.Interaction` | :obj:`None`
        The parent interaction which this view was sent from.
        If ``None`` then the view was not sent using :meth:`InteractionResponse.send_message`.
    """

    __view_children_items__: ClassVar[list[ItemCallbackType]] = []
    MAX_ITEMS: int = 25

    def __init_subclass__(cls) -> None:
        children: list[ItemCallbackType] = []
        for base in reversed(cls.__mro__):
            for member in base.__dict__.values():
                if hasattr(member, "__discord_ui_model_type__"):
                    children.append(member)

        if len(children) > 40:
            raise TypeError("View cannot have more than 40 children")

        cls.__view_children_items__ = children

    def __init__(
        self,
        *items: ViewItem[V],
        timeout: float | None = 180.0,
        disable_on_timeout: bool = False,
        store: bool = True,
    ):
        super().__init__(
            timeout=timeout, disable_on_timeout=disable_on_timeout, store=store
        )

        for func in self.__view_children_items__:
            item: ViewItem[V] = func.__discord_ui_model_type__(
                **func.__discord_ui_model_kwargs__
            )
            item.callback = partial(func, self, item)
            item.parent = self
            setattr(self, func.__name__, item)
            self.children.append(item)

        self.__weights = _ViewWeights(self.children)
        for item in items:
            self.add_item(item)

    def to_components(self) -> list[dict[str, Any]]:
        def key(item: ViewItem[V]) -> int:
            return item._rendered_row or 0

        children = sorted(self.children, key=key)
        components: list[dict[str, Any]] = []
        for _, group in groupby(children, key=key):
            items = list(group)
            children = [item.to_component_dict() for item in items]
            if not children:
                continue

            components.append(
                {
                    "type": 1,
                    "components": children,
                }
            )

        return components

    @classmethod
    def from_message(
        cls,
        message: Message,
        /,
        *,
        timeout: float | None = 180.0,
        disable_on_timeout: bool = False,
        store: bool = True,
    ) -> View:
        """Converts a message's components into a :class:`View`.

        The :attr:`.Message.components` of a message are read-only
        and separate types from those in the ``discord.ui`` namespace.
        In order to modify and edit message components they must be
        converted into a :class:`View` first.

        Parameters
        ----------
        message: :class:`.Message`
            The message with components to convert into a view.
        timeout: :class:`float` | :obj:`None`
            The timeout of the converted view.
        disable_on_timeout: :class:`bool`
            Whether to disable the view when the timeout is reached. Defaults to ``False``.
        store: :class:`bool`
            Whether this view should be stored for callback listening. Setting it to ``False`` will ignore item callbacks and prevent their values from being refreshed. Defaults to ``True``.

        Returns
        -------
        :class:`View`
            The converted view. This always returns a :class:`View` and not
            one of its subclasses.
        """
        view = View(timeout=timeout, disable_on_timeout=disable_on_timeout, store=store)
        for component in _walk_all_components(message.components):
            view.add_item(_component_to_item(component))
        return view

    @classmethod
    def from_dict(
        cls,
        data: list[Component],
        /,
        *,
        timeout: float | None = 180.0,
        disable_on_timeout: bool = False,
        store: bool = True,
    ) -> View:
        """Converts a list of component dicts into a :class:`View`.

        Parameters
        ----------
        data: List[:class:`.Component`]
            The list of components to convert into a view.
        timeout: :class:`float` | :obj:`None`
            The timeout of the converted view.
        disable_on_timeout: :class:`bool`
            Whether to disable the view when the timeout is reached. Defaults to ``False``.
        store: :class:`bool`
            Whether this view should be stored for callback listening. Setting it to ``False`` will ignore item callbacks and prevent their values from being refreshed. Defaults to ``True``.

        Returns
        -------
        :class:`View`
            The converted view. This always returns a :class:`View` and not
            one of its subclasses.
        """
        view = View(timeout=timeout, disable_on_timeout=disable_on_timeout, store=store)
        components = [_component_factory(d) for d in data]
        for component in _walk_all_components(components):
            view.add_item(_component_to_item(component))
        return view

    def add_item(self, item: ViewItem[V]) -> Self:
        """Adds an item to the view. Attempting to add a :class:`~discord.ui.ActionRow` will add its children instead.

        Parameters
        ----------
        item: :class:`ViewItem`
            The item to add to the view.

        Raises
        ------
        TypeError
            An :class:`ViewItem` was not passed.
        ValueError
            Maximum number of children has been exceeded (25)
            or the row the item is trying to be added to is full.
        """

        if item.underlying.is_v2():
            raise ValueError(
                "cannot use V2 components in View. Use DesignerView instead."
            )
        if isinstance(item.underlying, ActionRowComponent):
            for i in item.children:
                self.add_item(i)
            return self

        super().add_item(item)
        self.__weights.add_item(item)
        return self

    def remove_item(self, item: ViewItem[V] | int | str) -> Self:
        """Removes an item from the view. If an :class:`int` or :class:`str` is passed,
        the item will be removed by Item ``id`` or ``custom_id`` respectively.

        Parameters
        ----------
        item: :class:`ViewItem` | :class:`int` | :class:`str`
            The item, item ``id``, or item ``custom_id`` to remove from the view.
        """

        super().remove_item(item)
        try:
            self.__weights.remove_item(item)
        except ValueError:
            pass
        return self

    def clear_items(self) -> Self:
        """Removes all items from the view."""
        super().clear_items()
        self.__weights.clear()
        return self

    def _refresh(self, components: list[Component]):
        # This is pretty hacky at the moment
        old_state: dict[tuple[int, str], ViewItem[V]] = {
            (item.type.value, item.custom_id): item
            for item in self.children
            if item.is_dispatchable()  # type: ignore
        }
        children: list[ViewItem[V]] = [
            item for item in self.children if not item.is_dispatchable()
        ]
        for component in _walk_all_components(components):
            try:
                older = old_state[(component.type.value, component.custom_id)]  # type: ignore
            except (KeyError, AttributeError):
                item = _component_to_item(component)
                if not item.is_dispatchable():
                    continue
                children.append(item)
            else:
                older.refresh_component(component)
                children.append(older)

        self.children = children

    def is_components_v2(self) -> bool:
        """Whether the view contains V2 components.

        A view containing V2 components cannot be sent alongside message content or embeds.

        This is always ``False`` for :class:`View`.
        """
        return False


class DesignerView(BaseView):
    """Represents a UI view compatible with v2 components.

    This object must be inherited to create a UI within Discord.

    .. versionadded:: 2.7

    Parameters
    ----------
    *items: :class:`ViewItem`
        The initial items attached to this view.
    timeout: :class:`float` | :obj:`None`
        Timeout in seconds from last interaction with the UI before no longer accepting input. Defaults to 180.0.
        If ``None`` then there is no timeout.
    disable_on_timeout: :class:`bool`
        Whether to disable the view's items when the timeout is reached. Defaults to ``False``.
    store: :class:`bool` | :obj:`None`
        Whether this view should be stored for callback listening. Setting it to ``False`` will ignore item callbacks and prevent their values from being refreshed. Defaults to ``True``.

    Attributes
    ----------
    timeout: :class:`float` | :obj:`None`
        Timeout from last interaction with the UI before no longer accepting input.
        If ``None`` then there is no timeout.
    children: List[:class:`ViewItem`]
        The list of items attached to this view.
    disable_on_timeout: :class:`bool`
        Whether to disable the view's items when the timeout is reached. Defaults to ``False``.
    message: :class:`.Message` | :obj:`None`
        The message that this view is attached to.
        If ``None`` then the view has not been sent with a message.
    parent: :class:`.Interaction` | :obj:`None`
        The parent interaction which this view was sent from.
        If ``None`` then the view was not sent using :meth:`InteractionResponse.send_message`.
    """

    MAX_ITEMS: int = 40

    def __init_subclass__(cls) -> None:
        for base in reversed(cls.__mro__):
            for member in base.__dict__.values():
                if hasattr(member, "__discord_ui_model_type__"):
                    raise ValueError(
                        "The @button and @select decorators are incompatible with DesignerView. Use ActionRow instead."
                    )

    @property
    def items(self) -> list[ViewItem[V]]:
        return self.children

    @items.setter
    def items(self, value: list[ViewItem[V]]) -> None:
        self.children = value

    @override
    def get_item(
        self, custom_id: str | int | None = None, **attrs: Any
    ) -> ViewItem[V] | None:
        if custom_id:
            attr = "id" if isinstance(custom_id, int) else "custom_id"
            attrs[attr] = custom_id
        return _item_getter(self.items, **attrs)

    @classmethod
    def from_message(
        cls,
        message: Message,
        /,
        *,
        timeout: float | None = 180.0,
        disable_on_timeout: bool = False,
        store: bool = True,
    ) -> DesignerView:
        """Converts a message's components into a :class:`DesignerView`.

        The :attr:`.Message.components` of a message are read-only
        and separate types from those in the ``discord.ui`` namespace.
        In order to modify and edit message components they must be
        converted into a :class:`View` first.

        Parameters
        ----------
        message: :class:`.Message`
            The message with components to convert into a view.
        timeout: :class:`float` | :obj:`None`
            The timeout of the converted view.
        disable_on_timeout: :class:`bool`
            Whether to disable the view when the timeout is reached. Defaults to ``False``.
        store: :class:`bool`
            Whether this view should be stored for callback listening. Setting it to ``False`` will ignore item callbacks and prevent their values from being refreshed. Defaults to ``True``.

        Returns
        -------
        :class:`View`
            The converted view. This always returns a :class:`DesignerView` and not
            one of its subclasses.
        """
        view = DesignerView(
            timeout=timeout, disable_on_timeout=disable_on_timeout, store=store
        )
        for component in message.components:
            view.add_item(_component_to_item(component))
        return view

    @classmethod
    def from_embed(
        cls,
        embed: Embed,
        /,
        *,
        timeout: float | None = 180.0,
    ) -> DesignerView:
        """Converts an embed's components into a :class:`DesignerView`.

        Parameters
        ----------
        embed: :class:`.Embed`
            The component embed to convert into a view.
        timeout: :class:`float` | :obj:`None`
            The timeout of the converted view.

        Returns
        -------
        :class:`DesignerView`
            The converted view. This always returns a :class:`DesignerView` and not
            one of its subclasses.
        """
        if embed.components is None:
            raise InvalidArgument("embed does not have components")
        view = DesignerView(timeout=timeout)
        for component in embed.components:
            view.add_item(_component_to_item(component))
        return view

    @classmethod
    def from_dict(
        cls,
        data: list[Component],
        /,
        *,
        timeout: float | None = 180.0,
        disable_on_timeout: bool = False,
        store: bool = True,
    ) -> DesignerView:
        """Converts a list of component dicts into a :class:`DesignerView`.

        Parameters
        ----------
        data: List[:class:`.Component`]
            The list of components to convert into a view.
        timeout: :class:`float` | :obj:`None`
            The timeout of the converted view.
        disable_on_timeout: :class:`bool`
            Whether to disable the view when the timeout is reached. Defaults to ``False``.
        store: :class:`bool`
            Whether this view should be stored for callback listening. Setting it to ``False`` will ignore item callbacks and prevent their values from being refreshed. Defaults to ``True``.

        Returns
        -------
        :class:`DesignerView`
            The converted view. This always returns a :class:`DesignerView` and not
            one of its subclasses.
        """
        view = DesignerView(
            timeout=timeout, disable_on_timeout=disable_on_timeout, store=store
        )
        components = [_component_factory(d) for d in data]
        for component in components:
            view.add_item(_component_to_item(component))
        return view

    def add_item(
        self,
        item: ViewItem[V],
        *,
        index: int | None = None,
        before: ViewItem[V] | str | int | None = None,
        after: ViewItem[V] | str | int | None = None,
        into: ViewItem[V] | str | int | None = None,
    ) -> Self:
        """Adds an item to the view.

        .. warning::

            You may specify only **one** of ``index``, ``before``, & ``after``. ``into`` will work together with those parameters.

        .. versionchanged:: 2.7.1
            Added new parameters ``index``, ``before``, ``after``, & ``into``.

        Parameters
        ----------
        item: :class:`ViewItem`
            The item to add to the view.
        index: class:`int` | :obj:`None`
            Add the new item at the specific index of :attr:`children`. Same behavior as Python's :func:`~list.insert`.
        before: :class:`ViewItem` | :class:`int` | :class:`str` | :obj:`None`
            Add the new item **before** the specified item. If an :class:`int` is provided, the item will be detected by ``id``, otherwise by ``custom_id``.
        after: :class:`ViewItem` | :class:`int` | :class:`str` | :obj:`None`
            Add the new item **after** the specified item. If an :class:`int` is provided, the item will be detected by ``id``, otherwise by ``custom_id``.
        into: :class:`ViewItem` | :class:`int` | :class:`str` | :obj:`None`
            Add the new item **into** the specified item. This would be equivalent to `into.add_item(item)`, where `into` is a :class:`ViewItem`.
            If an :class:`int` is provided, the item will be detected by ``id``, otherwise by ``custom_id``.

        Raises
        ------
        TypeError
            A :class:`ViewItem` was not passed,
            or ``into`` cannot contain other items.
        ValueError
            Maximum number of items has been exceeded (40),
            or a searched item could not be found in the view,
            or you specified multiple of before, after, or index.
        """
        if sum(x is not None for x in (before, after, index)) > 1:
            raise ValueError("Can only specify one of before, after, and index.")

        if len(self) + len(item) > self.MAX_ITEMS:
            raise ValueError("maximum number of children exceeded (40)")

        if not isinstance(item, ViewItem):
            raise TypeError(f"expected item to be ViewItem, not {item.__class__!r}")

        if isinstance(item.underlying, (SelectComponent, ButtonComponent)):
            raise ValueError(
                "cannot add Select or Button to DesignerView directly. Use ActionRow instead."
            )

        from .action_row import ActionRow
        from .container import Container
        from .section import Section

        if into and isinstance(into, (str, int)):
            resolved_parent = self.get_item(into)
            if not resolved_parent:
                raise ValueError(f"Could not find {into} in view.")
        else:
            resolved_parent = into or self
        if not isinstance(
            resolved_parent, (DesignerView, Container, Section, ActionRow)
        ):
            raise TypeError(
                f"cannot add items into {resolved_parent.__class__!r}, expected Container, Section, or ActionRow"
            )
        parent = resolved_parent

        if before is not None or after is not None:
            ref = before or after or 0
            ref_item: ViewItem[V] | None = (
                parent.get_item(ref) if isinstance(ref, (int, str)) else ref
            )
            if not ref_item:
                raise ValueError(
                    f"Could not find {before or after} in parent {parent}."
                )
            ref_parent = ref_item.parent
            if ref_parent is parent:
                try:
                    i = parent.items.index(ref_item)
                except ValueError:
                    raise ValueError(
                        f"Could not find {before or after} in view."
                    ) from None
                item.parent = parent
                if before:
                    parent.items.insert(i, item)
                else:
                    parent.items.insert(i + 1, item)
            elif isinstance(ref_parent, Container):
                ref_parent.add_item(item, before=before, after=after, into=into)
            elif isinstance(ref_parent, (Section, ActionRow)):
                ref_parent.add_item(item, before=before, after=after)
            else:
                raise ValueError(f"Could not find {before or after} in view.")
            return self

        elif index is not None:
            item.parent = parent
            parent.items.insert(index, item)
            return self

        item.parent = parent
        parent.items.append(item)
        return self

    def replace_item(
        self, original_item: ViewItem[V] | str | int, new_item: ViewItem[V]
    ) -> Self:
        """Directly replace an item in this view.
        If an :class:`int` or :class:`str` is provided, the item will be replaced by ``id`` or ``custom_id`` respectively.

        Parameters
        ----------
        original_item: :class:`ViewItem` | :class:`int` | :class:`str`
            The item, item ``id``, or item ``custom_id`` to replace in the view.
        new_item: :class:`ViewItem`
            The new item to insert into the view.

        Returns
        -------
        :class:`BaseView`
            The view instance.

        Raises
        ------
        TypeError
            A :class:`ViewItem` or id/custom_id was not passed.
        ValueError
            A searched item could not be found in the view.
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
            raise ValueError(f"Could not find {original_item} in view.")

        from .action_row import ActionRow
        from .container import Container
        from .section import Section

        target_parent = target_item.parent
        if target_parent is self:
            try:
                i = self.children.index(target_item)
            except ValueError:
                raise ValueError(f"Could not find {original_item} in view.") from None
            new_item.parent = self
            self.children[i] = new_item
            target_item.parent = None
        elif isinstance(target_parent, (DesignerView, Container, Section, ActionRow)):
            target_parent.replace_item(target_item, new_item)
        else:
            raise ValueError(f"Could not find {original_item} in view.")
        return self

    def add_row(
        self,
        *items: ViewItem[V],
        id: int | None = None,
    ) -> Self:
        """Adds an :class:`ActionRow` to the view.

        To append a pre-existing :class:`ActionRow`, use :meth:`add_item` instead.

        Parameters
        ----------
        *items: :class:`Button` | :class:`Select`
            The items this action row contains.
        id: :class:`int` | :obj:`None`
            The action row's ID.
        """
        from .action_row import ActionRow

        row = ActionRow(*items, id=id)

        return self.add_item(row)

    def add_container(
        self,
        *items: ViewItem[V],
        id: int | None = None,
    ) -> Self:
        """Adds a :class:`Container` to the view.

        To append a pre-existing :class:`Container`, use the
        :meth:`add_item` method, instead.

        Parameters
        ----------
        *items: :class:`ViewItem`
            The items contained in this container.
        id: :class:`int` | :obj:`None`
            The container's ID.
        """
        from .container import Container

        container = Container(*items, id=id)

        return self.add_item(container)

    def add_section(
        self,
        *items: ViewItem[V],
        accessory: ViewItem[V],
        id: int | None = None,
    ) -> Self:
        """Adds a :class:`Section` to the view.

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
        from .section import Section

        section = Section(*items, accessory=accessory, id=id)

        return self.add_item(section)

    def add_text(self, content: str, id: int | None = None) -> Self:
        """Adds a :class:`TextDisplay` to the view.

        Parameters
        ----------
        content: :class:`str`
            The content of the TextDisplay
        id: :class:`int` | :obj:`None`
            The text displays' ID.
        """
        from .text_display import TextDisplay

        text = TextDisplay(content, id=id)

        return self.add_item(text)

    def add_gallery(
        self,
        *items: MediaGalleryItem,
        id: int | None = None,
    ) -> Self:
        """Adds a :class:`MediaGallery` to the view.

        To append a pre-existing :class:`MediaGallery`, use :meth:`add_item` instead.

        Parameters
        ----------
        *items: :class:`MediaGalleryItem`
            The media this gallery contains.
        id: :class:`int` | :obj:`None`
            The gallery's ID.
        """
        from .media_gallery import MediaGallery

        g = MediaGallery(*items, id=id)

        return self.add_item(g)

    def add_file(self, url: str, spoiler: bool = False, id: int | None = None) -> Self:
        """Adds a :class:`File` to the view.

        Parameters
        ----------
        url: :class:`str`
            The URL of this file's media. This must be an ``attachment://`` URL that references a :class:`~discord.File`.
        spoiler: :class:`bool`
            Whether the file has the spoiler overlay. Defaults to ``False``.
        id: :class:`int` | :obj:`None`
            The file's ID.
        """
        from .file import File

        f = File(url, spoiler=spoiler, id=id)

        return self.add_item(f)

    def add_separator(
        self,
        *,
        divider: bool = True,
        spacing: SeparatorSpacingSize = SeparatorSpacingSize.small,
        id: int | None = None,
    ) -> Self:
        """Adds a :class:`Separator` to the container.

        Parameters
        ----------
        divider: :class:`bool`
            Whether the separator is a divider. Defaults to ``True``.
        spacing: :class:`~discord.SeparatorSpacingSize`
            The spacing size of the separator. Defaults to :attr:`~discord.SeparatorSpacingSize.small`.
        id: :class:`int` | :obj:`None`
            The separator's ID.
        """
        from .separator import Separator

        s = Separator(divider=divider, spacing=spacing, id=id)

        return self.add_item(s)

    def _refresh(self, components: list[Component]):
        # Refreshes view data using discord's values
        # Assumes the components and items are identical
        if not components:
            return

        i = 0
        for c in components:
            try:
                item = self.children[i]
            except IndexError:
                break
            else:
                item.refresh_component(c)
                i += 1

    def is_components_v2(self) -> bool:
        return len(self.children) > 5 or super().is_components_v2()


class ViewStore:
    def __init__(self, state: ConnectionState):
        # (component_type, message_id, custom_id): (BaseView, ViewItem)
        self._views: dict[tuple[int, int | None, str], tuple[BaseView, ViewItem[V]]] = (
            {}
        )
        # message_id: View
        self._synced_message_views: dict[int, BaseView] = {}
        self._state: ConnectionState = state

    @property
    def persistent_views(self) -> Sequence[BaseView]:
        views = {
            view.id: view
            for (_, (view, _)) in self._views.items()
            if view.is_persistent()
        }
        return list(views.values())

    def __verify_integrity(self) -> None:
        to_remove: list[tuple[int, int | None, str]] = []
        for k, (view, _) in self._views.items():
            if view.is_finished():
                to_remove.append(k)

        for k in to_remove:
            del self._views[k]

    def add_view(self, view: BaseView, message_id: int | None = None) -> None:
        if not view._store:
            return
        self.__verify_integrity()

        view._start_listening_from_store(self)
        for item in view.walk_children():
            if item.is_storable():
                self._views[(item.type.value, message_id, item.custom_id)] = (
                    view,
                    item,
                )  # type: ignore

        if message_id is not None:
            self._synced_message_views[message_id] = view

    def remove_view(self, view: BaseView):
        keys_to_remove = [
            key for key, (stored_view, _) in self._views.items() if stored_view is view
        ]
        for key in keys_to_remove:
            del self._views[key]

        for key, value in self._synced_message_views.items():
            if value.id == view.id:
                self.remove_message_view(key)
                break

    def remove_message_view(self, message_id: int) -> None:
        del self._synced_message_views[message_id]

    def get_message_view(self, message_id: int) -> BaseView | None:
        return self._synced_message_views.get(message_id)

    def dispatch(
        self, component_type: int, custom_id: str, interaction: Interaction
    ) -> None:
        self.__verify_integrity()
        message_id: int | None = interaction.message and interaction.message.id
        key = (component_type, message_id, custom_id)
        # Fallback to None message_id searches in case a persistent view
        # was added without an associated message_id
        value = self._views.get(key) or self._views.get(
            (component_type, None, custom_id)
        )
        if value is None:
            return

        view, item = value
        interaction.view = view
        item.refresh_state(interaction)
        view._dispatch_item(item, interaction)

    def is_message_tracked(self, message_id: int) -> bool:
        return message_id in self._synced_message_views

    def remove_message_tracking(self, message_id: int) -> BaseView | None:
        return self._synced_message_views.pop(message_id, None)

    def update_from_message(
        self, message_id: int, components: list[ComponentPayload]
    ) -> None:
        # pre-req: is_message_tracked == true
        view = self._synced_message_views[message_id]
        components = [_component_factory(d, state=self._state) for d in components]
        try:
            view._refresh(components)
        except Exception:
            _log.exception(
                "Failed to refresh View %s from Message %s due to mismatched state. Items may not have complete data.",
                view,
                message_id,
            )
