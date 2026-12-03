from __future__ import annotations

import inspect
import logging
import sys
import types
from collections import OrderedDict
from collections.abc import Awaitable, Callable, Iterable
from enum import Enum, IntEnum
from typing import (
    TYPE_CHECKING,
    Annotated,
    Any,
    Concatenate,
    Literal,
    ParamSpec,
    Self,
    TypeVar,
    TypedDict,
    Union,
    get_args,
    get_origin,
)

if sys.version_info >= (3, 12):
    from typing import TypeAliasType
else:
    from typing_extensions import TypeAliasType

from ..abc import GuildChannel, Mentionable
from ..channel import (
    CategoryChannel,
    DMChannel,
    ForumChannel,
    MediaChannel,
    StageChannel,
    TextChannel,
    Thread,
    VoiceChannel,
)
from ..enums import ChannelType, SlashCommandOptionType
from ..enums import Enum as DiscordEnum
from ..member import Member
from ..message import Attachment
from ..role import Role
from ..user import User
from ..utils import (
    MISSING,
    basic_autocomplete,
    normalise_optional_params,
    resolve_annotation,
    warn_deprecated,
)
from .context import AutocompleteContext

if TYPE_CHECKING:
    from ..cog import Cog
    from ..types.interactions import (
        ApplicationCommandOption as _ApplicationCommandInteractionDataOption,
    )
    from ..types.interactions import (
        _ApplicationCommandInteractionDataOptionBoolean,
        _ApplicationCommandInteractionDataOptionInteger,
        _ApplicationCommandInteractionDataOptionNumber,
        _ApplicationCommandInteractionDataOptionSnowflake,
        _ApplicationCommandInteractionDataOptionString,
        _ApplicationCommandInteractionDataOptionSubcommand,
    )

    _OptionData = (
        _ApplicationCommandInteractionDataOption
        | _ApplicationCommandInteractionDataOptionString
        | _ApplicationCommandInteractionDataOptionInteger
        | _ApplicationCommandInteractionDataOptionSubcommand
        | _ApplicationCommandInteractionDataOptionBoolean
        | _ApplicationCommandInteractionDataOptionSnowflake
        | _ApplicationCommandInteractionDataOptionNumber
    )

PY_310 = sys.version_info >= (3, 10)  # for UnionType
PY_311 = sys.version_info >= (3, 11)  # for StrEnum

if PY_311:
    from enum import StrEnum  # type: ignore
else:

    class StrEnum(str, Enum):
        pass


if TYPE_CHECKING:
    AutocompleteReturnType = (
        Iterable["OptionChoice"] | Iterable[str] | Iterable[int] | Iterable[float]
    )

    AutocompleteParamSpec = ParamSpec("AutocompleteParamSpec")
    _AutocompleteReturnT = TypeVar("_AutocompleteReturnT", bound=AutocompleteReturnType)
    AutocompleteReturn = _AutocompleteReturnT | Awaitable[_AutocompleteReturnT]

    # (ctx) -> AutocompleteReturnT
    AutocompleteOnlyCtx = Callable[
        [AutocompleteContext],  # ctx: AutocompleteContext
        _AutocompleteReturnT,
    ]
    # (self, ctx) -> AutocompleteReturnT
    AutocompleteSelfAndCtx = Callable[
        [Cog, AutocompleteContext],  # self: Cog, ctx: AutocompleteContext
        AutocompleteReturn[_AutocompleteReturnT],
    ]

    # (self, ctx, extra: Any, args: Any) -> AutocompleteReturnT ->
    # functools.partial(^, extra=..., args=...) -> Callable[[Cog, AutocompleteContext], AutocompleteReturnT]
    AutocompleteSelfAndCtxAndArgs = Callable[
        Concatenate[
            Cog, AutocompleteContext, AutocompleteParamSpec
        ],  # self: Cog, ctx: AutocompleteContext, extra and args are passed via functools.partial
        AutocompleteReturn[_AutocompleteReturnT],
    ]

    AutocompleteFunction = (
        AutocompleteSelfAndCtxAndArgs[AutocompleteParamSpec, _AutocompleteReturnT]
        | AutocompleteSelfAndCtx[_AutocompleteReturnT]
        | AutocompleteOnlyCtx[_AutocompleteReturnT]
    )


if TYPE_CHECKING:
    from discord.ext.commands import Converter

    ValidChannelType = (
        TextChannel | VoiceChannel | CategoryChannel | ForumChannel | StageChannel
    )

    ValidOptionType = (
        type[
            str
            | bool
            | int
            | float
            | GuildChannel
            | ValidChannelType
            | Thread
            | Member
            | User
            | Attachment
            | Role
            | Mentionable
            | Literal
            | Converter[Any]
            | Enum
            | StrEnum
            | DiscordEnum
        ]
        | SlashCommandOptionType
        | Converter[Any]
    )

    ValidChoicesType = (
        type[Enum | DiscordEnum | StrEnum]
        | Iterable["OptionChoice"]
        | Iterable[str]
        | Iterable[int]
        | Iterable[float]
    )


