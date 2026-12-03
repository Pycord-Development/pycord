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

import enum
import functools
import sys
from typing import Any, Optional, Union

import pytest

if sys.version_info >= (3, 12):
    from typing import TypeAliasType
else:
    from typing_extensions import TypeAliasType

import discord
from discord import (
    Attachment,
    CategoryChannel,
    ChannelType,
    DMChannel,
    ForumChannel,
    MediaChannel,
    Member,
    Option,
    OptionChoice,
    Role,
    SlashCommandOptionType,
    StageChannel,
    TextChannel,
    Thread,
    ThreadOption,
    User,
    VoiceChannel,
)
from discord.abc import GuildChannel, Mentionable
from discord.ext import commands
from discord.utils import MISSING, basic_autocomplete


class _DummyConverter(commands.Converter[str]):
    async def convert(self, ctx: Any, argument: str) -> str:
        return argument.upper()


class _ColorStrEnum(enum.Enum):
    """Pick a color."""

    RED = "red"
    GREEN = "green"
    BLUE = "blue"


class _NumberIntEnum(enum.IntEnum):
    ONE = 1
    TWO = 2
    THREE = 3


class _FloatEnum(enum.Enum):
    HALF = 0.5
    ONE_HALF = 1.5


class _MixedEnum(enum.Enum):
    STR_VAL = "a"
    INT_VAL = 1


class _DiscordEnum(discord.Enum):
    ALPHA = "alpha"
    BETA = "beta"


class _LongDocEnum(enum.Enum):
    """This docstring is intentionally much longer than one hundred characters so that it must be truncated with an ellipsis."""

    A = "a"


_LargeEnum = enum.Enum("_LargeEnum", {f"ITEM_{i}": f"val_{i}" for i in range(30)})


# ---------------------------------------------------------------------------
# OptionChoice
# ---------------------------------------------------------------------------


class TestOptionChoice:
    def test_name_only_defaults_value_to_name(self):
        choice = OptionChoice("Alpha")
        assert choice.name == "Alpha"
        assert choice.value == "Alpha"
        assert choice.to_dict() == {"name": "Alpha", "value": "Alpha"}

    @pytest.mark.parametrize("value", ["foo", 42, 3.14, 0, ""])
    def test_explicit_value_types(self, value: str | int | float):
        choice = OptionChoice("Label", value)
        assert choice.name == "Label"
        assert choice.value == value
        assert choice.to_dict() == {"name": "Label", "value": value}

    def test_name_localizations_included_when_provided(self):
        locs = {"fr": "Bonjour", "de": "Hallo"}
        choice = OptionChoice("Hello", "hello", name_localizations=locs)
        assert choice.name_localizations == locs
        assert choice.to_dict() == {
            "name": "Hello",
            "value": "hello",
            "name_localizations": locs,
        }

    def test_name_localizations_omitted_when_missing(self):
        choice = OptionChoice("Hello", "hello")
        assert "name_localizations" not in choice.to_dict()


# ---------------------------------------------------------------------------
# SlashCommandOptionType.from_datatype
# ---------------------------------------------------------------------------


