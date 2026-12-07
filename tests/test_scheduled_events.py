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

import datetime
import warnings
from typing import TYPE_CHECKING, cast

import pytest

from discord.audit_logs import AuditLogChanges, AuditLogDiff
from discord.enums import ScheduledEventLocationType, ScheduledEventStatus
from discord.errors import ValidationError
from discord.object import Object
from discord.scheduled_events import (
    ScheduledEvent,
    ScheduledEventEntityMetadata,
    ScheduledEventLocation,
)

if TYPE_CHECKING:
    from discord.types.audit_log import AuditLogChange as AuditLogChangePayload

# pyright: reportAny=false
# pyright: reportArgumentType=false

START = "2026-12-08T10:00:00+00:00"
END = "2026-12-08T12:00:00+00:00"


def _event(**overrides: object) -> ScheduledEvent:
    data: dict[str, object] = {
        "id": "1300000000000000000",
        "guild_id": "1200000000000000000",
        "name": "Event",
        "scheduled_start_time": START,
        "status": 1,
        "entity_type": 3,
        "privacy_level": 2,
        "channel_id": None,
        "scheduled_end_time": END,
        "entity_metadata": {"location": "Paris"},
    }
    data.update(overrides)
    return ScheduledEvent(
        state=None,
        guild=None,
        creator=None,
        data=data,
    )


def _audit_changes(changes: list[dict[str, object]]) -> AuditLogChanges:
    return AuditLogChanges(
        None,
        cast("list[AuditLogChangePayload]", changes),
        state=None,
    )


def test_parse_external_event() -> None:
    event = _event()

    assert event.entity_type is ScheduledEventLocationType.external
    assert event.status is ScheduledEventStatus.scheduled
    assert event.channel_id is None
    assert event.entity_metadata is not None
    assert event.entity_metadata.location == "Paris"
    assert event.scheduled_start_time == datetime.datetime(
        2026, 12, 8, 10, tzinfo=datetime.timezone.utc
    )
    assert event.scheduled_end_time == datetime.datetime(
        2026, 12, 8, 12, tzinfo=datetime.timezone.utc
    )


def test_parse_voice_event() -> None:
    event = _event(
        entity_type=2,
        channel_id="1100000000000000000",
        entity_metadata=None,
        scheduled_end_time=None,
    )

    assert event.entity_type is ScheduledEventLocationType.voice
    assert event.channel_id == 1100000000000000000
    assert event.entity_metadata is None
    assert event.scheduled_end_time is None


def test_parse_user_count() -> None:
    assert _event().user_count is None
    assert _event(user_count=12).user_count == 12


def test_deprecated_time_aliases_warn() -> None:
    event = _event()

    with pytest.warns(DeprecationWarning, match="start_time"):
        assert (
            event.start_time == event.scheduled_start_time
        )  # pyright: ignore[reportDeprecated]
    with pytest.warns(DeprecationWarning, match="end_time"):
        assert (
            event.end_time == event.scheduled_end_time
        )  # pyright: ignore[reportDeprecated]


def test_deprecated_location_external() -> None:
    event = _event()

    with pytest.warns(DeprecationWarning, match="location"):
        location = event.location  # pyright: ignore[reportDeprecated]

    assert location is not None
    assert location.value == "Paris"
    assert location.type is ScheduledEventLocationType.external


def test_deprecated_location_channel() -> None:
    event = _event(
        entity_type=2, channel_id="1100000000000000000", entity_metadata=None
    )

    with pytest.warns(DeprecationWarning, match="location"):
        location = event.location  # pyright: ignore[reportDeprecated]

    assert isinstance(location, ScheduledEventLocation)
    assert isinstance(location.value, Object)
    assert location.value.id == 1100000000000000000


def test_entity_metadata_to_payload() -> None:
    assert ScheduledEventEntityMetadata("Paris").to_payload() == {"location": "Paris"}


def test_scheduled_event_location_warns() -> None:
    with pytest.warns(DeprecationWarning, match="ScheduledEventLocation"):
        _ = ScheduledEventLocation(value="Paris")


def test_scheduled_event_location_suppressed_warning() -> None:
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        location = ScheduledEventLocation(value="Paris", _suppress_deprecation=True)

    assert location.type is ScheduledEventLocationType.external