class _OptionDict(TypedDict, total=False):
    type: ValidOptionType | SlashCommandOptionType
    parameter_name: str
    description: str | None
    required: bool
    choices: ValidChoicesType
    name_localizations: dict[str, str]
    description_localizations: dict[str, str]
    channel_types: list[ChannelType | ValidChannelType]
    min_value: float | None
    max_value: float | None
    min_length: int | None
    max_length: int | None
    autocomplete: bool


CLS_TO_CHANNEL_TYPE: dict[type[GuildChannel | DMChannel | Thread], ChannelType] = {
    TextChannel: ChannelType.text,
    VoiceChannel: ChannelType.voice,
    StageChannel: ChannelType.stage_voice,
    CategoryChannel: ChannelType.category,
    Thread: ChannelType.public_thread,
    ForumChannel: ChannelType.forum,
    MediaChannel: ChannelType.media,
    DMChannel: ChannelType.private,
}
CHANNEL_TYPE_TO_CLS: dict[ChannelType, type[GuildChannel | DMChannel | Thread]] = {
    v: k for k, v in CLS_TO_CHANNEL_TYPE.items()
}
OPTION_TYPE_TO_SLASH_OPTION_TYPE: dict[ValidOptionType, SlashCommandOptionType] = {
    str: SlashCommandOptionType.string,
    bool: SlashCommandOptionType.boolean,
    int: SlashCommandOptionType.integer,
    float: SlashCommandOptionType.number,
    GuildChannel: SlashCommandOptionType.channel,
    TextChannel: SlashCommandOptionType.channel,
    VoiceChannel: SlashCommandOptionType.channel,
    StageChannel: SlashCommandOptionType.channel,
    CategoryChannel: SlashCommandOptionType.channel,
    ForumChannel: SlashCommandOptionType.channel,
    MediaChannel: SlashCommandOptionType.channel,
    Thread: SlashCommandOptionType.channel,
    Member: SlashCommandOptionType.user,
    User: SlashCommandOptionType.user,
    Attachment: SlashCommandOptionType.attachment,
    Role: SlashCommandOptionType.role,
    Mentionable: SlashCommandOptionType.mentionable,
}
SLASH_OPTION_TYPE_TO_PYTHON_TYPE: dict[SlashCommandOptionType, type[Any]] = {
    SlashCommandOptionType.string: str,
    SlashCommandOptionType.integer: int,
    SlashCommandOptionType.boolean: bool,
    SlashCommandOptionType.user: User,
    SlashCommandOptionType.channel: GuildChannel,
    SlashCommandOptionType.role: Role,
    SlashCommandOptionType.mentionable: Mentionable,
    SlashCommandOptionType.number: float,
    SlashCommandOptionType.attachment: Attachment,
}


_log = logging.getLogger(__name__)


class OptionChoice:
    def __init__(
        self,
        name: str,
        value: str | float | None = None,
        name_localizations: dict[str, str] = MISSING,
    ) -> None:
        self.name: str = name
        self.value: str | int | float = value if value is not None else name
        self.name_localizations: dict[str, str] = name_localizations

        api_type: SlashCommandOptionType
        match self.value:
            case bool():
                raise TypeError(
                    f"Option choice value must be of type str, int, or float, not {type(self.value)}."
                )
            case str():
                api_type = SlashCommandOptionType.string
            case int():
                api_type = SlashCommandOptionType.integer
            case float():
                api_type = SlashCommandOptionType.number
            case _:
                raise TypeError(
                    f"Option choice value must be of type str, int, or float, not {type(self.value)}."
                )

        self._api_type = api_type

    def to_dict(self) -> dict[str, str | int | float | dict[str, str]]:
        base: dict[str, str | int | float | dict[str, str]] = {
            "name": self.name,
            "value": self.value,
        }
        if self.name_localizations:
            base["name_localizations"] = self.name_localizations

        return base


