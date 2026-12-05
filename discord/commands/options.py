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

# temporary
# pyright: reportAny=false
# pyright: reportExplicitAny=false
# pyright: reportUnnecessaryIsInstance=false
# pyright: reportUnreachable=false

import inspect
import logging
import types
import typing
from collections.abc import Awaitable, Callable, Iterable, Sequence
from dataclasses import dataclass, field, fields
from types import UnionType
from typing import (
    TYPE_CHECKING,
    Annotated,
    Any,
    ClassVar,
    Generic,
    Literal,
    Optional,
    Protocol,
    TypeAlias,
    cast,
    get_args,
    get_origin,
    overload,
    runtime_checkable,
)

from typing_extensions import Self, TypeVar, override

from ..channel import (
    CategoryChannel,
    DMChannel,
    ForumChannel,
    MediaChannel,
    StageChannel,
    TextChannel,
    VoiceChannel,
)
from ..enums import ChannelType, FileType, SlashCommandOptionType
from ..threads import Thread
from ..user import _UserTag
from ..utils import MISSING, _takes_arguments_of, warn_deprecated

if TYPE_CHECKING:
    from typing import Concatenate

    from _typeshed import AnnotationForm

    from ..cog import Cog
    from ..types.interactions import (
        ApplicationCommandOption as ApplicationCommandOptionPayload,
    )
    from ..types.interactions import (
        ApplicationCommandOptionChoice as ApplicationCommandOptionChoicePayload,
    )
    from .context import ApplicationContext, AutocompleteContext

    AutocompleteReturnType: TypeAlias = (
        Iterable["OptionChoice"] | Iterable[str] | Iterable[int] | Iterable[float]
    )
    AR_T = TypeVar("AR_T", bound=AutocompleteReturnType)
    MaybeAwaitable: TypeAlias = AR_T | Awaitable[AR_T]
    AutocompleteFunction: TypeAlias = (
        Callable[[AutocompleteContext], MaybeAwaitable[AutocompleteReturnType]]
        | Callable[[Cog, AutocompleteContext], MaybeAwaitable[AutocompleteReturnType]]
        | Callable[[AutocompleteContext, Any], MaybeAwaitable[AutocompleteReturnType]]
        | Callable[
            [Cog, AutocompleteContext, Any], MaybeAwaitable[AutocompleteReturnType]
        ]
    )

    OptionInputType: TypeAlias = (
        type[str]
        | type[int]
        | type[float]
        | type[bool]
        | type["SupportsSlashCommandOptionType"]
        | "ThreadOption"
        | UnionType
    )


__all__ = (
    "SupportsSlashCommandOptionType",
    "ThreadOption",
    "Option",
    "OptionChoice",
    "OptionMetadata",
    "option",
)

CHANNEL_TYPE_MAP = {
    TextChannel: ChannelType.text,
    VoiceChannel: ChannelType.voice,
    StageChannel: ChannelType.stage_voice,
    CategoryChannel: ChannelType.category,
    Thread: ChannelType.public_thread,
    ForumChannel: ChannelType.forum,
    MediaChannel: ChannelType.media,
    DMChannel: ChannelType.private,
}

_log = logging.getLogger(__name__)


@runtime_checkable
class SupportsSlashCommandOptionType(Protocol):
    """A class (or instance) that maps to a :class:`SlashCommandOptionType`.

    This is implemented by all classes that can be used as an :class:`Option`'s input type,
    like :class:`~discord.abc.GuildChannel`, :class:`~discord.Member` or :class:`ThreadOption`.
    """

    _slash_command_option_type: ClassVar[SlashCommandOptionType]


class ThreadOption:
    """Represents a thread type that can be used to annotate a slash command parameter.

    .. versionadded:: 2.0

    Parameters
    ----------
    thread_type: Literal["public", "private", "news"]
        The thread type to expect for this options input.
    """

    _slash_command_option_type: ClassVar[SlashCommandOptionType] = (
        SlashCommandOptionType.channel
    )

    def __init__(self, thread_type: Literal["public", "private", "news"]):
        type_map = {
            "public": ChannelType.public_thread,
            "private": ChannelType.private_thread,
            "news": ChannelType.news_thread,
        }
        self._type: ChannelType = type_map[thread_type]


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


