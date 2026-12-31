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

import os
from types import NoneType
from typing import TYPE_CHECKING

from typing_extensions import override

from ..colour import Colour
from ..components import ColourPicker as ColourPickerComponent
from ..enums import ComponentType
from .item import ModalItem

__all__ = ("ColorPicker", "ColourPicker")

if TYPE_CHECKING:
    from ..interactions import Interaction
    from ..types.components import ColourPickerComponent as ColourPickerComponentPayload


class ColourPicker(ModalItem):
    """Represents a UI Colour Picker component. Also aliased to ``ColorPicker``.

    .. versionadded:: 2.9

    Parameters
    ----------
    custom_id: :class:`str` | :obj:`None`
        The custom ID of the colour picker that gets received during an interaction.
    default: :class:`Colour` | :class:`int` | :obj:`None`
        The default colour to display, if applicable.
    required: :class:`bool`
        Whether the colour picker requires a selection or not. Defaults to ``True``.
    id: :class:`int` | :obj:`None`
        The colour picker's ID.
    """

    __item_repr_attributes__: tuple[str, ...] = (
        "default",
        "required",
        "custom_id",
        "id",
    )

    def __init__(
        self,
        *,
        custom_id: str | None = None,
        default: int | Colour | None = None,
        required: bool = True,
        id: int | None = None,
    ):
        super().__init__()
        if custom_id is not None and not isinstance(custom_id, str):
            raise TypeError(
                f"expected custom_id to be str, not {custom_id.__class__.__name__}"
            )

        if not isinstance(required, bool):
            raise TypeError(f"required must be bool, not {required.__class__.__name__}")
        custom_id = os.urandom(16).hex() if custom_id is None else custom_id
        self._value: Colour | None = None

        self._underlying: ColourPickerComponent = self._generate_underlying(
            custom_id=custom_id,
            default=default,
            required=required,
            id=id,
        )

    def _generate_underlying(
        self,
        custom_id: str | None = None,
        default: int | Colour | None = None,
        required: bool | None = None,
        id: int | None = None,
    ) -> ColourPickerComponent:
        super()._generate_underlying(ColourPickerComponent)
        return ColourPickerComponent._raw_construct(
            type=ComponentType.colour_picker,
            custom_id=custom_id or self.custom_id,
            default=Colour.resolve_value(
                default if default is not None else self.default
            ),
            required=required if required is not None else self.required,
            id=id or self.id,
        )

    @property
    def custom_id(self) -> str:
        """The custom id that gets received during an interaction."""
        return self.underlying.custom_id

    @custom_id.setter
    def custom_id(self, value: str):
        if not isinstance(value, str):
            raise TypeError(f"custom_id must be str not {value.__class__.__name__}")
        if len(value) > 100:
            raise ValueError("custom_id must be 100 characters or fewer")
        self.underlying.custom_id = value

    @property
    def required(self) -> bool:
        """Whether this colour picker is required or not. Defaults to ``True``"""
        return self.underlying.required

    @required.setter
    def required(self, value: bool):
        if not isinstance(value, bool):
            raise TypeError(f"required must be bool, not {value.__class__.__name__}")
        self.underlying.required = bool(value)

    @property
    def default(self) -> Colour | None:
        """The default colour to display, if applicable."""
        return self.underlying.default

    @default.setter
    def default(self, value: int | Colour | None):
        if not isinstance(value, (int, Colour, NoneType)):
            raise TypeError(
                f"default must be int, Colour or NoneType, not {value.__class__.__name__}"
            )
        self.underlying.default = Colour.resolve_value(value)

    @property
    def value(self) -> Colour | None:
        """The colour submitted by the user. This will be ``None`` if the colour picker has not been submitted via a modal yet."""
        return self._value

    def to_component_dict(self) -> ColourPickerComponentPayload:
        return self.underlying.to_dict()

    def refresh_state(self, data) -> None:
        self._value = data.get("value", None)
        if self._value is not None:
            self._value = Colour(self._value)

    def refresh_from_modal(
        self, interaction: Interaction, data: ColourPickerComponentPayload
    ) -> None:
        return self.refresh_state(data)

    @override
    @classmethod
    def from_component(
        cls: type[ColourPicker], component: ColourPickerComponent
    ) -> ColourPicker:
        return cls(
            custom_id=component.custom_id,
            default=component.default,
            required=component.required,
            id=component.id,
        )


ColorPicker = ColourPicker