class Option:
    def __init__(
        self,
        parameter_type: ValidOptionType = MISSING,
        /,
        *,
        name: str | None = None,
        parameter_name: str | None = None,
        name_localizations: dict[str, str] | None = None,
        description: str | None = None,
        description_localizations: dict[str, str] | None = None,
        required: bool = True,
        default: Any = MISSING,
        choices: ValidChoicesType | None = None,
        channel_types: list[ChannelType] | None = None,
        min_value: float | None = None,
        max_value: float | None = None,
        min_length: int | None = None,
        max_length: int | None = None,
        autocomplete: AutocompleteFunction | None = None,
    ) -> None:
        self._has_explicit_type: bool = parameter_type is not MISSING
        resolved_param_type: ValidOptionType = (
            str if parameter_type is MISSING else parameter_type
        )

        self.name: str | None = (
            str(name) if name is not None and name is not MISSING else None
        )
        raw_param_name = None if parameter_name is MISSING else parameter_name
        self._parameter_name: str | None = raw_param_name or self.name

        raw_description = None if description is MISSING else description
        self._has_explicit_description: bool = raw_description is not None
        self.description: str | None = raw_description

        self._parameter_type: ValidOptionType = resolved_param_type
        self._api_type: SlashCommandOptionType | None = None
        self.converter: Converter[Any] | None = None

        self._has_explicit_default: bool = default is not MISSING
        self.required: bool = required if default is MISSING else False
        self.default: Any = None if default is MISSING else default

        self.name_localizations: dict[str, str] = (
            {}
            if name_localizations is MISSING or name_localizations is None
            else name_localizations
        )
        self.description_localizations: dict[str, str] = (
            {}
            if description_localizations is MISSING or description_localizations is None
            else description_localizations
        )
        self.channel_types: list[ChannelType] = (
            []
            if channel_types is MISSING or channel_types is None
            else list(channel_types)
        )
        self.min_value: int | float | None = min_value
        self.max_value: int | float | None = max_value
        self.min_length: int | None = min_length
        self.max_length: int | None = max_length

        self._autocomplete: AutocompleteFunction | None = None
        self._autocomplete_is_instance_method: bool = False
        self.autocomplete = autocomplete

        self.choices: list[OptionChoice] = []
        self._handle_type(validate_bounds=self._has_explicit_type)

        raw_choices = None if choices is MISSING else choices
        if raw_choices:
            self.choices = self._handle_choices(raw_choices)

        if self.description is None:
            self.description = "No description provided"

    def to_dict(self) -> _OptionData:
        if not self._api_type:
            raise ValueError("Option type has not been set.")

        base: dict[str, Any] = {
            "type": self._api_type.value,
            "name": self.name if self.name is not None else self._parameter_name,
            "description": self.description,
            "required": self.required,
        }
        if self.choices:
            base["choices"] = [choice.to_dict() for choice in self.choices]
        if self.name_localizations:
            base["name_localizations"] = self.name_localizations
        if self.description_localizations:
            base["description_localizations"] = self.description_localizations
        if self.channel_types:
            base["channel_types"] = [ct.value for ct in self.channel_types]
        if self.min_value is not None:
            base["min_value"] = self.min_value
        if self.max_value is not None:
            base["max_value"] = self.max_value
        if self.min_length is not None:
            base["min_length"] = self.min_length
        if self.max_length is not None:
            base["max_length"] = self.max_length
        if self.autocomplete is not None:
            base["autocomplete"] = True

        return base  # type: ignore

    @classmethod
    def from_dict(cls, data: _OptionData, *, validate: bool = False) -> Self:
        option = cls.__new__(cls)

        option.name = data["name"]
        option._parameter_name = data["name"]
        option.description = data.get("description")
        option._has_explicit_description = option.description is not None
        api_type = SlashCommandOptionType(data["type"])
        option._parameter_type = SLASH_OPTION_TYPE_TO_PYTHON_TYPE.get(api_type, str)
        option._has_explicit_type = True
        option._api_type = api_type
        option.converter = None
        option.required = data.get("required", False)
        option.default = None
        option._has_explicit_default = False
        option.name_localizations = data.get("name_localizations", {}) or {}
        option.description_localizations = (
            data.get("description_localizations", {}) or {}
        )
        option.channel_types = [ChannelType(ct) for ct in data.get("channel_types", [])]
        option.min_value = data.get("min_value")
        option.max_value = data.get("max_value")
        option.min_length = data.get("min_length")
        option.max_length = data.get("max_length")
        option._autocomplete = None
        option._autocomplete_is_instance_method = False
        option.choices = [
            OptionChoice(
                name=choice["name"],
                value=choice["value"],
                name_localizations=choice.get("name_localizations", {}) or {},
            )
            for choice in data.get("choices", [])
        ]

        if validate:
            if option.min_value is not None or option.max_value is not None:
                option._validate_length_types(value=True)

            if option.min_length is not None or option.max_length is not None:
                option._validate_length_types(length=True)

            option._handle_type()

        return option

    @property
    def autocomplete(self) -> AutocompleteFunction | None:
        """
        The autocomplete handler for the option. Accepts a callable (sync or async) with
        the following signatures:

        - ``(ctx: :class:`AutocompleteContext`)``
        - ``(self, ctx: :class:`AutocompleteContext`)``
        - ``(self, ctx: :class:`AutocompleteContext`, extra: Any, args: Any)``
            - You must use ``functools.partial`` to pass the extra and args parameters, e.g. ``partial(func, extra=..., args=...)``

        All callables must return one of the following return types, or an awaitable that resolves to one of the valid return types:

        - Iterable[:class:`OptionChoice`]
        - Iterable[:class:`str`]
        - Iterable[:class:`int`]
        - Iterable[:class:`float`]

        Returns
        -------
        Optional[AutocompleteFunction]
            Your autocomplete handler, or ``None`` if no autocomplete handler is set.

        .. versionchanged:: 2.7

        .. note::
            Does not validate the input value against the autocomplete results.
        """
        return self._autocomplete

    @autocomplete.setter
    def autocomplete(self, value: AutocompleteFunction | None) -> None:
        self._autocomplete = value
        # this is done here so it does not have to be computed every time the autocomplete is invoked
        if self._autocomplete is not None:
            self._autocomplete_is_instance_method = (
                sum(
                    1
                    for param in inspect.signature(
                        self._autocomplete
                    ).parameters.values()
                    if param.default == param.empty
                    and param.kind not in (param.VAR_POSITIONAL, param.VAR_KEYWORD)
                )
                == 2
            )

    def _copy_from(self, other: Option) -> Option:
        if other.name is not None:
            self.name = other.name
        if other._parameter_name is not None:
            self._parameter_name = other._parameter_name
        if other._has_explicit_description:
            self.description = other.description
            self._has_explicit_description = True
        if other._has_explicit_type:
            self._parameter_type = other._parameter_type
            self._has_explicit_type = True
            self._api_type = other._api_type
        if other.converter is not None:
            self.converter = other.converter
        if other._has_explicit_default:
            self.default = other.default
            self.required = False
            self._has_explicit_default = True
        elif not other.required:
            self.required = False
        if other.name_localizations:
            self.name_localizations = dict(other.name_localizations)
        if other.description_localizations:
            self.description_localizations = dict(other.description_localizations)
        if other.channel_types:
            self.channel_types = list(other.channel_types)
        if other.min_value is not None:
            self.min_value = other.min_value
        if other.max_value is not None:
            self.max_value = other.max_value
        if other.min_length is not None:
            self.min_length = other.min_length
        if other.max_length is not None:
            self.max_length = other.max_length
        if other.autocomplete is not None:
            self.autocomplete = other.autocomplete
        if other.choices:
            self.choices = list(other.choices)
        return self

    def _validate_length_types(self, value: bool = False, length: bool = False) -> None:
        if value:
            if self._api_type not in (
                SlashCommandOptionType.integer,
                SlashCommandOptionType.number,
            ):
                raise ValueError(
                    f"min_value and max_value are only applicable for int and float parameter types, not {self._parameter_type}."
                )

            minmax_types = (
                (int,)
                if self._api_type is SlashCommandOptionType.integer
                else (int, float)
            )
            if self.min_value is not None and (
                isinstance(self.min_value, bool)
                or not isinstance(self.min_value, minmax_types)
            ):
                raise TypeError(
                    f"Expected {minmax_types} for min_value, got {type(self.min_value).__name__!r}"
                )
            if self.max_value is not None and (
                isinstance(self.max_value, bool)
                or not isinstance(self.max_value, minmax_types)
            ):
                raise TypeError(
                    f"Expected {minmax_types} for max_value, got {type(self.max_value).__name__!r}"
                )

        if length:
            if self._api_type is not SlashCommandOptionType.string:
                raise ValueError(
                    f"min_length and max_length are only applicable for string option types, not {self._api_type}."
                )

            if self.min_length is not None:
                if isinstance(self.min_length, bool) or not isinstance(
                    self.min_length, int
                ):
                    raise TypeError(
                        f"Expected int for min_length, got {type(self.min_length).__name__!r}"
                    )
                if self.min_length < 0 or self.min_length > 6000:
                    raise ValueError(
                        "min_length must be between 0 and 6000 (inclusive)."
                    )

            if self.max_length is not None:
                if isinstance(self.max_length, bool) or not isinstance(
                    self.max_length, int
                ):
                    raise TypeError(
                        f"Expected int for max_length, got {type(self.max_length).__name__!r}"
                    )
                if self.max_length < 1 or self.max_length > 6000:
                    raise ValueError(
                        "max_length must be between 1 and 6000 (inclusive)."
                    )

    def _handle_type(
        self,
        parameter_type: ValidOptionType | None = None,
        *,
        validate_bounds: bool = True,
    ) -> None:
        parameter_type = parameter_type or self._parameter_type

        if isinstance(parameter_type, TypeAliasType):
            parameter_type = parameter_type.__value__
            self._parameter_type = parameter_type

        if parameter_type is None or parameter_type is type(None):
            raise TypeError("Option type cannot be NoneType.")

        if self.channel_types and not (
            get_origin(parameter_type) in (Union, types.UnionType)
            or parameter_type in CLS_TO_CHANNEL_TYPE
        ):
            self._api_type = SlashCommandOptionType.channel
            if validate_bounds:
                self._validate_bounds()
            return

        if isinstance(parameter_type, SlashCommandOptionType):
            self._api_type = parameter_type
            if validate_bounds:
                self._validate_bounds()
            return

        origin = get_origin(parameter_type)
        args = get_args(parameter_type)
        if origin is Annotated:
            origin: Annotated

            _parameter_type: type = args[0]
            option_or_description = origin.__metadata__[1]

            if isinstance(option_or_description, Option):
                self._copy_from(option_or_description)
            elif isinstance(option_or_description, str):
                self.description = option_or_description
            else:
                raise TypeError(
                    f"Invalid usage of Annotated for option type: {parameter_type}. "
                    f"The second argument of Annotated must be an Option instance. "
                    f"`Annotated[<type>, Option(...)]`."
                )

            self._parameter_type = _parameter_type
            self._handle_type(_parameter_type, validate_bounds=validate_bounds)
            return

        if origin in (Union, types.UnionType):
            non_none_args = tuple(a for a in args if a is not type(None))
            if not non_none_args:
                raise TypeError("Option type cannot be only NoneType.")
            if len(non_none_args) == 1:
                self._parameter_type = non_none_args[0]
                self._handle_type(non_none_args[0], validate_bounds=validate_bounds)
                return

            if all(
                isinstance(c, type) and (c in CLS_TO_CHANNEL_TYPE or c is GuildChannel)
                for c in non_none_args
            ):
                self._api_type = SlashCommandOptionType.channel
                if not self.channel_types:
                    self.channel_types = [
                        CLS_TO_CHANNEL_TYPE[c]
                        for c in non_none_args
                        if c in CLS_TO_CHANNEL_TYPE
                    ]
                if validate_bounds:
                    self._validate_bounds()
                return

            if all(
                isinstance(c, type) and issubclass(c, (Member, User))
                for c in non_none_args
            ):
                self._api_type = SlashCommandOptionType.user
                if validate_bounds:
                    self._validate_bounds()
                return

            if all(
                isinstance(c, type) and issubclass(c, (Member, User, Role))
                for c in non_none_args
            ):
                self._api_type = SlashCommandOptionType.mentionable
                if validate_bounds:
                    self._validate_bounds()
                return

            raise TypeError(f"Invalid usage of Union for option type: {parameter_type}")

        if origin is Literal:
            literal_args = args
            if not literal_args or any(isinstance(a, bool) for a in literal_args):
                raise TypeError(
                    f"Unsupported literal choice types in annotation: {literal_args}. "
                    f"All literal choices must be of the same type and must be str, int, or float."
                )
            if all(isinstance(arg, str) for arg in literal_args):
                self._api_type = SlashCommandOptionType.string
            elif all(isinstance(arg, int) for arg in literal_args):
                self._api_type = SlashCommandOptionType.integer
            elif all(isinstance(arg, float) for arg in literal_args):
                self._api_type = SlashCommandOptionType.number
            else:
                raise TypeError(
                    f"Unsupported literal choice types in annotation: {literal_args}. "
                    f"All literal choices must be of the same type and must be str, int, or float."
                )

            self.choices = self._handle_choices(literal_args)
            if validate_bounds:
                self._validate_bounds()
            return

        from discord.ext.commands.converter import CONVERTER_MAPPING, Converter

        if parameter_type in OPTION_TYPE_TO_SLASH_OPTION_TYPE:
            self._api_type = OPTION_TYPE_TO_SLASH_OPTION_TYPE[parameter_type]  # type: ignore
            if (
                self._api_type is SlashCommandOptionType.channel
                and parameter_type in CLS_TO_CHANNEL_TYPE
                and not self.channel_types
            ):
                self.channel_types = [CLS_TO_CHANNEL_TYPE[parameter_type]]  # type: ignore
        elif inspect.isclass(parameter_type):
            if issubclass(parameter_type, (Enum, StrEnum, DiscordEnum)):  # type: ignore
                self.choices = self._parse_choices_from_enum(parameter_type)
            elif issubclass(parameter_type, Converter):  # type: ignore
                self.converter = parameter_type()  # type: ignore
                self._api_type = SlashCommandOptionType.string
            elif parameter_type in CONVERTER_MAPPING:
                converter_cls = CONVERTER_MAPPING[parameter_type]  # type: ignore
                self.converter = converter_cls()  # type: ignore
                self._api_type = SlashCommandOptionType.string
            else:
                raise TypeError(
                    f"Invalid class {parameter_type} used as an input type for an Option"
                )
        elif isinstance(parameter_type, Converter):  # pyright: ignore[reportUnnecessaryIsInstance]
            self.converter = parameter_type
            self._api_type = SlashCommandOptionType.string
        else:
            raise TypeError(
                f"Invalid type {parameter_type!r} used as an input type for an Option"
            )

        if validate_bounds:
            self._validate_bounds()

    def _validate_bounds(self) -> None:
        if self.min_length is not None or self.max_length is not None:
            self._validate_length_types(length=True)

        if self.min_value is not None or self.max_value is not None:
            self._validate_length_types(value=True)

    def _handle_choices(self, choices: ValidChoicesType | None) -> list[OptionChoice]:
        if not choices:
            return []

        final_choices: list[OptionChoice] = []

        if isinstance(choices, type) and (
            issubclass(choices, (Enum, StrEnum, DiscordEnum))
        ):  # pyright: ignore[reportUnnecessaryIsInstance]
            return self._parse_choices_from_enum(choices)

        if isinstance(choices, Iterable):  # pyright: ignore[reportUnnecessaryIsInstance]
            for choice in choices:
                if isinstance(choice, OptionChoice):
                    final_choices.append(choice)
                elif not isinstance(choice, bool) and isinstance(
                    choice, (str, int, float)
                ):  # pyright: ignore[reportUnnecessaryIsInstance]
                    final_choices.append(OptionChoice(name=str(choice), value=choice))
                else:
                    raise TypeError(
                        f"Invalid choice type: {type(choice)}. Choices must be OptionChoice instances or str/int/float."
                    )
        else:
            raise TypeError(
                f"Invalid choices type: {type(choices)}. Choices must be an iterable of OptionChoice or str/int/float, or an Enum class."
            )

        if len(final_choices) > 25 and self.autocomplete is None:
            self.autocomplete = basic_autocomplete(final_choices)
            _log.info(
                "Option '%s' has more than 25 choices, so choices were cleared and basic autocomplete was set up automatically.",
                self.name,
            )
            return []

        return final_choices

    def _parse_choices_from_enum(self, enum_cls: type[Enum]) -> list[OptionChoice]:
        if not self._has_explicit_description and enum_cls.__doc__ is not None:
            description = inspect.cleandoc(enum_cls.__doc__)
            if len(description) > 100:
                description = description[:97] + "..."
                _log.warning(
                    "Option %s's description was truncated due to Enum %s's docstring exceeding 100 characters.",
                    self.name,
                    enum_cls,
                )

            self.description = description

        raw_choices = [
            OptionChoice(name=member.name, value=member.value) for member in enum_cls
        ]

        if issubclass(enum_cls, IntEnum):
            self._api_type = SlashCommandOptionType.integer
        elif StrEnum and issubclass(enum_cls, StrEnum):
            self._api_type = SlashCommandOptionType.string
        else:
            values = [c.value for c in raw_choices]
            if values and all(isinstance(v, str) for v in values):
                self._api_type = SlashCommandOptionType.string
            elif values and all(
                isinstance(v, int) and not isinstance(v, bool) for v in values
            ):
                self._api_type = SlashCommandOptionType.integer
            elif values and all(isinstance(v, float) for v in values):
                self._api_type = SlashCommandOptionType.number
            else:
                raw_choices = [
                    OptionChoice(name=member.name, value=str(member.value))
                    for member in enum_cls
                ]
                self._api_type = SlashCommandOptionType.string

        if len(raw_choices) > 25:
            for c in raw_choices:
                c.value = str(c.value)
            self._api_type = SlashCommandOptionType.string

        return self._handle_choices(raw_choices)