T = TypeVar("T", bound="str | int | float", default="str")
U = TypeVar("U")


class Option(Generic[T]):
    """Represents a selectable option for a slash command.

    Attributes
    ----------
    name: :class:`str`
        The name of this option visible in the UI.
    type: :class:`SlashCommandOptionType`
        The type of input that is expected for this option, passed as ``input_type``.
        Cannot be :attr:`~SlashCommandOptionType.sub_command` or :attr:`~SlashCommandOptionType.sub_command_group`.
    description: :class:`str` | :obj:`None`
        The description of this option. Must be between 1 and 100 characters.
    choices: list[:class:`OptionChoice`] | :obj:`None`
        The choices for this option. At most 25.
        Only applies to string, integer and number options, and cannot be combined with :attr:`autocomplete`.
    channel_types: list[:class:`discord.ChannelType`] | :obj:`None`
        The channel types that can be selected in this option.
        Only applies to channel options.
    required: :class:`bool`
        Whether this option is required. Always ``False`` if :attr:`default` is provided.
    default: Any
        The default value for this option, or ``MISSING`` if there is none.
    min_value: :class:`int` | :class:`float` | :obj:`None`
        The minimum value that can be entered. Only applies to integer and number options.
    max_value: :class:`int` | :class:`float` | :obj:`None`
        The maximum value that can be entered. Only applies to integer and number options.
    min_length: :class:`int` | :obj:`None`
        The minimum length of the string that can be entered. Must be between 0 and 6000 (inclusive).
        Only applies to string options.
    max_length: :class:`int` | :obj:`None`
        The maximum length of the string that can be entered. Must be between 1 and 6000 (inclusive).
        Only applies to string options.
    name_localizations: dict[:class:`str`, :class:`str`] | :obj:`None`
        The name localizations for this option. The values of this should be ``"locale": "name"``.
        See `here <https://docs.discord.com/developers/reference#locales>`_ for a list of valid locales.
    description_localizations: dict[:class:`str`, :class:`str`] | :obj:`None`
        The description localizations for this option. The values of this should be ``"locale": "description"``.
        See `here <https://docs.discord.com/developers/reference#locales>`_ for a list of valid locales.
    autocomplete: Callable | :obj:`None`
        The autocomplete handler for this option. See :attr:`autocomplete`.
        Only applies to string, integer and number options, and cannot be combined with :attr:`choices`.
    file_types: list[:class:`str` | :class:`FileType`] | :obj:`None`
        The file types allowed for this option. Supports a mix of :class:`FileType` and dot-prefixed extensions (e.g., ``".pdf"``).
        A maximum of 10 file types can be provided, up to 16 characters each.
        Only applies to attachment options.

        .. warning::
            This only checks the file extension. You will still need to validate the file contents.

    .. versionadded:: 2.0
    """

    # String options
    @overload
    def __init__(
        self: "Option[str]",
        name: str,
        input_type: Literal[SlashCommandOptionType.string] = ...,
        *,
        description: str | None = None,
        required: bool = True,
        default: Any = MISSING,
        name_localizations: dict[str, str] | None = None,
        description_localizations: dict[str, str] | None = None,
        choices: "Sequence[OptionChoice[str]] | None" = None,
        channel_types: None = None,
        min_value: None = None,
        max_value: None = None,
        min_length: int | None = None,
        max_length: int | None = None,
        autocomplete: "AutocompleteFunction | None" = None,
        file_types: None = None,
    ) -> None: ...

    # Integer options
    @overload
    def __init__(
        self: "Option[int]",
        name: str,
        input_type: Literal[SlashCommandOptionType.integer],
        *,
        description: str | None = None,
        required: bool = True,
        default: Any = MISSING,
        name_localizations: dict[str, str] | None = None,
        description_localizations: dict[str, str] | None = None,
        choices: "Sequence[OptionChoice[int]] | None" = None,
        channel_types: None = None,
        min_value: int | None = None,
        max_value: int | None = None,
        min_length: None = None,
        max_length: None = None,
        autocomplete: "AutocompleteFunction | None" = None,
        file_types: None = None,
    ) -> None: ...

    # Number options
    @overload
    def __init__(
        self: "Option[float]",
        name: str,
        input_type: Literal[SlashCommandOptionType.number],
        *,
        description: str | None = None,
        required: bool = True,
        default: Any = MISSING,
        name_localizations: dict[str, str] | None = None,
        description_localizations: dict[str, str] | None = None,
        choices: "Sequence[OptionChoice[float]] | None" = None,
        channel_types: None = None,
        min_value: int | float | None = None,
        max_value: int | float | None = None,
        min_length: None = None,
        max_length: None = None,
        autocomplete: "AutocompleteFunction | None" = None,
        file_types: None = None,
    ) -> None: ...

    # Channel options, optionally filtered by channel_types
    @overload
    def __init__(
        self,
        name: str,
        input_type: Literal[SlashCommandOptionType.channel],
        *,
        description: str | None = None,
        required: bool = True,
        default: Any = MISSING,
        name_localizations: dict[str, str] | None = None,
        description_localizations: dict[str, str] | None = None,
        choices: None = None,
        channel_types: Sequence[ChannelType] | None = None,
        min_value: None = None,
        max_value: None = None,
        min_length: None = None,
        max_length: None = None,
        autocomplete: None = None,
        file_types: None = None,
    ) -> None: ...

    # Attachment options, optionally filtered by file_types
    @overload
    def __init__(
        self,
        name: str,
        input_type: Literal[SlashCommandOptionType.attachment],
        *,
        description: str | None = None,
        required: bool = True,
        default: Any = MISSING,
        name_localizations: dict[str, str] | None = None,
        description_localizations: dict[str, str] | None = None,
        choices: None = None,
        channel_types: None = None,
        min_value: None = None,
        max_value: None = None,
        min_length: None = None,
        max_length: None = None,
        autocomplete: None = None,
        file_types: Sequence[FileType | str] | None = None,
    ) -> None: ...

    # Other options
    @overload
    def __init__(
        self,
        name: str,
        input_type: Literal[
            SlashCommandOptionType.boolean,
            SlashCommandOptionType.user,
            SlashCommandOptionType.role,
            SlashCommandOptionType.mentionable,
        ],
        *,
        description: str | None = None,
        required: bool = True,
        default: Any = MISSING,
        name_localizations: dict[str, str] | None = None,
        description_localizations: dict[str, str] | None = None,
        choices: None = None,
        channel_types: None = None,
        min_value: None = None,
        max_value: None = None,
        min_length: None = None,
        max_length: None = None,
        autocomplete: None = None,
        file_types: None = None,
    ) -> None: ...

    def __init__(
        self,
        name: str,
        input_type: SlashCommandOptionType = SlashCommandOptionType.string,
        *,
        description: str | None = None,
        choices: "Sequence[OptionChoice[str]] | Sequence[OptionChoice[int]] | Sequence[OptionChoice[float]] | None" = None,
        channel_types: Sequence[ChannelType] | None = None,
        required: bool = True,
        default: Any = MISSING,
        min_value: int | float | None = None,
        max_value: int | float | None = None,
        min_length: int | None = None,
        max_length: int | None = None,
        name_localizations: dict[str, str] | None = None,
        description_localizations: dict[str, str] | None = None,
        autocomplete: "AutocompleteFunction | None" = None,
        file_types: Sequence[FileType | str] | None = None,
    ) -> None:
        if not isinstance(name, str):
            raise TypeError(f"name must be a str, not {name.__class__.__name__}")
        self.name: str = name

        if description is not None and not 1 <= len(description) <= 100:
            raise ValueError("description must be between 1 and 100 characters")
        self.description: str | None = description

        if not isinstance(input_type, SlashCommandOptionType):
            raise TypeError(
                f"input_type must be a SlashCommandOptionType, not {input_type.__class__.__name__}"
            )
        if input_type in (
            SlashCommandOptionType.sub_command,
            SlashCommandOptionType.sub_command_group,
        ):
            raise TypeError(f"{input_type.name} is not a valid type for an Option")
        self.type: SlashCommandOptionType = input_type

        self.required: bool = required if default is MISSING else False
        self.default: Any = default

        self.name_localizations: dict[str, str] | None = name_localizations
        self.description_localizations: dict[str, str] | None = (
            description_localizations
        )

        # channel_types
        if channel_types is not None:
            if self.type is not SlashCommandOptionType.channel:
                raise TypeError(
                    f"channel_types can only be used with channel options, not {self.type.name}"
                )
            if not all(isinstance(t, ChannelType) for t in channel_types):
                raise TypeError("items in channel_types must be of type ChannelType")
        self.channel_types: list[ChannelType] | None = (
            list(channel_types) if channel_types is not None else None
        )

        # choices
        # the overloads tie the choices' value type to T
        self.choices: list[OptionChoice[T]] | None = (
            cast("list[OptionChoice[T]]", list(choices))
            if choices is not None
            else None
        )
        if self.choices is not None:
            if not self.type.choice_compatible:
                raise TypeError(
                    f"choices can only be used with string, integer or number options, not {self.type.name}"
                )
            if len(self.choices) > 25:
                raise ValueError("Option choices cannot exceed 25 items")
            for choice in self.choices:
                if not isinstance(choice, OptionChoice):
                    raise TypeError(
                        f"items in choices must be of type OptionChoice, not {choice.__class__.__name__}"
                    )
                if self.type not in choice.compatible_types:
                    raise TypeError(
                        f"choice {choice.name!r} has a value of type {choice.type.name}, "
                        + f"which is invalid for an option of type {self.type.name}"
                    )

        # autocomplete
        self._autocomplete: AutocompleteFunction | None = None
        self._autocomplete_is_instance_method: bool = False
        self.autocomplete = autocomplete
        if self.autocomplete is not None:
            if not self.type.choice_compatible:
                raise TypeError(
                    f"autocomplete can only be used with string, integer or number options, not {self.type.name}"
                )
            if self.choices:
                raise TypeError("autocomplete cannot be used together with choices")

        # min_value / max_value
        self.min_value: int | float | None = min_value
        self.max_value: int | float | None = max_value
        if min_value is not None or max_value is not None:
            if not self.type.numeric:
                raise TypeError(
                    f"min_value and max_value can only be used with integer or number options, not {self.type.name}"
                )
            check = (
                _is_int if self.type is SlashCommandOptionType.integer else _is_number
            )
            expected = (
                "int" if self.type is SlashCommandOptionType.integer else "int or float"
            )
            for attr, value in (("min_value", min_value), ("max_value", max_value)):
                if value is not None and not check(value):
                    raise TypeError(
                        f"{attr} must be {expected} for a {self.type.name} option, "
                        + f"not {value.__class__.__name__}"
                    )
            if (
                min_value is not None
                and max_value is not None
                and min_value > max_value
            ):
                raise ValueError("min_value cannot be greater than max_value")

        # min_length / max_length
        self.min_length: int | None = min_length
        self.max_length: int | None = max_length
        if min_length is not None or max_length is not None:
            if self.type is not SlashCommandOptionType.string:
                raise TypeError(
                    f"min_length and max_length can only be used with string options, not {self.type.name}"
                )
            for attr, value in (("min_length", min_length), ("max_length", max_length)):
                if value is not None and not _is_int(value):
                    raise TypeError(
                        f"{attr} must be int, not {value.__class__.__name__}"
                    )
            if min_length is not None and not 0 <= min_length <= 6000:
                raise ValueError("min_length must be between 0 and 6000 (inclusive)")
            if max_length is not None and not 1 <= max_length <= 6000:
                raise ValueError("max_length must be between 1 and 6000 (inclusive)")
            if (
                min_length is not None
                and max_length is not None
                and min_length > max_length
            ):
                raise ValueError("min_length cannot be greater than max_length")

        # file_types
        self.file_types: list[FileType | str] | None = None
        if file_types is not None:
            if self.type is not SlashCommandOptionType.attachment:
                raise TypeError(
                    f"file_types can only be used with attachment options, not {self.type.name}"
                )
            if isinstance(file_types, str) or not isinstance(file_types, Sequence):
                raise TypeError(
                    f"file_types must be a sequence, not {file_types.__class__.__name__}"
                )
            if len(file_types) > 10:
                raise ValueError("file_types must be between 0 and 10 in length")
            for f in file_types:
                if isinstance(f, FileType):
                    continue
                if not isinstance(f, str):
                    raise TypeError(
                        "items in file_types must be of type str or FileType"
                    )
                if len(f) > 16:
                    raise ValueError(
                        "custom extensions provided in file_types must be a maximum of 16 characters in length"
                    )
                if not f.startswith("."):
                    raise ValueError(
                        'custom extensions provided in file_types must be dot-prefixed (e.g ".png")'
                    )
            self.file_types = list(file_types)

    def to_dict(self) -> "ApplicationCommandOptionPayload":
        as_dict: ApplicationCommandOptionPayload = {
            "name": self.name,
            "description": self.description or "No description provided",
            "type": self.type.value,
            "required": self.required,
            "autocomplete": bool(self.autocomplete),
        }
        if self.choices:
            as_dict["choices"] = [choice.to_dict() for choice in self.choices]
        if self.name_localizations:
            as_dict["name_localizations"] = self.name_localizations
        if self.description_localizations:
            as_dict["description_localizations"] = self.description_localizations
        if self.channel_types:
            as_dict["channel_types"] = [t.value for t in self.channel_types]
        if self.min_value is not None:
            as_dict["min_value"] = self.min_value
        if self.max_value is not None:
            as_dict["max_value"] = self.max_value
        if self.min_length is not None:
            as_dict["min_length"] = self.min_length
        if self.max_length is not None:
            as_dict["max_length"] = self.max_length
        if self.file_types:
            as_dict["file_types"] = [str(f) for f in self.file_types]

        return as_dict

    @override
    def __repr__(self) -> str:
        return f"<Option name={self.name!r} input_type={self.type} required={self.required}>"

    @property
    def autocomplete(self) -> "AutocompleteFunction | None":
        """
        The autocomplete handler for the option. Accepts a callable (sync or async)
        that takes a single required argument of :class:`AutocompleteContext` or two arguments
        of :class:`discord.Cog` (being the command's cog) and :class:`AutocompleteContext`.
        The callable must return an iterable of :class:`str` or :class:`OptionChoice`.
        Alternatively, :func:`discord.utils.basic_autocomplete` may be used in place of the callable.

        Returns
        -------
        :class:`AutocompleteFunction` | :obj:`None`

        .. versionchanged:: 2.7

        .. note::
            Does not validate the input value against the autocomplete results.
        """
        return self._autocomplete

    @autocomplete.setter
    def autocomplete(self, value: "AutocompleteFunction | None") -> None:
        self._autocomplete = value
        # this is done here so it does not have to be computed every time the autocomplete is invoked
        self._autocomplete_is_instance_method = (
            value is not None
            and sum(
                1
                for param in inspect.signature(value).parameters.values()
                if param.default == param.empty
                and param.kind not in (param.VAR_POSITIONAL, param.VAR_KEYWORD)
            )
            == 2
        )

    @staticmethod
    def _strip_none(seq: Sequence[U]) -> list[U]:
        return [t for t in seq if t is not None]

    @classmethod
    def _flatten_types(cls, annotation: "AnnotationForm") -> "AnnotationForm":
        origin = get_origin(annotation)
        if origin is Optional:  # pyright: ignore[reportDeprecated]
            return cls._flatten_types(get_args(annotation))
        if origin in (
            typing.Union,
            types.UnionType,
        ):  # pyright: ignore[reportDeprecated]
            return [
                cls._flatten_types(t) for t in get_args(annotation) if t is not None
            ]
        if origin is typing.Literal:
            return [type(t) for t in get_args(annotation)]
        return annotation

    @classmethod
    def from_annotation(cls, parameter_name: str, annotation: "AnnotationForm") -> Self:
        # Ok this is the messy part...
        found_input_type = annotation
        found_metadata = None

        # def cmd(ctx, param: Annotated[str, OptionMetadata(description="meow")])
        # extract type and put metadata aside
        if get_origin(found_input_type) is Annotated:
            found_input_type, *found_metadata = get_args(annotation)
            if isinstance(found_metadata, Sequence) and len(found_metadata) == 1:
                found_metadata = found_metadata[0]
            else:
                raise TypeError("Error mechanism TBD but this is not ok")

        # def cmd(ctx, param: discord.Member | discord.User)
        # def cmd(ctx, param: Literal["meow", "mrow"])
        # def cmd(ctx, param: Optional[Union[str, None]]) if you do that for some reason -_-
        found_input_type = cls._flatten_types(found_input_type)

        if isinstance(found_input_type, Sequence) and len(set(found_input_type)) == 1:
            found_input_type = found_input_type[0]
        elif isinstance(found_input_type, Sequence):
            if all(
                issubclass(t, _UserTag)
                for t in cast("Sequence[AnnotationForm]", found_input_type)
            ):
                found_input_type = SlashCommandOptionType.user
            # There are probably other intersect cases ?

        # def cmd(ctx, param: discord.Member), also parsing from the above, all the base ones basically
        if isinstance(found_input_type, SupportsSlashCommandOptionType):
            found_input_type = found_input_type._slash_command_option_type
        elif isinstance(found_input_type, type):
            if issubclass(found_input_type, str):
                found_input_type = SlashCommandOptionType.string
            elif issubclass(found_input_type, bool):
                found_input_type = SlashCommandOptionType.boolean
            elif issubclass(found_input_type, int):
                found_input_type = SlashCommandOptionType.integer
            elif issubclass(found_input_type, float):
                found_input_type = SlashCommandOptionType.number

        kwargs: dict[str, Any] = found_metadata.__dict__ or {} if found_metadata else {}
        kwargs.setdefault("name", parameter_name)
        kwargs["input_type"] = found_input_type

        return cls(**kwargs)