class TestFromDatatype:
    @pytest.mark.parametrize(
        ("datatype", "expected"),
        [
            (str, SlashCommandOptionType.string),
            (bool, SlashCommandOptionType.boolean),
            (int, SlashCommandOptionType.integer),
            (float, SlashCommandOptionType.number),
            (Member, SlashCommandOptionType.user),
            (User, SlashCommandOptionType.user),
            (Role, SlashCommandOptionType.role),
            (Attachment, SlashCommandOptionType.attachment),
            (Mentionable, SlashCommandOptionType.mentionable),
            (GuildChannel, SlashCommandOptionType.channel),
            (TextChannel, SlashCommandOptionType.channel),
            (VoiceChannel, SlashCommandOptionType.channel),
            (StageChannel, SlashCommandOptionType.channel),
            (CategoryChannel, SlashCommandOptionType.channel),
            (Thread, SlashCommandOptionType.channel),
            (ForumChannel, SlashCommandOptionType.channel),
            (MediaChannel, SlashCommandOptionType.channel),
        ],
    )
    def test_single_types(self, datatype: Any, expected: SlashCommandOptionType):
        assert SlashCommandOptionType.from_datatype(datatype) is expected

    @pytest.mark.parametrize(
        ("union_type", "expected"),
        [
            (Union[TextChannel, VoiceChannel], SlashCommandOptionType.channel),
            (TextChannel | StageChannel, SlashCommandOptionType.channel),
            (Union[Member, User], SlashCommandOptionType.user),
            (Member | User, SlashCommandOptionType.user),
            (Union[Member, Role], SlashCommandOptionType.mentionable),
            (User | Role, SlashCommandOptionType.mentionable),
            (Member | User | Role, SlashCommandOptionType.mentionable),
        ],
    )
    def test_union_types(self, union_type: Any, expected: SlashCommandOptionType):
        assert SlashCommandOptionType.from_datatype(union_type) is expected

    @pytest.mark.parametrize("bad_union", [Union[str, int], str | bool, TextChannel | Role])
    def test_invalid_union_raises(self, bad_union: Any):
        with pytest.raises(TypeError):
            SlashCommandOptionType.from_datatype(bad_union)

    def test_invalid_class_raises(self):
        with pytest.raises(TypeError):
            SlashCommandOptionType.from_datatype(dict)


# ---------------------------------------------------------------------------
# Option construction & type resolution
# ---------------------------------------------------------------------------


class TestOptionTypes:
    def test_default_option(self):
        opt = Option()
        assert opt.to_dict()["type"] == SlashCommandOptionType.string.value
        assert opt.description == "No description provided"
        assert opt.required is True
        assert opt.default is None
        assert opt.choices == []
        assert opt.channel_types == []
        assert opt.autocomplete is None

    @pytest.mark.parametrize(
        ("input_type", "expected"),
        [
            (str, SlashCommandOptionType.string),
            (int, SlashCommandOptionType.integer),
            (float, SlashCommandOptionType.number),
            (bool, SlashCommandOptionType.boolean),
            (Member, SlashCommandOptionType.user),
            (User, SlashCommandOptionType.user),
            (Role, SlashCommandOptionType.role),
            (Attachment, SlashCommandOptionType.attachment),
            (Mentionable, SlashCommandOptionType.mentionable),
            (GuildChannel, SlashCommandOptionType.channel),
            (SlashCommandOptionType.string, SlashCommandOptionType.string),
            (SlashCommandOptionType.integer, SlashCommandOptionType.integer),
            (SlashCommandOptionType.mentionable, SlashCommandOptionType.mentionable),
        ],
    )
    def test_basic_input_types(self, input_type: Any, expected: SlashCommandOptionType):
        opt = Option(input_type)
        assert opt.to_dict()["type"] == expected.value

    @pytest.mark.parametrize(
        ("channel_cls", "expected_channel_type"),
        [
            (TextChannel, ChannelType.text),
            (VoiceChannel, ChannelType.voice),
            (StageChannel, ChannelType.stage_voice),
            (CategoryChannel, ChannelType.category),
            (Thread, ChannelType.public_thread),
            (ForumChannel, ChannelType.forum),
            (MediaChannel, ChannelType.media),
            (DMChannel, ChannelType.private),
        ],
    )
    def test_single_channel_sets_channel_types(
        self, channel_cls: type, expected_channel_type: ChannelType
    ):
        opt = Option(channel_cls)
        assert opt.to_dict()["type"] == SlashCommandOptionType.channel.value
        assert opt.channel_types == [expected_channel_type]

    def test_guild_channel_has_empty_channel_types(self):
        opt = Option(GuildChannel)
        assert opt.to_dict()["type"] == SlashCommandOptionType.channel.value
        assert opt.channel_types == []

    def test_union_channels_sets_combined_channel_types(self):
        opt = Option(TextChannel | VoiceChannel)
        assert opt.to_dict()["type"] == SlashCommandOptionType.channel.value
        assert opt.channel_types == [ChannelType.text, ChannelType.voice]

    def test_explicit_channel_types_overrides_input_type(self):
        opt = Option(str, channel_types=[ChannelType.text, ChannelType.news])
        assert opt.to_dict()["type"] == SlashCommandOptionType.channel.value
        assert opt.channel_types == [ChannelType.text, ChannelType.news]

    @pytest.mark.parametrize(
        ("union_type", "expected"),
        [
            (Optional[str], SlashCommandOptionType.string),
            (int | None, SlashCommandOptionType.integer),
            (Member | User, SlashCommandOptionType.user),
            (Member | Role, SlashCommandOptionType.mentionable),
            (Member | Role | None, SlashCommandOptionType.mentionable),
        ],
    )
    def test_optional_and_union_types(self, union_type: Any, expected: SlashCommandOptionType):
        opt = Option(union_type)
        assert opt.to_dict()["type"] == expected.value

    @pytest.mark.parametrize("bad_type", [None, type(None)])
    def test_none_type_raises(self, bad_type: Any):
        with pytest.raises(TypeError):
            Option(bad_type)

    def test_type_alias_type(self):
        MyIntAlias = TypeAliasType("MyIntAlias", int)
        opt = Option(MyIntAlias)
        assert opt.to_dict()["type"] == SlashCommandOptionType.integer.value

    @pytest.mark.parametrize(
        ("thread_arg", "expected"),
        [
            ("public", ChannelType.public_thread),
            ("private", ChannelType.private_thread),
            ("news", ChannelType.news_thread),
        ],
    )
    def test_thread_option(self, thread_arg: str, expected: ChannelType):
        t_opt = ThreadOption(thread_arg)  # type: ignore[arg-type]
        assert t_opt.to_dict()["type"] == SlashCommandOptionType.channel.value
        assert t_opt.channel_types == [expected]