ValidThreadType = Literal[
    "public",
    "private",
    "news",
    ChannelType.news_thread,
    ChannelType.private_thread,
    ChannelType.public_thread,
]


class ThreadOption(Option):
    """Represents a class that can be passed as the ``input_type`` for an :class:`Option` class.

    .. versionadded:: 2.0

    Parameters
    ----------
    thread_type: Literal["public", "private", "news", :attr:`ChannelType.news_thread`, :attr:`ChannelType.private_thread`, :attr:`ChannelType.public_thread`]
        The thread type to expect for this options input.
    """

    def __init__(self, *thread_types: ValidThreadType) -> None:
        type_map = {
            "public": ChannelType.public_thread,
            "private": ChannelType.private_thread,
            "news": ChannelType.news_thread,
        }
        channel_types = [
            type_map.get(thread_type, thread_type)  # type: ignore
            for thread_type in thread_types
        ]

        friendly_channel_types = ", ".join(
            f"discord.ChannelType.{t.name}" for t in channel_types
        )
        warn_deprecated(
            name="ThreadOption",
            instead=f"Option with the appropriate channel_types instead (channel_types=[{friendly_channel_types}]).",
            since="2.9",
        )
        super().__init__(Thread, channel_types=channel_types)


def _get_parameters(
    func: Callable[..., Any], *, cog: type[Cog] | None = None
) -> OrderedDict[str, inspect.Parameter]:
    from ..errors import ClientException

    signature = inspect.signature(
        func, globals=func.__globals__, locals=func.__globals__
    )
    parameters = OrderedDict(signature.parameters)

    required_params = ("self", "context") if cog else ("context",)
    for p in required_params:
        try:
            parameters.popitem(last=False)
        except KeyError:
            raise ClientException(
                f'Callback for {func.__name__} command is missing "{p}" parameter.'
            )

    return parameters