class OptionChoice(Generic[T]):
    """
    Represents a name:value pairing for a selected :class:`.Option`.

    .. versionadded:: 2.0

    Attributes
    ----------
    name: :class:`str`
        The name of the choice. Shown in the UI when selecting an option.
    value: :class:`str` | :class:`int` | :class:`float`
        The value of the choice. If not provided, will use the value of ``name``.
        A :class:`str` value must be 100 characters or fewer.
    type: :class:`SlashCommandOptionType`
        The option type this choice's value belongs to: :attr:`~SlashCommandOptionType.string`,
        :attr:`~SlashCommandOptionType.integer` or :attr:`~SlashCommandOptionType.number`.
    name_localizations: dict[:class:`str`, :class:`str`] | :obj:`None`
        The name localizations for this choice. The values of this should be ``"locale": "name"``.
        See `here <https://docs.discord.com/developers/reference#locales>`_ for a list of valid locales.
    """

    def __init__(
        self,
        name: str,
        value: T | None = None,
        name_localizations: dict[str, str] | None = None,
    ):
        self.name: str = str(name)
        if not 1 <= len(self.name) <= 100:
            raise ValueError("choice name must be between 1 and 100 characters")

        if value is None:
            value = cast("T", self.name)
        # bool must be ruled out before int, since bool is a subclass of int
        self.type: SlashCommandOptionType
        if isinstance(value, bool):
            raise TypeError("choice value must be str, int or float, not bool")
        if isinstance(value, str):
            if len(value) > 100:
                raise ValueError("choice value must be 100 characters or fewer")
            self.type = SlashCommandOptionType.string
        elif isinstance(value, int):
            self.type = SlashCommandOptionType.integer
        elif isinstance(value, float):
            self.type = SlashCommandOptionType.number
        else:
            raise TypeError(
                f"choice value must be str, int or float, not {value.__class__.__name__}"
            )
        self.value: T = value

        self.name_localizations: dict[str, str] | None = name_localizations

    @property
    def compatible_types(self) -> frozenset[SlashCommandOptionType]:
        """The option types this choice can be used with."""
        if self.type is SlashCommandOptionType.integer:
            return frozenset(
                {SlashCommandOptionType.integer, SlashCommandOptionType.number}
            )
        return frozenset({self.type})

    def to_dict(self) -> "ApplicationCommandOptionChoicePayload":
        as_dict: ApplicationCommandOptionChoicePayload = {
            "name": self.name,
            "value": self.value,
        }
        if self.name_localizations is not None:
            as_dict["name_localizations"] = self.name_localizations

        return as_dict

    @override
    def __repr__(self) -> str:
        return f"<OptionChoice name={self.name!r} value={self.value!r}>"