# ---------------------------------------------------------------------------
# Converters
# ---------------------------------------------------------------------------


class TestOptionConverters:
    def test_converter_class(self):
        opt = Option(_DummyConverter)
        assert opt.to_dict()["type"] == SlashCommandOptionType.string.value
        assert opt.converter is not None

    def test_converter_instance(self):
        conv = _DummyConverter()
        opt = Option(conv)
        assert opt.to_dict()["type"] == SlashCommandOptionType.string.value
        assert opt.converter is conv

    def test_converter_mapping_type(self):
        opt = Option(discord.Color)
        assert opt.to_dict()["type"] == SlashCommandOptionType.string.value
        assert opt.converter is not None


# ---------------------------------------------------------------------------
# Enums & Choices
# ---------------------------------------------------------------------------


class TestOptionEnumsAndChoices:
    def test_str_enum_populates_choices_and_docstring(self):
        opt = Option(_ColorStrEnum)
        assert opt.to_dict()["type"] == SlashCommandOptionType.string.value
        assert opt.description == "Pick a color."
        assert [(c.name, c.value) for c in opt.choices] == [
            ("RED", "red"),
            ("GREEN", "green"),
            ("BLUE", "blue"),
        ]

    def test_int_enum(self):
        opt = Option(_NumberIntEnum)
        assert opt.to_dict()["type"] == SlashCommandOptionType.integer.value
        assert [(c.name, c.value) for c in opt.choices] == [
            ("ONE", 1),
            ("TWO", 2),
            ("THREE", 3),
        ]

    def test_float_enum(self):
        opt = Option(_FloatEnum)
        assert opt.to_dict()["type"] == SlashCommandOptionType.number.value
        assert [(c.name, c.value) for c in opt.choices] == [
            ("HALF", 0.5),
            ("ONE_HALF", 1.5),
        ]

    def test_mixed_enum_falls_back_to_string(self):
        opt = Option(_MixedEnum)
        assert opt.to_dict()["type"] == SlashCommandOptionType.string.value
        assert [(c.name, c.value) for c in opt.choices] == [
            ("STR_VAL", "a"),
            ("INT_VAL", "1"),
        ]

    def test_discord_enum(self):
        opt = Option(_DiscordEnum)
        assert opt.to_dict()["type"] == SlashCommandOptionType.string.value
        assert [(c.name, c.value) for c in opt.choices] == [
            ("ALPHA", "alpha"),
            ("BETA", "beta"),
        ]

    def test_enum_long_docstring_truncated(self):
        opt = Option(_LongDocEnum)
        assert opt.description is not None
        assert len(opt.description) == 100
        assert opt.description.endswith("...")

    def test_enum_explicit_description_overrides_docstring(self):
        opt = Option(_ColorStrEnum, description="Custom desc")
        assert opt.description == "Custom desc"

    def test_enum_over_25_members_uses_basic_autocomplete(self):
        opt = Option(_LargeEnum)
        assert opt.choices == []
        assert opt.autocomplete is not None
        assert opt.to_dict()["type"] == SlashCommandOptionType.string.value

    def test_raw_and_option_choice_list(self):
        opt = Option(
            str,
            choices=["a", OptionChoice("B Label", "b")],
        )
        assert [(c.name, c.value) for c in opt.choices] == [
            ("a", "a"),
            ("B Label", "b"),
        ]


