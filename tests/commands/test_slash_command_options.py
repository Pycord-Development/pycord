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

import enum
from types import SimpleNamespace
from typing import Annotated, Any, Literal, Optional, Union
from unittest.mock import MagicMock

import pytest

import discord
from discord import (
    ApplicationContext,
    Attachment,
    ChannelType,
    ClientException,
    Cog,
    Member,
    Object,
    Option,
    OptionChoice,
    Role,
    SlashCommand,
    SlashCommandOptionType,
    TextChannel,
    User,
    ValidationError,
    VoiceChannel,
    option,
    slash_command,
)
from discord.abc import Mentionable
from discord.ext import commands


class _UpperConverter(commands.Converter):
    async def convert(self, ctx: Any, argument: str) -> str:
        return argument.upper()


class _ColorEnum(enum.Enum):
    RED = "red"
    BLUE = "blue"


class _IntEnum(enum.IntEnum):
    FIRST = 1
    SECOND = 2


def _option_type(opt: Option) -> SlashCommandOptionType:
    return SlashCommandOptionType(opt.to_dict()["type"])


def _make_fake_ctx(
    options_data: list[dict[str, Any]],
    resolved: dict[str, Any] | None = None,
    guild: Any = None,
) -> Any:
    """Build a lightweight ApplicationContext-like object for SlashCommand._invoke tests."""
    state = MagicMock()
    state.member_cache_flags.interaction = False

    interaction_data: dict[str, Any] = {"options": options_data}
    if resolved is not None:
        interaction_data["resolved"] = resolved

    interaction = SimpleNamespace(data=interaction_data, _state=state)
    return SimpleNamespace(interaction=interaction, guild=guild)


# ---------------------------------------------------------------------------
# SlashCommand option parsing from function signatures
# ---------------------------------------------------------------------------