@dataclass(kw_only=True)
class OptionMetadata:
    """The option settings a python param has as ``Annotated[type, OptionMetadata(...)]``"""

    name: str | None = None
    description: str | None = None
    choices: "Sequence[OptionChoice[str]] | Sequence[OptionChoice[int]] | Sequence[OptionChoice[float]] | None" = (None)
    channel_types: Sequence[ChannelType] | None = None
    required: bool = True
    default: Any = field(default_factory=lambda: MISSING)
    min_value: int | float | None = None
    max_value: int | float | None = None
    min_length: int | None = None
    max_length: int | None = None
    name_localizations: dict[str, str] | None = None
    description_localizations: dict[str, str] | None = None
    autocomplete: "AutocompleteFunction | None" = None
    file_types: Sequence[FileType | str] | None = None


F = TypeVar(
    "F",
    bound="Callable[Concatenate[ApplicationContext, ...], object] | Callable[Concatenate[Any, ApplicationContext, ...], object]",
)


def _has_option_metadata(annotation: Any) -> bool:
    return get_origin(annotation) is Annotated and any(
        isinstance(m, OptionMetadata) for m in annotation.__metadata__
    )


# We create a subclass dataclass so that we can use it with _takes_arguments_of to make @option accept exactly the arguments
# of OptionMetadata as well additional decorator specific ones
@dataclass(kw_only=True)
class _OptionArguments(OptionMetadata):

    input_type: "OptionInputType | None" = None
    parameter_name: str | None = None