# ---------------------------------------------------------------------------
# required / default
# ---------------------------------------------------------------------------


class TestOptionRequiredAndDefault:
    def test_required_true_by_default(self):
        opt = Option(str)
        assert opt.required is True
        assert opt.default is None

    @pytest.mark.parametrize("default_val", [None, 0, "", False, "hello", 42])
    def test_providing_default_sets_required_false(self, default_val: Any):
        opt = Option(str, default=default_val)
        assert opt.required is False
        assert opt.default == default_val

    def test_explicit_required_false(self):
        opt = Option(str, required=False)
        assert opt.required is False
        assert opt.default is None


# ---------------------------------------------------------------------------
# min_value / max_value / min_length / max_length validation
# ---------------------------------------------------------------------------


class TestOptionBoundsValidation:
    def test_valid_int_min_max_value(self):
        opt = Option(int, min_value=-10, max_value=100)
        assert opt.min_value == -10
        assert opt.max_value == 100

    def test_valid_float_min_max_value(self):
        opt = Option(float, min_value=0, max_value=99.5)
        assert opt.min_value == 0
        assert opt.max_value == 99.5

    @pytest.mark.parametrize("bad_type", [str, bool, User])
    def test_min_max_value_rejected_for_non_numeric(self, bad_type: type):
        with pytest.raises((AttributeError, ValueError)):
            Option(bad_type, min_value=1)
        with pytest.raises((AttributeError, ValueError)):
            Option(bad_type, max_value=10)

    def test_min_max_value_wrong_value_type_for_int(self):
        with pytest.raises(TypeError):
            Option(int, min_value=1.5)
        with pytest.raises(TypeError):
            Option(int, max_value="10")  # type: ignore[arg-type]

    def test_valid_string_min_max_length(self):
        opt = Option(str, min_length=0, max_length=6000)
        assert opt.min_length == 0
        assert opt.max_length == 6000

    @pytest.mark.parametrize("bad_type", [int, float, bool])
    def test_min_max_length_rejected_for_non_string(self, bad_type: type):
        with pytest.raises((AttributeError, ValueError)):
            Option(bad_type, min_length=1)
        with pytest.raises((AttributeError, ValueError)):
            Option(bad_type, max_length=10)

    @pytest.mark.parametrize("bad_min", [-1, 6001])
    def test_min_length_out_of_range(self, bad_min: int):
        with pytest.raises((AttributeError, ValueError)):
            Option(str, min_length=bad_min)

    @pytest.mark.parametrize("bad_max", [0, -5, 6001])
    def test_max_length_out_of_range(self, bad_max: int):
        with pytest.raises((AttributeError, ValueError)):
            Option(str, max_length=bad_max)

    def test_min_max_length_non_int_raises_type_error(self):
        with pytest.raises(TypeError):
            Option(str, min_length=1.5)  # type: ignore[arg-type]
        with pytest.raises(TypeError):
            Option(str, max_length="5")  # type: ignore[arg-type]

    def test_bool_rejected_where_int_expected(self):
        with pytest.raises(TypeError):
            OptionChoice("Yes", True)  # type: ignore[arg-type]
        with pytest.raises(TypeError):
            Option(int, choices=[True, False])  # type: ignore[list-item]
        with pytest.raises(TypeError):
            Option(int, min_value=True)
        with pytest.raises(TypeError):
            Option(int, max_value=False)
        with pytest.raises(TypeError):
            Option(float, min_value=True)
        with pytest.raises(TypeError):
            Option(float, max_value=False)
        with pytest.raises(TypeError):
            Option(str, min_length=True)
        with pytest.raises(TypeError):
            Option(str, max_length=True)