async def test_edit_to_external_requires_entity_metadata() -> None:
    event = _event(
        entity_type=2, channel_id="1100000000000000000", entity_metadata=None
    )

    with pytest.raises(ValidationError, match="entity_metadata with a location"):
        _ = await event.edit(entity_type=ScheduledEventLocationType.external)


async def test_edit_to_external_requires_location() -> None:
    event = _event(
        entity_type=2, channel_id="1100000000000000000", entity_metadata=None
    )

    with pytest.raises(ValidationError, match="cannot be empty"):
        _ = await event.edit(
            entity_type=ScheduledEventLocationType.external,
            entity_metadata=ScheduledEventEntityMetadata(),
        )


async def test_edit_to_external_requires_end_time() -> None:
    event = _event(
        entity_type=2,
        channel_id="1100000000000000000",
        entity_metadata=None,
        scheduled_end_time=None,
    )

    with pytest.raises(ValidationError, match="scheduled_end_time"):
        _ = await event.edit(
            entity_type=ScheduledEventLocationType.external,
            entity_metadata=ScheduledEventEntityMetadata("Paris"),
        )


def test_audit_log_external_event_created() -> None:
    changes = _audit_changes(
        [
            {"key": "entity_type", "new_value": 3},
            {"key": "location", "new_value": "Paris"},
        ]
    )

    assert changes.after.entity_type is ScheduledEventLocationType.external
    assert changes.after.location_type is ScheduledEventLocationType.external
    assert changes.after.entity_metadata.location == "Paris"
    assert isinstance(changes.after.location, ScheduledEventLocation)
    assert changes.after.location.value == "Paris"
    assert changes.after.location.type is ScheduledEventLocationType.external
    assert changes.before.location is None
    assert changes.before.entity_metadata is None


def test_audit_log_location_updated_without_entity_type() -> None:
    changes = _audit_changes(
        [{"key": "location", "old_value": "Paris", "new_value": "Lyon"}]
    )

    assert changes.before.entity_metadata.location == "Paris"
    assert changes.after.entity_metadata.location == "Lyon"
    assert changes.before.location.value == "Paris"
    assert changes.after.location.value == "Lyon"


def test_audit_log_external_to_channel() -> None:
    changes = _audit_changes(
        [
            {"key": "entity_type", "old_value": 3, "new_value": 2},
            {"key": "location", "old_value": "Paris"},
        ]
    )

    assert changes.before.location_type is ScheduledEventLocationType.external
    assert changes.after.location_type is ScheduledEventLocationType.voice
    assert changes.before.entity_metadata.location == "Paris"
    assert changes.after.entity_metadata is None
    assert changes.after.location is None


def _diff(
    entity_type: ScheduledEventLocationType | None, channel: Object | None
) -> AuditLogDiff:
    diff = AuditLogDiff()
    diff.entity_type = entity_type
    diff.channel = channel
    return diff


@pytest.mark.parametrize(
    "entity_type",
    [ScheduledEventLocationType.voice, ScheduledEventLocationType.stage_instance],
)
def test_audit_log_location_falls_back_to_channel(
    entity_type: ScheduledEventLocationType,
) -> None:
    diff = _diff(entity_type, Object(id=1100000000000000000))

    location = _audit_changes([])._handle_location(
        diff,
        None,
        None,
    )

    assert location is not None
    assert isinstance(location.value, Object)
    assert location.value.id == 1100000000000000000
    assert diff.entity_metadata is None


@pytest.mark.parametrize(
    ("entity_type", "channel"),
    [
        (ScheduledEventLocationType.external, Object(id=1100000000000000000)),
        (None, Object(id=1100000000000000000)),
        (ScheduledEventLocationType.voice, None),
    ],
)
def test_audit_log_location_without_fallback(
    entity_type: ScheduledEventLocationType | None, channel: Object | None
) -> None:
    diff = _diff(entity_type, channel)

    location = _audit_changes([])._handle_location(
        diff,
        None,
        None,
    )

    assert location is None
    assert diff.entity_metadata is None


def test_audit_log_parsing_does_not_warn() -> None:
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        _ = _audit_changes(
            [
                {"key": "entity_type", "new_value": 3},
                {"key": "location", "new_value": "Paris"},
            ]
        )