def _get_options(  # pyright: ignore[reportUnusedFunction]
    func: Callable[..., Any], *, cog: type[Cog] | None = None
) -> dict[str, Option]:
    parameters = _get_parameters(func, cog=cog)

    res: dict[str, Option] = {}

    existing_options: dict[str, Option] = getattr(func, "__options__", {}).copy()

    for param_name, param in parameters.items():
        existing = existing_options.pop(param_name, None)
        option = Option(
            name=param_name,
            parameter_name=param_name,
        )
        option._has_explicit_type = False
        option._has_explicit_description = False
        option.description = None

        annotation = param.annotation
        if annotation is not param.empty:
            if isinstance(annotation, str):
                try:
                    annotation = resolve_annotation(
                        annotation, func.__globals__, func.__globals__, {}
                    )
                except NameError:
                    raise TypeError(
                        f"Error resolving type for parameter '{param_name}' of function '{func.__name__}'."
                        " Make sure all types are available at runtime. E,g. no `from __future__ import annotations` "
                        "or if using it, all types must be resolvable from the function's global namespace."
                    )

            if isinstance(annotation, Option):
                option._copy_from(annotation)
                if option.name is None:
                    option.name = param_name
                option._parameter_name = param_name
            else:
                if annotation is None:
                    annotation = str
                option._parameter_type = annotation
                option._has_explicit_type = True

        if existing:
            option._copy_from(existing)
            if option.name is None:
                option.name = param_name
            option._parameter_name = param_name

        if param.default is not param.empty:
            if isinstance(param.default, Option):
                option._copy_from(param.default)
                if option.name is None:
                    option.name = param_name
                option._parameter_name = param_name
            elif isinstance(param.default, type) and issubclass(
                param.default, (Enum, DiscordEnum)
            ):
                option._parameter_type = param.default
                option._has_explicit_type = True
            elif not option._has_explicit_default:
                option.default = param.default
                option.required = False

        try:
            option._handle_type()
        except Exception as e:
            raise TypeError(
                f"Error processing parameter '{param_name}' of function '{func.__name__}': {e}"
            ) from e

        if option.description is None:
            option.description = "No description provided"

        res[param_name] = option

    if existing_options:
        for param_name in existing_options:  # noqa: PLC0206
            raise ValueError(
                f"Option '{existing_options[param_name].name}' specified for parameter "
                f"'{param_name}' in function '{func.__name__}' was not found in the function. "
            )

    return res