# ---------------------------------------------------------------------------
# Autocomplete
# ---------------------------------------------------------------------------


class TestOptionAutocomplete:
    def test_function_autocomplete_not_instance_method(self):
        async def ac(ctx: discord.AutocompleteContext) -> list[str]:
            return ["a", "b"]

        opt = Option(str, autocomplete=ac)
        assert opt.autocomplete is ac
        assert opt._autocomplete_is_instance_method is False

    def test_method_autocomplete_is_instance_method(self):
        async def ac(self: Any, ctx: discord.AutocompleteContext) -> list[str]:
            return ["a", "b"]

        opt = Option(str, autocomplete=ac)
        assert opt._autocomplete_is_instance_method is True

    def test_partial_autocomplete_with_extra_args(self):
        async def ac(
            self: Any, ctx: discord.AutocompleteContext, extra: str
        ) -> list[str]:
            return [extra]

        bound = functools.partial(ac, extra="x")
        opt = Option(str, autocomplete=bound)
        assert opt._autocomplete_is_instance_method is True

    def test_basic_autocomplete_helper(self):
        ac = basic_autocomplete(["one", "two"])
        opt = Option(str, autocomplete=ac)
        assert opt.autocomplete is ac
        assert opt._autocomplete_is_instance_method is False


# ---------------------------------------------------------------------------
# to_dict serialization
# ---------------------------------------------------------------------------


class TestOptionToDict:
    def test_minimal_string_option_to_dict(self):
        opt = Option(str, name="query", description="Search query")
        d = opt.to_dict()
        assert d["name"] == "query"
        assert d["description"] == "Search query"
        assert d["type"] == SlashCommandOptionType.string.value
        assert d["required"] is True
        assert "channel_types" not in d
        assert "min_value" not in d
        assert "max_value" not in d
        assert "min_length" not in d
        assert "max_length" not in d
        assert "name_localizations" not in d
        assert "description_localizations" not in d

    def test_full_string_option_to_dict(self):
        async def ac(ctx: discord.AutocompleteContext) -> list[str]:
            return []

        opt = Option(
            str,
            name="query",
            description="Search query",
            required=False,
            choices=[OptionChoice("One", "1")],
            min_length=2,
            max_length=50,
            name_localizations={"fr": "requete"},
            description_localizations={"fr": "Requete de recherche"},
            autocomplete=ac,
        )
        d = opt.to_dict()
        assert d["name"] == "query"
        assert d["description"] == "Search query"
        assert d["type"] == SlashCommandOptionType.string.value
        assert d["required"] is False
        assert d["choices"] == [{"name": "One", "value": "1"}]
        assert d["min_length"] == 2
        assert d["max_length"] == 50
        assert d["name_localizations"] == {"fr": "requete"}
        assert d["description_localizations"] == {"fr": "Requete de recherche"}
        assert d["autocomplete"] is True

    def test_numeric_and_channel_options_to_dict(self):
        num_opt = Option(int, name="count", description="How many", min_value=1, max_value=10)
        nd = num_opt.to_dict()
        assert nd["type"] == SlashCommandOptionType.integer.value
        assert nd["min_value"] == 1
        assert nd["max_value"] == 10

        ch_opt = Option(TextChannel | VoiceChannel, name="chan", description="A channel")
        cd = ch_opt.to_dict()
        assert cd["type"] == SlashCommandOptionType.channel.value
        assert cd["channel_types"] == [ChannelType.text.value, ChannelType.voice.value]
