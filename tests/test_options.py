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

from typing import Literal

import pytest

import discord
from discord.commands import (
    option,  # pyright: ignore[reportUnknownVariableType]  # option decorator parameters are untyped
)
from discord.commands import (
    OptionChoice,
    slash_command,
)
from discord.enums import SlashCommandOptionType


def test_option_decorator_with_literal_and_explicit_choices() -> None:
    @slash_command()
    @option(
        "test",
        choices=["jpeg", "png", "gif", "webp", "tiff", "bmp"],
    )
    async def convert(
        ctx: discord.ApplicationContext,
        test: Literal["jpeg", "png", "gif", "webp", "tiff", "bmp"],
    ) -> None:
        del ctx, test

    assert len(convert.options) == 1
    opt = convert.options[0]
    assert opt.name == "test"
    assert opt.input_type == SlashCommandOptionType.string
    assert [c.value for c in opt.choices] == [
        "jpeg",
        "png",
        "gif",
        "webp",
        "tiff",
        "bmp",
    ]


def test_option_decorator_with_literal_without_choices_infers_choices() -> None:
    @slash_command()
    @option("fmt", description="Output format")
    async def convert(
        ctx: discord.ApplicationContext,
        fmt: Literal["jpeg", "png"],
    ) -> None:
        del ctx, fmt

    opt = convert.options[0]
    assert opt.input_type == SlashCommandOptionType.string
    assert opt.description == "Output format"
    assert [(c.name, c.value) for c in opt.choices] == [
        ("jpeg", "jpeg"),
        ("png", "png"),
    ]


def test_option_decorator_explicit_choices_override_literal_choices() -> None:
    custom = [OptionChoice(name="JPEG Image", value="jpeg")]

    @slash_command()
    @option("fmt", choices=custom)
    async def convert(
        ctx: discord.ApplicationContext,
        fmt: Literal["jpeg", "png"],
    ) -> None:
        del ctx, fmt

    opt = convert.options[0]
    assert opt.input_type == SlashCommandOptionType.string
    assert [(c.name, c.value) for c in opt.choices] == [("JPEG Image", "jpeg")]


def test_option_decorator_with_int_and_optional_literal() -> None:
    @slash_command()
    @option("count")
    @option("mode")
    async def tune(
        ctx: discord.ApplicationContext,
        count: Literal[1, 2, 3],
        mode: Literal["a", "b"] | None = None,
    ) -> None:
        del ctx, count, mode

    by_name = {opt.name: opt for opt in tune.options}
    assert by_name["count"].input_type == SlashCommandOptionType.integer
    assert [c.value for c in by_name["count"].choices] == [1, 2, 3]
    assert by_name["mode"].input_type == SlashCommandOptionType.string
    assert [c.value for c in by_name["mode"].choices] == ["a", "b"]


def test_option_decorator_with_invalid_literal_raises_type_error() -> None:
    with pytest.raises(TypeError, match="must be str, int, or float"):

        @option("flag")
        async def bad_bool(
            ctx: discord.ApplicationContext,
            flag: Literal[True, False],
        ) -> None:
            del ctx, flag

    with pytest.raises(TypeError, match="must be of the same type"):

        @option("mixed")
        async def bad_mixed(
            ctx: discord.ApplicationContext,
            mixed: Literal["a", 1],
        ) -> None:
            del ctx, mixed