class TestSlashCommandOptionParsing:
    def test_plain_type_annotations(self):
        @slash_command()
        async def cmd(
            ctx: ApplicationContext,
            text: str,
            count: int,
            ratio: float,
            flag: bool,
            member: Member,
            role: Role,
            channel: TextChannel,
            attachment: Attachment,
            mention: Mentionable,
        ):
            pass

        assert isinstance(cmd, SlashCommand)
        expected = [
            ("text", SlashCommandOptionType.string),
            ("count", SlashCommandOptionType.integer),
            ("ratio", SlashCommandOptionType.number),
            ("flag", SlashCommandOptionType.boolean),
            ("member", SlashCommandOptionType.user),
            ("role", SlashCommandOptionType.role),
            ("channel", SlashCommandOptionType.channel),
            ("attachment", SlashCommandOptionType.attachment),
            ("mention", SlashCommandOptionType.mentionable),
        ]
        assert [(o.name, _option_type(o)) for o in cmd.options] == expected
        assert all(o.required is True for o in cmd.options)

    def test_untyped_parameter_defaults_to_string(self):
        @slash_command()
        async def cmd(ctx: ApplicationContext, raw):
            pass

        assert len(cmd.options) == 1
        assert cmd.options[0].name == "raw"
        assert _option_type(cmd.options[0]) is SlashCommandOptionType.string
        assert cmd.options[0].required is True

    def test_default_values_make_options_optional(self):
        @slash_command()
        async def cmd(
            ctx: ApplicationContext,
            req: str,
            opt_int: int = 5,
            opt_str: str = "hello",
            opt_none: Optional[int] = None,
        ):
            pass

        by_name = {o.name: o for o in cmd.options}
        assert by_name["req"].required is True
        assert by_name["opt_int"].required is False
        assert by_name["opt_int"].default == 5
        assert by_name["opt_str"].required is False
        assert by_name["opt_str"].default == "hello"
        assert by_name["opt_none"].required is False
        assert by_name["opt_none"].default is None

    def test_union_and_optional_annotations(self):
        @slash_command()
        async def cmd(
            ctx: ApplicationContext,
            ch: Union[TextChannel, VoiceChannel],
            target: Member | Role,
            maybe_str: Optional[str] = None,
        ):
            pass

        by_name = {o.name: o for o in cmd.options}
        assert _option_type(by_name["ch"]) is SlashCommandOptionType.channel
        assert by_name["ch"].channel_types == [ChannelType.text, ChannelType.voice]
        assert _option_type(by_name["target"]) is SlashCommandOptionType.mentionable
        assert _option_type(by_name["maybe_str"]) is SlashCommandOptionType.string
        assert by_name["maybe_str"].required is False

    def test_option_in_annotation(self):
        @slash_command()
        async def cmd(
            ctx: ApplicationContext,
            age: Option(int, description="Your age", min_value=1, max_value=120),
            nickname: Option(str, description="Nick", default="anon"),
        ):
            pass

        by_name = {o.name: o for o in cmd.options}
        assert _option_type(by_name["age"]) is SlashCommandOptionType.integer
        assert by_name["age"].description == "Your age"
        assert by_name["age"].min_value == 1
        assert by_name["age"].max_value == 120
        assert by_name["age"].required is True

        assert by_name["nickname"].required is False
        assert by_name["nickname"].default == "anon"

    def test_option_as_default_value(self):
        @slash_command()
        async def cmd(
            ctx: ApplicationContext,
            age: Option(int, description="Your age") = 18,
        ):
            pass

        opt = cmd.options[0]
        assert opt.name == "age"
        assert _option_type(opt) is SlashCommandOptionType.integer
        assert opt.required is False
        assert opt.default == 18

    def test_annotated_with_option_metadata(self):
        @slash_command()
        async def cmd(
            ctx: ApplicationContext,
            count: Annotated[int, Option(description="Item count", min_value=1)],
            note: Annotated[Optional[str], Option(description="Optional note")] = None,
        ):
            pass

        by_name = {o.name: o for o in cmd.options}
        assert _option_type(by_name["count"]) is SlashCommandOptionType.integer
        assert by_name["count"].description == "Item count"
        assert by_name["count"].min_value == 1
        assert _option_type(by_name["note"]) is SlashCommandOptionType.string
        assert by_name["note"].required is False
        assert by_name["note"].default is None

    @pytest.mark.parametrize(
        ("literal_type", "expected_opt_type", "expected_values"),
        [
            (Literal["a", "b", "c"], SlashCommandOptionType.string, ["a", "b", "c"]),
            (Literal[1, 2, 3], SlashCommandOptionType.integer, [1, 2, 3]),
            (Literal[1.5, 2.5], SlashCommandOptionType.number, [1.5, 2.5]),
        ],
    )
    def test_literal_annotations(
        self,
        literal_type: Any,
        expected_opt_type: SlashCommandOptionType,
        expected_values: list[Any],
    ):
        async def cmd(ctx: ApplicationContext, pick):
            pass

        cmd.__annotations__["pick"] = literal_type
        slash = SlashCommand(cmd)
        opt = slash.options[0]
        assert _option_type(opt) is expected_opt_type
        assert [c.value for c in opt.choices] == expected_values

    def test_invalid_literal_mixed_types_raises(self):
        with pytest.raises(TypeError):

            @slash_command()
            async def cmd(ctx: ApplicationContext, bad: Literal["a", 1]):
                pass

    def test_enum_annotation(self):
        @slash_command()
        async def cmd(ctx: ApplicationContext, color: _ColorEnum, num: _IntEnum):
            pass

        by_name = {o.name: o for o in cmd.options}
        assert _option_type(by_name["color"]) is SlashCommandOptionType.string
        assert [(c.name, c.value) for c in by_name["color"].choices] == [
            ("RED", "red"),
            ("BLUE", "blue"),
        ]
        assert _option_type(by_name["num"]) is SlashCommandOptionType.integer
        assert [(c.name, c.value) for c in by_name["num"].choices] == [
            ("FIRST", 1),
            ("SECOND", 2),
        ]

    def test_slash_command_to_dict_contains_options(self):
        @slash_command(name="greet", description="Greet someone", guild_ids=[123])
        async def greet(
            ctx: ApplicationContext,
            name: str,
            times: int = 1,
        ):
            pass

        payload = greet.to_dict()
        assert payload["name"] == "greet"
        assert len(payload["options"]) == 2
        assert payload["options"][0]["name"] == "name"
        assert payload["options"][0]["type"] == SlashCommandOptionType.string.value
        assert payload["options"][0]["required"] is True
        assert payload["options"][1]["name"] == "times"
        assert payload["options"][1]["type"] == SlashCommandOptionType.integer.value
        assert payload["options"][1]["required"] is False


# ---------------------------------------------------------------------------
# @option decorator
# ---------------------------------------------------------------------------


class TestOptionDecorator:
    def test_option_decorator_basic_and_multiple(self):
        @slash_command()
        @option("name", str, description="Your name")
        @option("age", int, description="Your age", min_value=0, default=18)
        async def cmd(ctx: ApplicationContext, name: str, age: int):
            pass

        by_name = {o.name: o for o in cmd.options}
        assert _option_type(by_name["name"]) is SlashCommandOptionType.string
        assert by_name["name"].description == "Your name"
        assert by_name["name"].required is True

        assert _option_type(by_name["age"]) is SlashCommandOptionType.integer
        assert by_name["age"].description == "Your age"
        assert by_name["age"].min_value == 0
        assert by_name["age"].required is False
        assert by_name["age"].default == 18

    def test_option_decorator_infers_type_from_annotation(self):
        @slash_command()
        @option("count", description="Count of items")
        async def cmd(ctx: ApplicationContext, count: int):
            pass

        opt = cmd.options[0]
        assert opt.name == "count"
        assert _option_type(opt) is SlashCommandOptionType.integer
        assert opt.description == "Count of items"

    def test_option_decorator_parameter_name_mapping(self):
        @slash_command()
        @option(
            "user-name", str, parameter_name="user_name", description="Display name"
        )
        async def cmd(ctx: ApplicationContext, user_name: str):
            pass

        opt = cmd.options[0]
        assert opt.name == "user-name"
        assert opt._parameter_name == "user_name"