def _validate_existing_options(
    func: Callable[..., Any],
    options: dict[str, Option],
    validate_names: Callable[[Option], None],
    validate_descriptions: Callable[[Option], None],
    cog: type[Cog] | None = None,
) -> dict[str, Option]:
    parameters = list(_get_parameters(func, cog=cog).items())
    _options = list(options.values())

    for option in _options:
        validate_names(option)
        validate_descriptions(option)
        try:
            name, param = next(iter(parameters))
        except StopIteration:
            raise ValueError(
                f"Too many options specified. Parameter '{option._parameter_name}' does not exist in function '{func.__name__}'."
            )

        option._handle_type(param.annotation)
        option._parameter_name = name

    for name, param in parameters:
        if name not in options:
            options[name] = Option(
                param.annotation if param.annotation is not param.empty else str,
                name=name,
                description=inspect.cleandoc(param.__doc__) if param.__doc__ else None,
            )

    return options


CallableT = TypeVar("CallableT", bound=Callable[..., Any])


def option(
    name: str,
    input_type: ValidOptionType = MISSING,  # can't be positional-only because bwrds-compat
    *,
    parameter_name: str = MISSING,
    default: Any = MISSING,
    name_localizations: dict[str, str] = MISSING,
    description: str | None = MISSING,
    description_localizations: dict[str, str] = MISSING,
    required: bool = True,
    choices: ValidChoicesType = MISSING,
    channel_types: list[ChannelType] = MISSING,
    min_value: float | None = None,
    max_value: float | None = None,
    min_length: int | None = None,
    max_length: int | None = None,
    autocomplete: AutocompleteFunction | None = None,
) -> Callable[[CallableT], CallableT]:
    """Decorator to specify metadata for a command option.

    You may use multiple instances of this decorator to
    specify metadata for multiple parameters in the same command.

    Parameters
    ----------
    name: :class:`str`
        The name of the option as it will appear in Discord. This is required.
    input_type: ValidOptionType
        The type of the option. This can be inferred from type annotations, but may be specified
        here for convenience. Defaults to :class:`str` if not specified or inferred.
    parameter_name: :class:`str`
        The name of the parameter this option corresponds to. If not specified, it will be assumed
        to be the same as the ``name``. This is only necessary to specify if the parameter name
        is different from the specified ``name``.
    name_localizations: dict[:class:`str`, :class:`str`]
        A mapping of locale codes to localized option names.
    description: :class:`str` | :obj:`None`
        The description of the option as it will appear in Discord. If not specified, it will be
        inferred from the parameter's docstring if available. Otherwise, it will default to "No description provided".
    description_localizations: dict[:class:`str`, :class:`str`]
        A mapping of locale codes to localized option descriptions.
    required: :class:`bool`
        Whether the option is required. Defaults to ``True``. If a default value is provided,
        this will be set to ``False``.
    default: :class:`str` | :class:`int` | :class:`float` | :obj:`None`
        The default value for the option. If provided, the option will not be required.
    choices: Iterable[:class:`OptionChoice`] | Iterable[:class:`str`] | Iterable[:class:`float`] | type[Enum] | type[DiscordEnum]
        A list of choices for the option. Each choice can be an instance of :class:`OptionChoice`
        or a raw value (str, int, or float). If an Enum class is provided, choices will be generated
        from the Enum members. If more than 25 choices are provided, they will be cleared and basic
        autocomplete will be set up automatically.
    channel_types: list[:class:`ChannelType`]
        A list of channel types to limit a channel option to. Only applicable if the option type is a
        channel or a union of channel types.
    min_value: :class:`float` | :obj:`None`
        The minimum value for the option. Only applicable for :class:`int` and :class:`float` option types.
    max_value: :class:`float` | :obj:`None`
        The maximum value for the option. Only applicable for :class:`int` and :class:`float` option types.
    min_length: :class:`int` | :obj:`None`
        The minimum length for the option. Only applicable for :class:`str` option types.
    max_length: :class:`int` | :obj:`None`
        The maximum length for the option. Only applicable for :class:`str` option types.
    autocomplete: AutocompleteFunction | :obj:`None`
        An autocomplete handler for the option. Accepts a callable (sync or async)
        that takes a single required argument of :class:`AutocompleteContext` or two arguments
        of :class:`discord.Cog` (being the command's cog) and :class:`AutocompleteContext`.
        The callable must return an iterable of :class:`str` or :class:`OptionChoice`. Alternatively,
        :func:`discord.utils.basic_autocomplete` may be used in place of the callable.
    """

    def inner(func: CallableT) -> CallableT:
        opt = Option(
            input_type,
            name=name,
            parameter_name=parameter_name,
            name_localizations=name_localizations,
            description=description,
            description_localizations=description_localizations,
            required=required,
            default=default,
            choices=choices,
            channel_types=channel_types,
            min_value=min_value,
            max_value=max_value,
            min_length=min_length,
            max_length=max_length,
            autocomplete=autocomplete,
        )
        final_name: str = parameter_name or name
        try:
            func.__options__[final_name] = opt  # type: ignore
        except AttributeError:
            func.__options__ = {final_name: opt}  # type: ignore

        return func

    return inner