@_takes_arguments_of(_OptionArguments)
def option(*args: Any, **kwargs: Any) -> Callable[[F], F]:
    """A decorator that can be used instead of typehinting :class:`.Option`.

    .. versionadded:: 2.0

    Parameters
    ----------
    name: :class:`str`
        The name of the option, as Discord shows it.
    input_type
        The type of the option. Defaults to the parameter's annotation, or :class:`str` if it does not have one.
    parameter_name: :class:`str`
        The name of the function parameter this option is mapped to, if it is not ``name``.
        This allows you to have a separate UI ``name`` and parameter name.

    The other parameters are those of :class:`OptionMetadata`.
    """
    # We have to do the shenanigans below to keep old behavior.
    # TODO: Remove `@option` compatibility layers in next major version
    if len(args) > 2:
        raise TypeError(
            f"option() takes at most 2 positional arguments but {len(args)} were given"
        )
    if args:
        warn_deprecated(
            "Passing name or input_type to @option as positional arguments",
            "keyword arguments",
            since="2.9",  # TODO: Set correct version, also in other places
            removed="3.0",
        )
        for keyword, value in zip(("name", "input_type"), args):
            if keyword in kwargs:
                raise TypeError(
                    f"option() got multiple values for argument {keyword!r}"
                )
            kwargs[keyword] = value

    if "type" in kwargs:
        warn_deprecated(
            "Passing a type to @option", "input_type", since="2.9", removed="3.0"
        )
        if "input_type" in kwargs:
            raise TypeError("option() got multiple values for argument 'input_type'")
        kwargs["input_type"] = kwargs.pop("type")

    input_type = kwargs.pop("input_type", None)
    parameter_name: str | None = kwargs.pop("parameter_name", None)

    # We ignore unknown arguments for backwards compat
    accepted = {f.name for f in fields(OptionMetadata)}
    metadata = OptionMetadata(**{k: v for k, v in kwargs.items() if k in accepted})

    target = parameter_name or metadata.name
    if target is None:
        raise TypeError("option() needs name or parameter_name")

    def decorator(func: F) -> F:
        if target not in inspect.signature(func).parameters:
            # It would be better to not allow this but we have it for backwards compat
            warn_deprecated(
                "Using @option on a function that does not have the named parameter",
                since="2.9",
                removed="3.0",
            )

        annotation = func.__annotations__.get(target, str)
        if _has_option_metadata(annotation):
            # It would be better to not allow this but we have it for backwards compat
            warn_deprecated(
                "Using @option multiple times on the same parameter",
                since="2.9",
                removed="3.0",
            )
            annotation = get_args(annotation)[0]

        func.__annotations__[target] = Annotated[
            input_type if input_type is not None else annotation, metadata
        ]
        return func

    return decorator