# ---------------------------------------------------------------------------
# options=[...] kwarg on SlashCommand
# ---------------------------------------------------------------------------


class TestOptionsKwarg:
    def test_options_kwarg_matches_parameters(self):
        @slash_command(
            options=[
                Option(str, name="query", description="Search text"),
                Option(int, name="limit", description="Max results", default=10),
            ]
        )
        async def search(ctx: ApplicationContext, query: str, limit: int = 10):
            pass

        assert [o.name for o in search.options] == ["query", "limit"]
        assert search.options[0]._parameter_name == "query"
        assert search.options[1]._parameter_name == "limit"
        assert search.options[1].required is False

    def test_options_kwarg_too_many_options_raises(self):
        with pytest.raises((ClientException, ValueError)):

            @slash_command(
                options=[
                    Option(str, name="a", description="A"),
                    Option(str, name="b", description="B"),
                ]
            )
            async def cmd(ctx: ApplicationContext, a: str):
                pass


# ---------------------------------------------------------------------------
# Validation & Cogs
# ---------------------------------------------------------------------------


class TestValidationAndCogs:
    def test_missing_ctx_raises(self):
        with pytest.raises(ClientException):

            @slash_command()
            async def bad_cmd():
                pass

    @pytest.mark.parametrize("bad_name", ["UpperCase", "has space", "a" * 33])
    def test_invalid_option_name_raises_validation_error(self, bad_name: str):
        with pytest.raises(ValidationError):

            @slash_command()
            @option(bad_name, str, parameter_name="x", description="Desc")
            async def cmd(ctx: ApplicationContext, x: str):
                pass

    def test_invalid_option_description_too_long_raises(self):
        with pytest.raises(ValidationError):

            @slash_command()
            @option("x", str, description="a" * 101)
            async def cmd(ctx: ApplicationContext, x: str):
                pass

    def test_cog_slash_command_strips_self_and_ctx(self):
        class MyCog(Cog):
            @slash_command()
            async def hello(self, ctx: ApplicationContext, target: str, count: int = 1):
                pass

        cog = MyCog()
        cmd = cog.hello
        cmd.cog = cog
        assert isinstance(cmd, SlashCommand)
        assert [o.name for o in cmd.options] == ["target", "count"]
        assert _option_type(cmd.options[0]) is SlashCommandOptionType.string
        assert _option_type(cmd.options[1]) is SlashCommandOptionType.integer
        assert cmd.options[1].required is False


# ---------------------------------------------------------------------------
# SlashCommand._invoke runtime option resolution
# ---------------------------------------------------------------------------