def options(**options: Option | _OptionDict) -> Callable[[CallableT], CallableT]:
    """Decorator to specify multiple options for a command at once.

    You may not use both this decorator and the :func:`option` decorator
    to specify metadata for the same parameter. This will raise a
    :exc:`ValueError`.

    Parameters
    ----------
    **options: dict[:class:`str`, :class:`Option` | :class:`OptionAsDict`]
        Keyword arguments where the key is the parameter name and
        the value is an instance of :class:`Option` or :class:`dict` following
        the :class:`OptionAsDict` structure, containing the option metadata for that parameter.

    Example
    -------

    .. code-block:: python3

        @commands.slash_command(name="opt_multiple")
        @options(
            target=discord.Option(description="The target member or user",),
            ephemeral=discord.Option(description="Whether the option should be ephemeral"),
        )
        async def opt_multiple(
            self,
            ctx: discord.ApplicationContext,
            target: Union[discord.Member, discord.User],
            ephemeral: bool = False,
        ) -> None:
             await ctx.respond(f"target={target.mention}")
    """

    def inner(func: CallableT) -> CallableT:
        parsed_options: dict[str, Option] = {}
        for name, opt in options.items():
            if isinstance(opt, dict):
                opt_copy = opt.copy()
                opt_type = opt_copy.pop("type", MISSING)
                parsed_options[name] = Option(opt_type, **opt_copy)  # type: ignore
            elif isinstance(opt, Option):  # pyright: ignore[reportUnnecessaryIsInstance]
                parsed_options[name] = opt
            else:
                raise TypeError(
                    f"Option for parameter {name!r} must be an instance of Option or a dict."
                )

        existing_options: dict[str, Option] = getattr(func, "__options__", {}).copy()
        if not existing_options:
            existing_options = parsed_options
        else:
            for name, opt in parsed_options.items():
                if name in existing_options:
                    raise ValueError(
                        f"Duplicate option metadata for parameter '{name}' in function '{func.__name__}'. "
                        "Please don't use both @option and @options to specify metadata for the same parameter."
                    )
                existing_options[name] = opt

        func.__options__ = existing_options  # type: ignore
        return func

    return inner
