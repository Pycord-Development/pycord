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

import pytest

from discord.appinfo import AppInstallParams, IntegrationTypesConfig
from discord.utils import MISSING

GUILD_PARAMS = {"scopes": ["applications.commands", "bot"], "permissions": "8"}
USER_PARAMS = {"scopes": ["applications.commands"], "permissions": "0"}


@pytest.mark.parametrize(
    "payload",
    [
        {
            "0": {"oauth2_install_params": GUILD_PARAMS},
            "1": {"oauth2_install_params": USER_PARAMS},
        },
        {"0": {"oauth2_install_params": GUILD_PARAMS}},
        {"1": {"oauth2_install_params": USER_PARAMS}},
        {"0": None},
        {"1": None},
        {"0": None, "1": None},
        {"0": None, "1": {"oauth2_install_params": USER_PARAMS}},
    ],
)
def test_integration_types_config_round_trip(payload):
    config = IntegrationTypesConfig.from_payload(payload)
    assert config is not None
    assert config._to_payload() == payload


def test_integration_types_config_from_payload_none():
    assert IntegrationTypesConfig.from_payload(None) is None


def test_integration_types_config_from_payload_values():
    config = IntegrationTypesConfig.from_payload(
        {
            "0": {"oauth2_install_params": GUILD_PARAMS},
            "1": {"oauth2_install_params": USER_PARAMS},
        }
    )
    assert config is not None
    assert isinstance(config.guild, AppInstallParams)
    assert config.guild.scopes == ["applications.commands", "bot"]
    assert config.guild.permissions.value == 8
    assert isinstance(config.user, AppInstallParams)
    assert config.user.scopes == ["applications.commands"]
    assert config.user.permissions.value == 0


@pytest.mark.parametrize(
    "payload",
    [
        {"0": {}, "1": {}},
        {"0": None, "1": None},
    ],
)
def test_integration_types_config_from_payload_without_install_params(payload):
    config = IntegrationTypesConfig.from_payload(payload)
    assert config is not None
    assert config.guild is None
    assert config.user is None


@pytest.mark.parametrize(
    ("payload", "missing"),
    [
        ({"0": None}, "user"),
        ({"1": None}, "guild"),
    ],
)
def test_integration_types_config_from_payload_absent_key(payload, missing):
    config = IntegrationTypesConfig.from_payload(payload)
    assert config is not None
    assert getattr(config, missing) is MISSING


@pytest.mark.parametrize(
    ("kwargs", "expected"),
    [
        ({"guild": None}, {"0": None}),
        ({"user": None}, {"1": None}),
        ({"guild": None, "user": None}, {"0": None, "1": None}),
        (
            {"guild": AppInstallParams(GUILD_PARAMS)},
            {"0": {"oauth2_install_params": GUILD_PARAMS}},
        ),
        (
            {"guild": AppInstallParams(GUILD_PARAMS), "user": None},
            {"0": {"oauth2_install_params": GUILD_PARAMS}, "1": None},
        ),
    ],
)
def test_integration_types_config_to_payload(kwargs, expected):
    assert IntegrationTypesConfig(**kwargs)._to_payload() == expected