class TestSlashCommandInvoke:
    async def test_invoke_primitives_and_defaults(self):
        received: dict[str, Any] = {}

        @slash_command()
        async def cmd(
            ctx: ApplicationContext,
            text: str,
            count: int,
            ratio: float = 0.5,
            flag: bool = False,
        ):
            received.update(text=text, count=count, ratio=ratio, flag=flag)

        ctx = _make_fake_ctx([
            {"name": "text", "type": 3, "value": "hi"},
            {"name": "count", "type": 4, "value": 7},
        ])
        await cmd._invoke(ctx)
        assert received == {"text": "hi", "count": 7, "ratio": 0.5, "flag": False}

    async def test_invoke_parameter_name_mapping(self):
        received: dict[str, Any] = {}

        @slash_command()
        @option("user-name", str, parameter_name="user_name", description="Name")
        async def cmd(ctx: ApplicationContext, user_name: str):
            received["user_name"] = user_name

        ctx = _make_fake_ctx([{"name": "user-name", "type": 3, "value": "alice"}])
        await cmd._invoke(ctx)
        assert received == {"user_name": "alice"}

    async def test_invoke_converter_class_and_instance(self):
        received: dict[str, Any] = {}

        @slash_command()
        async def cmd(
            ctx: ApplicationContext,
            from_cls: _UpperConverter,
            from_inst: Option(_UpperConverter()),
        ):
            received["from_cls"] = from_cls
            received["from_inst"] = from_inst

        ctx = _make_fake_ctx([
            {"name": "from_cls", "type": 3, "value": "hello"},
            {"name": "from_inst", "type": 3, "value": "world"},
        ])
        await cmd._invoke(ctx)
        assert received == {"from_cls": "HELLO", "from_inst": "WORLD"}

    async def test_invoke_enum_conversion(self):
        received: dict[str, Any] = {}

        @slash_command()
        async def cmd(ctx: ApplicationContext, color: _ColorEnum, num: _IntEnum):
            received["color"] = color
            received["num"] = num

        ctx = _make_fake_ctx([
            {"name": "color", "type": 3, "value": "blue"},
            {"name": "num", "type": 4, "value": 2},
        ])
        await cmd._invoke(ctx)
        assert received == {"color": _ColorEnum.BLUE, "num": _IntEnum.SECOND}

    async def test_invoke_resolved_user_role_attachment_and_fallback_object(self):
        received: dict[str, Any] = {}

        @slash_command()
        async def cmd(
            ctx: ApplicationContext,
            user: User,
            role: Role,
            attachment: Attachment,
            missing_user: User,
        ):
            received.update(
                user=user,
                role=role,
                attachment=attachment,
                missing_user=missing_user,
            )

        guild = MagicMock()
        guild.id = 999
        resolved = {
            "users": {
                "111": {
                    "id": "111",
                    "username": "tester",
                    "discriminator": "0",
                    "avatar": None,
                }
            },
            "roles": {
                "222": {
                    "id": "222",
                    "name": "Mods",
                    "color": 0,
                    "colors": {
                        "primary_color": 0,
                        "secondary_color": None,
                        "tertiary_color": None,
                    },
                    "hoist": False,
                    "position": 1,
                    "permissions": "0",
                    "managed": False,
                    "mentionable": True,
                }
            },
            "attachments": {
                "333": {
                    "id": "333",
                    "filename": "test.png",
                    "size": 123,
                    "url": "https://cdn.discordapp.com/attachments/1/2/test.png",
                    "proxy_url": "https://media.discordapp.net/attachments/1/2/test.png",
                }
            },
        }
        ctx = _make_fake_ctx(
            [
                {"name": "user", "type": 6, "value": "111"},
                {"name": "role", "type": 8, "value": "222"},
                {"name": "attachment", "type": 11, "value": "333"},
                {"name": "missing_user", "type": 6, "value": "444"},
            ],
            resolved=resolved,
            guild=guild,
        )
        await cmd._invoke(ctx)

        assert isinstance(received["user"], User)
        assert received["user"].id == 111
        assert isinstance(received["role"], Role)
        assert received["role"].id == 222
        assert isinstance(received["attachment"], Attachment)
        assert received["attachment"].id == 333
        assert isinstance(received["missing_user"], Object)
        assert received["missing_user"].id == 444

    async def test_invoke_resolved_member(self):
        received: dict[str, Any] = {}
        sentinel_member = object()

        guild = MagicMock()
        guild._get_and_update_member.return_value = sentinel_member

        @slash_command()
        async def cmd(ctx: ApplicationContext, member: Member):
            received["member"] = member

        resolved = {
            "users": {
                "111": {
                    "id": "111",
                    "username": "u",
                    "discriminator": "0",
                    "avatar": None,
                }
            },
            "members": {"111": {"roles": [], "joined_at": "2024-01-01T00:00:00+00:00"}},
        }
        ctx = _make_fake_ctx(
            [{"name": "member", "type": 6, "value": "111"}],
            resolved=resolved,
            guild=guild,
        )
        await cmd._invoke(ctx)
        assert received["member"] is sentinel_member
        guild._get_and_update_member.assert_called_once()

    async def test_invoke_resolved_mentionable_role_and_user(self):
        received: dict[str, Any] = {}

        @slash_command()
        async def cmd(ctx: ApplicationContext, first: Mentionable, second: Mentionable):
            received["first"] = first
            received["second"] = second

        guild = MagicMock()
        resolved = {
            "users": {
                "10": {
                    "id": "10",
                    "username": "u",
                    "discriminator": "0",
                    "avatar": None,
                }
            },
            "roles": {
                "20": {
                    "id": "20",
                    "name": "VIP",
                    "color": 0,
                    "colors": {
                        "primary_color": 0,
                        "secondary_color": None,
                        "tertiary_color": None,
                    },
                    "hoist": False,
                    "position": 1,
                    "permissions": "0",
                    "managed": False,
                    "mentionable": True,
                }
            },
        }
        ctx = _make_fake_ctx(
            [
                {"name": "first", "type": 9, "value": "10"},
                {"name": "second", "type": 9, "value": "20"},
            ],
            resolved=resolved,
            guild=guild,
        )
        await cmd._invoke(ctx)
        assert isinstance(received["first"], User)
        assert received["first"].id == 10
        assert isinstance(received["second"], Role)
        assert received["second"].id == 20
