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

import types
from collections import namedtuple
from collections.abc import Callable
from enum import IntEnum
from typing import TYPE_CHECKING, Any, ClassVar, TypeVar, Union

from .utils import warn_deprecated

if TYPE_CHECKING:
    from typing_extensions import deprecated
else:

    def deprecated(message: str) -> Callable[[T], T]:
        def decorator(value: T) -> T:
            return value

        return decorator


__all__ = (
    "ActivityType",
    "ApplicationEventWebhookStatus",
    "ApplicationRoleConnectionMetadataType",
    "AuditLogAction",
    "AuditLogActionCategory",
    "AutoModActionType",
    "AutoModEventType",
    "AutoModKeywordPresetType",
    "AutoModTriggerType",
    "ButtonStyle",
    "ChannelType",
    "ComponentType",
    "ContentFilter",
    "EmbeddedActivity",
    "EntitlementOwnerType",
    "EntitlementType",
    "Enum",
    "ExpireBehavior",
    "ExpireBehaviour",
    "FileType",
    "InputTextStyle",
    "IntegrationType",
    "InteractionContextType",
    "InteractionResponseType",
    "InteractionType",
    "InviteTarget",
    "InviteTargetUsersJobStatusCode",
    "MessageReferenceType",
    "MessageType",
    "NSFWLevel",
    "NotificationLevel",
    "OnboardingMode",
    "PollLayoutType",
    "PromptType",
    "ReactionType",
    "RoleType",
    "SKUType",
    "ScheduledEventLocationType",
    "ScheduledEventPrivacyLevel",
    "ScheduledEventStatus",
    "SelectDefaultValueType",
    "SeparatorSpacingSize",
    "SharedClientThemeBaseType",
    "SlashCommandOptionType",
    "SpeakingState",
    "StagePrivacyLevel",
    "Status",
    "StickerFormatType",
    "StickerType",
    "SubscriptionStatus",
    "TeamMembershipState",
    "TeamRole",
    "ThreadArchiveDuration",
    "UserFlags",
    "VerificationLevel",
    "VideoQualityMode",
    "VoiceChannelEffectAnimationType",
    "VoiceRegion",
    "WebhookType",
)


def _create_value_cls(name, comparable):
    cls = namedtuple(f"_EnumValue_{name}", "name value")
    cls.__repr__ = lambda self: f"<{name}.{self.name}: {self.value!r}>"
    cls.__str__ = lambda self: f"{name}.{self.name}"
    if comparable:
        cls.__le__ = lambda self, other: (
            isinstance(other, self.__class__) and self.value <= other.value
        )
        cls.__ge__ = lambda self, other: (
            isinstance(other, self.__class__) and self.value >= other.value
        )
        cls.__lt__ = lambda self, other: (
            isinstance(other, self.__class__) and self.value < other.value
        )
        cls.__gt__ = lambda self, other: (
            isinstance(other, self.__class__) and self.value > other.value
        )
    return cls


def _is_descriptor(obj):
    return (
        hasattr(obj, "__get__") or hasattr(obj, "__set__") or hasattr(obj, "__delete__")
    )


class EnumMeta(type):
    if TYPE_CHECKING:
        __name__: ClassVar[str]
        _enum_member_names_: ClassVar[list[str]]
        _enum_member_map_: ClassVar[dict[str, Any]]
        _enum_value_map_: ClassVar[dict[Any, Any]]

    def __new__(cls, name, bases, attrs, *, comparable: bool = False):
        value_mapping = {}
        member_mapping = {}
        member_names = []

        value_cls = _create_value_cls(name, comparable)
        for key, value in list(attrs.items()):
            is_descriptor = _is_descriptor(value)
            if key[0] == "_" and not is_descriptor:
                continue

            # Special case classmethod to just pass through
            if isinstance(value, classmethod):
                continue

            if is_descriptor:
                setattr(value_cls, key, value)
                del attrs[key]
                continue

            try:
                new_value = value_mapping[value]
            except KeyError:
                new_value = value_cls(name=key, value=value)
                value_mapping[value] = new_value
                member_names.append(key)

            member_mapping[key] = new_value
            attrs[key] = new_value

        attrs["_enum_value_map_"] = value_mapping
        attrs["_enum_member_map_"] = member_mapping
        attrs["_enum_member_names_"] = member_names
        attrs["_enum_value_cls_"] = value_cls
        actual_cls = super().__new__(cls, name, bases, attrs)
        value_cls._actual_enum_cls_ = actual_cls  # type: ignore
        return actual_cls

    def __iter__(cls):
        return (cls._enum_member_map_[name] for name in cls._enum_member_names_)

    def __reversed__(cls):
        return (
            cls._enum_member_map_[name] for name in reversed(cls._enum_member_names_)
        )

    def __len__(cls):
        return len(cls._enum_member_names_)

    def __repr__(cls):
        return f"<enum {cls.__name__}>"

    @property
    def __members__(cls):
        return types.MappingProxyType(cls._enum_member_map_)

    def __call__(cls, value):
        try:
            return cls._enum_value_map_[value]
        except (KeyError, TypeError):
            raise ValueError(f"{value!r} is not a valid {cls.__name__}")

    def __getitem__(cls, key):
        return cls._enum_member_map_[key]

    def __setattr__(cls, name, value):
        raise TypeError("Enums are immutable.")

    def __delattr__(cls, attr):
        raise TypeError("Enums are immutable")

    def __instancecheck__(self, instance):
        # isinstance(x, Y)
        # -> __instancecheck__(Y, x)
        try:
            return instance._actual_enum_cls_ is self
        except AttributeError:
            return False


if TYPE_CHECKING:
    from enum import Enum
else:

    class Enum(metaclass=EnumMeta):
        @classmethod
        def try_value(cls, value):
            try:
                return cls._enum_value_map_[value]
            except (KeyError, TypeError):
                return value


class ChannelType(Enum):
    """
    Specifies the type of channel.

    Attributes
    ----------
    text:
        A text channel.
    private:
        A private text channel. Also called a direct message.
    voice:
        A voice channel.
    group:
        A private group text channel.
    category:
        A category channel.
    news:
        A guild news channel.
    news_thread:
        A news thread.

        .. versionadded:: 2.0
    public_thread:
        A public thread.

        .. versionadded:: 2.0
    private_thread:
        A private thread.

        .. versionadded:: 2.0
    stage_voice:
        A guild stage voice channel.
    directory:
        A guild directory entry, used in hub guilds, currently in experiment.

        .. versionadded:: 2.0
    forum:
        A forum channel. Users can only write in threads.

        .. versionadded:: 2.0
    media:
        A media channel. Behaves like a forum, but with a greater focus on media.

        .. versionadded:: 2.0
    """

    text = 0 
    private = 1
    voice = 2
    group = 3
    category = 4
    news = 5
    news_thread = 10
    public_thread = 11
    private_thread = 12
    stage_voice = 13
    directory = 14
    forum = 15
    media = 16

    def __str__(self):
        return self.name


class MessageType(Enum):
    """
    Specifies the type of :class:`~discord.Message`. This is used to denote if a message
    is to be interpreted as a system message or a regular message.

    Attributes
    ----------
    default:
        The default message type. This is the same as regular messages.
    recipient_add:
        The system message when a user is added to a group private
        message or a thread.
    recipient_remove:
        The system message when a user is removed from a group private
        message or a thread.
    call:
        The system message denoting call state, e.g. missed call, started call,
        etc.
    channel_name_change:
        The system message denoting that a channel's name has been changed.
    channel_icon_change:
        The system message denoting that a channel's icon has been changed.
    pins_add:
        The system message denoting that a pinned message has been added to a channel.
    new_member:
        The system message denoting that a new member has joined a Guild.

    premium_guild_subscription:
        The system message denoting that a member has "nitro boosted" a guild.
    premium_guild_tier_1:
        The system message denoting that a member has "nitro boosted" a guild
        and it achieved level 1.
    premium_guild_tier_2:
        The system message denoting that a member has "nitro boosted" a guild
        and it achieved level 2.
    premium_guild_tier_3:
        The system message denoting that a member has "nitro boosted" a guild
        and it achieved level 3.
    channel_follow_add:
        The system message denoting that an announcement channel has been followed.

        .. versionadded:: 1.3
    guild_stream:
        The system message denoting that a member is streaming in the guild.

        .. versionadded:: 1.7
    guild_discovery_disqualified:
        The system message denoting that the guild is no longer eligible for Server
        Discovery.

        .. versionadded:: 1.7
    guild_discovery_requalified:
        The system message denoting that the guild has become eligible again for Server
        Discovery.

        .. versionadded:: 1.7
    guild_discovery_grace_period_initial_warning:
        The system message denoting that the guild has failed to meet the Server
        Discovery requirements for one week.

        .. versionadded:: 1.7
    guild_discovery_grace_period_final_warning:
        The system message denoting that the guild has failed to meet the Server
        Discovery requirements for 3 weeks in a row.

        .. versionadded:: 1.7
    thread_created:
        The system message denoting that a thread has been created. This is only
        sent if the thread has been created from an older message. The period of time
        required for a message to be considered old cannot be relied upon and is up to
        Discord.

        .. versionadded:: 2.0
    reply:
        The system message denoting that the author is replying to a message.

        .. versionadded:: 2.0
    application_command:
        The system message denoting that an application (or "slash") command was executed.

        .. versionadded:: 2.0
    guild_invite_reminder:
        The system message sent as a reminder to invite people to the guild.

        .. versionadded:: 2.0
    thread_starter_message:
        The system message denoting the message in the thread that is the one that started the
        thread's conversation topic.

        .. versionadded:: 2.0
    context_menu_command:
        The system message denoting that an context menu command was executed.

        .. versionadded:: 2.0
    auto_moderation_action:
        The system message denoting an action by automod.

        .. versionadded:: 2.3
    role_subscription_purchase:
        The system message denoting a role-subscription purchase.

        .. versionadded:: 2.4

    interaction_premium_upsell:
        The system message denoting an interaction premium upsell.

        .. versionadded:: 2.4

    stage_start:
        The system message denoting that a stage event has started.

        .. versionadded:: 2.4

    stage_end:
        The system message denoting that a stage event has ended.

        .. versionadded:: 2.4

    stage_speaker:
        The system message denoting that a stage event has a new speaker.

        .. versionadded:: 2.4

    stage_raise_hand:
        The system message denoting that someone in a stage event is raising their hand.

        .. versionadded:: 2.4

    stage_topic:
        The system message denoting that a stage event has a new topic.

        .. versionadded:: 2.4

    guild_application_premium_subscription:
        The system message denoting that a member has subscribed to a guild application.

        .. versionadded:: 2.4
    """
    default = 0
    recipient_add = 1
    recipient_remove = 2
    call = 3
    channel_name_change = 4
    channel_icon_change = 5
    pins_add = 6
    new_member = 7
    premium_guild_subscription = 8
    premium_guild_tier_1 = 9
    premium_guild_tier_2 = 10
    premium_guild_tier_3 = 11
    channel_follow_add = 12
    guild_stream = 13
    guild_discovery_disqualified = 14
    guild_discovery_requalified = 15
    guild_discovery_grace_period_initial_warning = 16
    guild_discovery_grace_period_final_warning = 17
    thread_created = 18
    reply = 19
    application_command = 20
    thread_starter_message = 21
    guild_invite_reminder = 22
    context_menu_command = 23
    auto_moderation_action = 24
    role_subscription_purchase = 25
    interaction_premium_upsell = 26
    stage_start = 27
    stage_end = 28
    stage_speaker = 29
    stage_raise_hand = 30
    stage_topic = 31
    guild_application_premium_subscription = 32
    guild_incident_alert_mode_enabled = 36
    guild_incident_alert_mode_disabled = 37
    guild_incident_report_raid = 38
    guild_incident_report_false_alarm = 39
    purchase_notification = 44
    poll_result = 46


class _VoiceRegionMeta(Enum.__class__):
    def _warn(self, label: str) -> None:
        warn_deprecated(
            label,
            instead="the region ID string or Guild.fetch_voice_regions()",
            since="2.9",
            removed="3.0",
            stacklevel=4,
        )

    def __getattribute__(cls, name: str) -> Any:
        members = super().__getattribute__("_enum_member_map_")
        if name in members:
            cls._warn(f"VoiceRegion.{name}")
        return super().__getattribute__(name)

    def __getitem__(cls, name: str) -> Any:
        member = super().__getitem__(name)
        cls._warn(f"VoiceRegion[{name!r}]")
        return member

    def __call__(cls, *args: Any, **kwargs: Any) -> Any:
        cls._warn(f"VoiceRegion({', '.join(map(repr, args))})")
        return super().__call__(*args, **kwargs)

    def __getattr__(cls, name: str) -> Any:
        if name.startswith("_"):
            raise AttributeError(name)
        cls._warn(f"VoiceRegion.{name}")
        return create_unknown_value(cls, name.replace("_", "-"))


@deprecated(
    "VoiceRegion is deprecated since version 2.9 and will be removed in version 3.0. "
    "Use Guild.fetch_voice_regions() to retrieve available regions as a list of VoiceServerRegion objects."
)
class VoiceRegion(Enum, metaclass=_VoiceRegionMeta):
    """
    Specifies the region a voice server belongs to.

    .. deprecated:: 2.9

        The list of voice regions is dynamic, so this enum is deprecated.
        Use :meth:`~discord.Guild.fetch_voice_regions` to retrieve available regions
        as a list of :class:`~discord.VoiceServerRegion` objects. This enum will be removed in version 3.0.

    Attributes
    ----------
    brazil:
        The Brazil region.
    hongkong:
        The Hong Kong region.
    india:
        The India region.
    japan:
        The Japan region.
    rotterdam:
        The Rotterdam region.
    singapore:
        The Singapore region.
    south_korea:
        The South Korea region.
    southafrica:
        The South Africa region.
    sydney:
        The Sydney region.
    us_central:
        The US Central region.
    us_east:
        The US East region.
    us_south:
        The US South region.
    us_west:
        The US West region.
    """

    brazil = "brazil"
    hongkong = "hongkong"
    india = "india"
    japan = "japan"
    rotterdam = "rotterdam"
    singapore = "singapore"
    south_korea = "south-korea"
    southafrica = "southafrica"
    sydney = "sydney"
    us_central = "us-central"
    us_east = "us-east"
    us_south = "us-south"
    us_west = "us-west"

    def __str__(self):
        return self.value


class SpeakingState(Enum):
    """
    Specifies a user's speaking state in a voice channel.
    
    Attributes
    ----------
    none:
        Not speaking.
    voice:
        Speaking using the voice chat.
    soundshare:
        Playing a soundboard sound.
    priority:
        Using the priority speaker permission.
    """

    none = 0
    voice = 1
    soundshare = 2
    priority = 4

    def __str__(self):
        return self.name

    def __int__(self):
        return self.value


class VerificationLevel(Enum, comparable=True):
    """
    Specifies a :class:`~discord.Guild`\'s verification level, which is the criteria in
    which a member must meet before being able to send messages to the guild.

    .. container:: operations

        .. versionadded:: 2.0

        .. describe:: x == y

            Checks if two verification levels are equal.
        .. describe:: x != y

            Checks if two verification levels are not equal.
        .. describe:: x > y

            Checks if a verification level is higher than another.
        .. describe:: x < y

            Checks if a verification level is lower than another.
        .. describe:: x >= y

            Checks if a verification level is higher or equal to another.
        .. describe:: x <= y

            Checks if a verification level is lower or equal to another.

    Attributes
    ----------
    none:
        No criteria set.
    low:
        Member must have a verified email on their Discord account.
    medium:
        Member must have a verified email and be registered on Discord for more
        than five minutes.
    high:
        Member must have a verified email, be registered on Discord for more
        than five minutes, and be a member of the guild itself for more than
        ten minutes.
    highest:
        Member must have a verified phone on their Discord account.
    """

    none = 0
    low = 1
    medium = 2
    high = 3
    highest = 4

    def __str__(self):
        return self.name


class SortOrder(Enum):
    """
    Used to represent the default sort order for posts in :class:`~discord.ForumChannel` and :class:`~discord.MediaChannel`.

    Attributes
    ----------
    latest_activity:
        Sort by latest activity.
    creation_date:
        Sort by post creation date.
    """

    latest_activity = 0
    creation_date = 1

    def __str__(self):
        return self.name


class ContentFilter(Enum, comparable=True):
    """
    Specifies a :class:`~discord.Guild`\'s explicit content filter, which is the machine
    learning algorithms that Discord uses to detect if an image contains
    pornography or otherwise explicit content.

    .. container:: operations

        .. versionadded:: 2.0

        .. describe:: x == y

            Checks if two content filter levels are equal.
        .. describe:: x != y

            Checks if two content filter levels are not equal.
        .. describe:: x > y

            Checks if a content filter level is higher than another.
        .. describe:: x < y

            Checks if a content filter level is lower than another.
        .. describe:: x >= y

            Checks if a content filter level is higher or equal to another.
        .. describe:: x <= y

            Checks if a content filter level is lower or equal to another.

    Attributes
    ----------
    disabled:
        The guild does not have the content filter enabled.
    no_role:
        The guild has the content filter enabled for members without a role.
    all_members:
        The guild has the content filter enabled for every member.
    """

    disabled = 0
    no_role = 1
    all_members = 2

    def __str__(self):
        return self.name


class Status(Enum):
    """
    Specifies a :class:`~discord.Member`\'s status.

    Attributes
    ----------
    online:
        The member is online.
    offline:
        The member is offline.
    idle:
        The member is idle.
    dnd:
        The member is "Do Not Disturb".
    do_not_disturb:
        An alias for :attr:`dnd`.
    invisible:
        The member is "invisible". In reality, this is only used in sending
        a presence in :meth:`~discord.Client.change_presence`. When you receive a
        user's presence this will be :attr:`offline` instead.
    streaming:
        The member is streaming.
    """

    online = "online"
    offline = "offline"
    idle = "idle"
    dnd = "dnd"
    do_not_disturb = "dnd"
    invisible = "invisible"
    streaming = "streaming"

    def __str__(self):
        return self.value


class NotificationLevel(Enum, comparable=True):
    """
    Specifies whether a :class:`~discord.Guild` has notifications on for all messages or mentions only by default.

    .. container:: operations

        .. versionadded:: 2.0

        .. describe:: x == y

            Checks if two notification levels are equal.
        .. describe:: x != y

            Checks if two notification levels are not equal.
        .. describe:: x > y

            Checks if a notification level is higher than another.
        .. describe:: x < y

            Checks if a notification level is lower than another.
        .. describe:: x >= y

            Checks if a notification level is higher or equal to another.
        .. describe:: x <= y

            Checks if a notification level is lower or equal to another.

    Attributes
    ----------
    all_messages:
        Members receive notifications for every message regardless of them being mentioned.
    only_mentions:
        Members receive notifications for messages they are mentioned in.
    """

    all_messages = 0
    only_mentions = 1


class AuditLogActionCategory(Enum):
    """
    Represents the category that the :class:`AuditLogAction` belongs to.

    This can be retrieved via :attr:`~discord.AuditLogEntry.category`.

    Attributes
    ----------
    create:
        The action is the creation of something.
    delete:
        The action is the deletion of something.
    update:
        The action is the update of something.
    """
    create = 1
    delete = 2
    update = 3


class AuditLogAction(Enum):
    """
    Represents the type of action being done for a :class:`~discord.AuditLogEntry`,
    which is retrievable via :meth:`~discord.Guild.audit_logs`.

    Attributes
    ----------
    guild_update:
        The guild has updated. Things that trigger this include:

        - Changing the guild vanity URL
        - Changing the guild invite splash
        - Changing the guild AFK channel or timeout
        - Changing the guild voice server region
        - Changing the guild icon, banner, or discovery splash
        - Changing the guild moderation settings
        - Changing things related to the guild widget

        When this is the action, the type of :attr:`~discord.AuditLogEntry.target` is
        the :class:`~discord.Guild`.

        Possible attributes for :class:`~discord.AuditLogDiff`:

        - :attr:`~discord.AuditLogDiff.afk_channel`
        - :attr:`~discord.AuditLogDiff.system_channel`
        - :attr:`~discord.AuditLogDiff.afk_timeout`
        - :attr:`~discord.AuditLogDiff.default_message_notifications`
        - :attr:`~discord.AuditLogDiff.explicit_content_filter`
        - :attr:`~discord.AuditLogDiff.mfa_level`
        - :attr:`~discord.AuditLogDiff.name`
        - :attr:`~discord.AuditLogDiff.owner`
        - :attr:`~discord.AuditLogDiff.splash`
        - :attr:`~discord.AuditLogDiff.discovery_splash`
        - :attr:`~discord.AuditLogDiff.icon`
        - :attr:`~discord.AuditLogDiff.banner`
        - :attr:`~discord.AuditLogDiff.vanity_url_code`

    channel_create:
        A new channel was created.

        When this is the action, the type of :attr:`~discord.AuditLogEntry.target` is
        either a :class:`~discord.abc.GuildChannel` or :class:`~discord.Object` with an ID.

        A more filled out object in the :class:`~discord.Object` case can be found
        by using :attr:`~discord.AuditLogEntry.after`.

        Possible attributes for :class:`~discord.AuditLogDiff`:

        - :attr:`~discord.AuditLogDiff.name`
        - :attr:`~discord.AuditLogDiff.type`
        - :attr:`~discord.AuditLogDiff.overwrites`

    channel_update:
        A channel was updated. Things that trigger this include:

        - The channel name or topic was changed
        - The channel bitrate was changed

        When this is the action, the type of :attr:`~discord.AuditLogEntry.target` is
        the :class:`~discord.abc.GuildChannel` or :class:`~discord.Object` with an ID.

        A more filled out object in the :class:`~discord.Object` case can be found
        by using :attr:`~discord.AuditLogEntry.after` or :attr:`~discord.AuditLogEntry.before`.

        Possible attributes for :class:`~discord.AuditLogDiff`:

        - :attr:`~discord.AuditLogDiff.name`
        - :attr:`~discord.AuditLogDiff.type`
        - :attr:`~discord.AuditLogDiff.position`
        - :attr:`~discord.AuditLogDiff.overwrites`
        - :attr:`~discord.AuditLogDiff.topic`
        - :attr:`~discord.AuditLogDiff.bitrate`
        - :attr:`~discord.AuditLogDiff.rtc_region`
        - :attr:`~discord.AuditLogDiff.video_quality_mode`
        - :attr:`~discord.AuditLogDiff.default_auto_archive_duration`

    channel_delete:
        A channel was deleted.

        When this is the action, the type of :attr:`~discord.AuditLogEntry.target` is
        an :class:`~discord.Object` with an ID.

        A more filled out object can be found by using the
        :attr:`~discord.AuditLogEntry.before` object.

        Possible attributes for :class:`~discord.AuditLogDiff`:

        - :attr:`~discord.AuditLogDiff.name`
        - :attr:`~discord.AuditLogDiff.type`
        - :attr:`~discord.AuditLogDiff.overwrites`

    overwrite_create:
        A channel permission overwrite was created.

        When this is the action, the type of :attr:`~discord.AuditLogEntry.target` is
        the :class:`~discord.abc.GuildChannel` or :class:`~discord.Object` with an ID.

        When this is the action, the type of :attr:`~discord.AuditLogEntry.extra` is
        either a :class:`~discord.Role` or :class:`~discord.Member`. If the object is not found
        then it is a :class:`~discord.Object` with an ID being filled, a name, and a
        ``type`` attribute set to either ``'role'`` or ``'member'`` to help
        dictate what type of ID it is.

        Possible attributes for :class:`~discord.AuditLogDiff`:

        - :attr:`~discord.AuditLogDiff.deny`
        - :attr:`~discord.AuditLogDiff.allow`
        - :attr:`~discord.AuditLogDiff.id`
        - :attr:`~discord.AuditLogDiff.type`

    overwrite_update:
        A channel permission overwrite was changed, this is typically
        when the permission values change.

        See :attr:`overwrite_create` for more information on how the
        :attr:`~discord.AuditLogEntry.target` and :attr:`~discord.AuditLogEntry.extra` fields
        are set.

        Possible attributes for :class:`~discord.AuditLogDiff`:

        - :attr:`~discord.AuditLogDiff.deny`
        - :attr:`~discord.AuditLogDiff.allow`
        - :attr:`~discord.AuditLogDiff.id`
        - :attr:`~discord.AuditLogDiff.type`

    overwrite_delete:
        A channel permission overwrite was deleted.

        See :attr:`overwrite_create` for more information on how the
        :attr:`~discord.AuditLogEntry.target` and :attr:`~discord.AuditLogEntry.extra` fields
        are set.

        Possible attributes for :class:`~discord.AuditLogDiff`:

        - :attr:`~discord.AuditLogDiff.deny`
        - :attr:`~discord.AuditLogDiff.allow`
        - :attr:`~discord.AuditLogDiff.id`
        - :attr:`~discord.AuditLogDiff.type`

    kick:
        A member was kicked.

        When this is the action, the type of :attr:`~discord.AuditLogEntry.target` is
        the :class:`~discord.User` who got kicked.

        When this is the action, :attr:`~discord.AuditLogEntry.changes` is empty.

    member_prune:
        A member prune was triggered.

        When this is the action, the type of :attr:`~discord.AuditLogEntry.target` is
        set to :obj:`None`.

        When this is the action, the type of :attr:`~discord.AuditLogEntry.extra` is
        set to an unspecified proxy object with two attributes:

        - ``delete_members_days``: An integer specifying how far the prune was.
        - ``members_removed``: An integer specifying how many members were removed.

        When this is the action, :attr:`~discord.AuditLogEntry.changes` is empty.

    ban:
        A member was banned.

        When this is the action, the type of :attr:`~discord.AuditLogEntry.target` is
        the :class:`~discord.User` who got banned.

        When this is the action, :attr:`~discord.AuditLogEntry.changes` is empty.

    unban:
        A member was unbanned.

        When this is the action, the type of :attr:`~discord.AuditLogEntry.target` is
        the :class:`~discord.User` who got unbanned.

        When this is the action, :attr:`~discord.AuditLogEntry.changes` is empty.

    member_update:
        A member has updated. This triggers in the following situations:

        - A nickname was changed
        - They were server muted or deafened (or it was undone)

        When this is the action, the type of :attr:`~discord.AuditLogEntry.target` is
        the :class:`~discord.Member` or :class:`~discord.User` who got updated.

        Possible attributes for :class:`~discord.AuditLogDiff`:

        - :attr:`~discord.AuditLogDiff.nick`
        - :attr:`~discord.AuditLogDiff.mute`
        - :attr:`~discord.AuditLogDiff.deaf`

    member_role_update:
        A member's role has been updated. This triggers when a member
        either gains a role or loses a role.

        When this is the action, the type of :attr:`~discord.AuditLogEntry.target` is
        the :class:`~discord.Member` or :class:`~discord.User` who got the role.

        Possible attributes for :class:`~discord.AuditLogDiff`:

        - :attr:`~discord.AuditLogDiff.roles`

    member_move:
        A member's voice channel has been updated. This triggers when a
        member is moved to a different voice channel.

        When this is the action, the type of :attr:`~discord.AuditLogEntry.extra` is
        set to an unspecified proxy object with two attributes:

        - ``channel``: A :class:`~discord.TextChannel` or :class:`~discord.Object` with the channel ID where the members were moved.
        - ``count``: An integer specifying how many members were moved.

        .. versionadded:: 1.3

    member_disconnect:
        A member's voice state has changed. This triggers when a
        member is force disconnected from voice.

        When this is the action, the type of :attr:`~discord.AuditLogEntry.extra` is
        set to an unspecified proxy object with one attribute:

        - ``count``: An integer specifying how many members were disconnected.

        .. versionadded:: 1.3

    bot_add:
        A bot was added to the guild.

        When this is the action, the type of :attr:`~discord.AuditLogEntry.target` is
        the :class:`~discord.Member` or :class:`~discord.User` which was added to the guild.

        .. versionadded:: 1.3

    role_create:
        A new role was created.

        When this is the action, the type of :attr:`~discord.AuditLogEntry.target` is
        the :class:`~discord.Role` or a :class:`~discord.Object` with the ID.

        Possible attributes for :class:`~discord.AuditLogDiff`:

        - :attr:`~discord.AuditLogDiff.colour`
        - :attr:`~discord.AuditLogDiff.mentionable`
        - :attr:`~discord.AuditLogDiff.hoist`
        - :attr:`~discord.AuditLogDiff.name`
        - :attr:`~discord.AuditLogDiff.permissions`

    role_update:
        A role was updated. This triggers in the following situations:

        - The name has changed
        - The permissions have changed
        - The colour has changed
        - Its hoist/mentionable state has changed

        When this is the action, the type of :attr:`~discord.AuditLogEntry.target` is
        the :class:`~discord.Role` or a :class:`~discord.Object` with the ID.

        Possible attributes for :class:`~discord.AuditLogDiff`:

        - :attr:`~discord.AuditLogDiff.colour`
        - :attr:`~discord.AuditLogDiff.mentionable`
        - :attr:`~discord.AuditLogDiff.hoist`
        - :attr:`~discord.AuditLogDiff.name`
        - :attr:`~discord.AuditLogDiff.permissions`

    role_delete:
        A role was deleted.

        When this is the action, the type of :attr:`~discord.AuditLogEntry.target` is
        the :class:`~discord.Role` or a :class:`~discord.Object` with the ID.

        Possible attributes for :class:`~discord.AuditLogDiff`:

        - :attr:`~discord.AuditLogDiff.colour`
        - :attr:`~discord.AuditLogDiff.mentionable`
        - :attr:`~discord.AuditLogDiff.hoist`
        - :attr:`~discord.AuditLogDiff.name`
        - :attr:`~discord.AuditLogDiff.permissions`

    invite_create:
        An invite was created.

        When this is the action, the type of :attr:`~discord.AuditLogEntry.target` is
        the :class:`~discord.Invite` that was created.

        Possible attributes for :class:`~discord.AuditLogDiff`:

        - :attr:`~discord.AuditLogDiff.max_age`
        - :attr:`~discord.AuditLogDiff.code`
        - :attr:`~discord.AuditLogDiff.temporary`
        - :attr:`~discord.AuditLogDiff.inviter`
        - :attr:`~discord.AuditLogDiff.channel`
        - :attr:`~discord.AuditLogDiff.uses`
        - :attr:`~discord.AuditLogDiff.max_uses`

    invite_update:
        An invite was updated.

        When this is the action, the type of :attr:`~discord.AuditLogEntry.target` is
        the :class:`~discord.Invite` that was updated.

    invite_delete:
        An invite was deleted.

        When this is the action, the type of :attr:`~discord.AuditLogEntry.target` is
        the :class:`~discord.Invite` that was deleted.

        Possible attributes for :class:`~discord.AuditLogDiff`:

        - :attr:`~discord.AuditLogDiff.max_age`
        - :attr:`~discord.AuditLogDiff.code`
        - :attr:`~discord.AuditLogDiff.temporary`
        - :attr:`~discord.AuditLogDiff.inviter`
        - :attr:`~discord.AuditLogDiff.channel`
        - :attr:`~discord.AuditLogDiff.uses`
        - :attr:`~discord.AuditLogDiff.max_uses`

    webhook_create:
        A webhook was created.

        When this is the action, the type of :attr:`~discord.AuditLogEntry.target` is
        the :class:`~discord.Object` with the webhook ID.

        Possible attributes for :class:`~discord.AuditLogDiff`:

        - :attr:`~discord.AuditLogDiff.channel`
        - :attr:`~discord.AuditLogDiff.name`
        - :attr:`~discord.AuditLogDiff.type` (always set to ``1`` if so)

    webhook_update:
        A webhook was updated. This trigger in the following situations:

        - The webhook name changed
        - The webhook channel changed

        When this is the action, the type of :attr:`~discord.AuditLogEntry.target` is
        the :class:`~discord.Object` with the webhook ID.

        Possible attributes for :class:`~discord.AuditLogDiff`:

        - :attr:`~discord.AuditLogDiff.channel`
        - :attr:`~discord.AuditLogDiff.name`
        - :attr:`~discord.AuditLogDiff.avatar`

    webhook_delete:
        A webhook was deleted.

        When this is the action, the type of :attr:`~discord.AuditLogEntry.target` is
        the :class:`~discord.Object` with the webhook ID.

        Possible attributes for :class:`~discord.AuditLogDiff`:

        - :attr:`~discord.AuditLogDiff.channel`
        - :attr:`~discord.AuditLogDiff.name`
        - :attr:`~discord.AuditLogDiff.type` (always set to ``1`` if so)

    emoji_create:
        An emoji was created.

        When this is the action, the type of :attr:`~discord.AuditLogEntry.target` is
        the :class:`~discord.GuildEmoji` or :class:`~discord.Object` with the emoji ID.

        Possible attributes for :class:`~discord.AuditLogDiff`:

        - :attr:`~discord.AuditLogDiff.name`

    emoji_update:
        An emoji was updated. This triggers when the name has changed.

        When this is the action, the type of :attr:`~discord.AuditLogEntry.target` is
        the :class:`~discord.GuildEmoji` or :class:`~discord.Object` with the emoji ID.

        Possible attributes for :class:`~discord.AuditLogDiff`:

        - :attr:`~discord.AuditLogDiff.name`

    emoji_delete:
        An emoji was deleted.

        When this is the action, the type of :attr:`~discord.AuditLogEntry.target` is
        the :class:`~discord.Object` with the emoji ID.

        Possible attributes for :class:`~discord.AuditLogDiff`:

        - :attr:`~discord.AuditLogDiff.name`

    message_delete:
        A message was deleted by a moderator. Note that this
        only triggers if the message was deleted by someone other than the author.

        When this is the action, the type of :attr:`~discord.AuditLogEntry.target` is
        the :class:`~discord.Member` or :class:`~discord.User` who had their message deleted.

        When this is the action, the type of :attr:`~discord.AuditLogEntry.extra` is
        set to an unspecified proxy object with two attributes:

        - ``count``: An integer specifying how many messages were deleted.
        - ``channel``: A :class:`~discord.TextChannel` or :class:`~discord.Object` with the channel ID where the message got deleted.

    message_bulk_delete:
        Messages were bulk deleted by a moderator.

        When this is the action, the type of :attr:`~discord.AuditLogEntry.target` is
        the :class:`~discord.TextChannel` or :class:`~discord.Object` with the ID of the channel that was purged.

        When this is the action, the type of :attr:`~discord.AuditLogEntry.extra` is
        set to an unspecified proxy object with one attribute:

        - ``count``: An integer specifying how many messages were deleted.

        .. versionadded:: 1.3

    message_pin:
        A message was pinned in a channel.

        When this is the action, the type of :attr:`~discord.AuditLogEntry.target` is
        the :class:`~discord.Member` or :class:`~discord.User` who had their message pinned.

        When this is the action, the type of :attr:`~discord.AuditLogEntry.extra` is
        set to an unspecified proxy object with two attributes:

        - ``channel``: A :class:`~discord.TextChannel` or :class:`~discord.Object` with the channel ID where the message was pinned.
        - ``message_id``: the ID of the message which was pinned.

        .. versionadded:: 1.3

    message_unpin:
        A message was unpinned in a channel.

        When this is the action, the type of :attr:`~discord.AuditLogEntry.target` is
        the :class:`~discord.Member` or :class:`~discord.User` who had their message unpinned.

        When this is the action, the type of :attr:`~discord.AuditLogEntry.extra` is
        set to an unspecified proxy object with two attributes:

        - ``channel``: A :class:`~discord.TextChannel` or :class:`~discord.Object` with the channel ID where the message was unpinned.
        - ``message_id``: the ID of the message which was unpinned.

        .. versionadded:: 1.3

    integration_create:
        A guild integration was created.

        When this is the action, the type of :attr:`~discord.AuditLogEntry.target` is
        the :class:`~discord.Object` with the integration ID of the integration which was created.

        .. versionadded:: 1.3

    integration_update:
        A guild integration was updated.

        When this is the action, the type of :attr:`~discord.AuditLogEntry.target` is
        the :class:`~discord.Object` with the integration ID of the integration which was updated.

        .. versionadded:: 1.3

    integration_delete:
        A guild integration was deleted.

        When this is the action, the type of :attr:`~discord.AuditLogEntry.target` is
        the :class:`~discord.Object` with the integration ID of the integration which was deleted.

        .. versionadded:: 1.3

    stage_instance_create:
        A stage instance was started.

        When this is the action, the type of :attr:`~discord.AuditLogEntry.target` is
        the :class:`~discord.StageInstance` or :class:`~discord.Object` with the ID of the stage
        instance which was created.

        Possible attributes for :class:`~discord.AuditLogDiff`:

        - :attr:`~discord.AuditLogDiff.topic`
        - :attr:`~discord.AuditLogDiff.privacy_level`

        .. versionadded:: 2.0

    stage_instance_update:
        A stage instance was updated.

        When this is the action, the type of :attr:`~discord.AuditLogEntry.target` is
        the :class:`~discord.StageInstance` or :class:`~discord.Object` with the ID of the stage
        instance which was updated.

        Possible attributes for :class:`~discord.AuditLogDiff`:

        - :attr:`~discord.AuditLogDiff.topic`
        - :attr:`~discord.AuditLogDiff.privacy_level`

        .. versionadded:: 2.0

    stage_instance_delete:
        A stage instance was ended.

        .. versionadded:: 2.0

    sticker_create:
        A sticker was created.

        When this is the action, the type of :attr:`~discord.AuditLogEntry.target` is
        the :class:`~discord.GuildSticker` or :class:`~discord.Object` with the ID of the sticker
        which was updated.

        Possible attributes for :class:`~discord.AuditLogDiff`:

        - :attr:`~discord.AuditLogDiff.name`
        - :attr:`~discord.AuditLogDiff.emoji`
        - :attr:`~discord.AuditLogDiff.type`
        - :attr:`~discord.AuditLogDiff.format_type`
        - :attr:`~discord.AuditLogDiff.description`
        - :attr:`~discord.AuditLogDiff.available`

        .. versionadded:: 2.0

    sticker_update:
        A sticker was updated.

        When this is the action, the type of :attr:`~discord.AuditLogEntry.target` is
        the :class:`~discord.GuildSticker` or :class:`~discord.Object` with the ID of the sticker
        which was updated.

        Possible attributes for :class:`~discord.AuditLogDiff`:

        - :attr:`~discord.AuditLogDiff.name`
        - :attr:`~discord.AuditLogDiff.emoji`
        - :attr:`~discord.AuditLogDiff.type`
        - :attr:`~discord.AuditLogDiff.format_type`
        - :attr:`~discord.AuditLogDiff.description`
        - :attr:`~discord.AuditLogDiff.available`

        .. versionadded:: 2.0

    sticker_delete:
        A sticker was deleted.

        When this is the action, the type of :attr:`~discord.AuditLogEntry.target` is
        the :class:`~discord.GuildSticker` or :class:`~discord.Object` with the ID of the sticker
        which was updated.

        Possible attributes for :class:`~discord.AuditLogDiff`:

        - :attr:`~discord.AuditLogDiff.name`
        - :attr:`~discord.AuditLogDiff.emoji`
        - :attr:`~discord.AuditLogDiff.type`
        - :attr:`~discord.AuditLogDiff.format_type`
        - :attr:`~discord.AuditLogDiff.description`
        - :attr:`~discord.AuditLogDiff.available`

        .. versionadded:: 2.0

    scheduled_event_create:
        A scheduled event was created.

        When this is the action, the type of :attr:`~discord.AuditLogEntry.target` is
        the :class:`~discord.ScheduledEvent` or :class:`~discord.Object` with the ID of the thread which
        was deleted.

        Possible attributes for :class:`~discord.AuditLogDiff`:

        - :attr:`~discord.AuditLogDiff.name`
        - :attr:`~discord.AuditLogDiff.description`
        - :attr:`~discord.AuditLogDiff.channel`
        - :attr:`~discord.AuditLogDiff.privacy_level`
        - :attr:`~discord.ScheduledEvent.location`
        - :attr:`~discord.ScheduledEvent.status`
        - :attr:`~discord.ScheduledEventLocation.type`
        - :attr:`~discord.ScheduledEvent.image`

        .. versionadded:: 2.0

    scheduled_event_update:
        A scheduled event was updated.

        When this is the action, the type of :attr:`~discord.AuditLogEntry.target` is
        the :class:`~discord.ScheduledEvent` or :class:`~discord.Object` with the ID of the thread which
        was deleted.

        Possible attributes for :class:`~discord.AuditLogDiff`:

        - :attr:`~discord.AuditLogDiff.name`
        - :attr:`~discord.AuditLogDiff.description`
        - :attr:`~discord.AuditLogDiff.channel`
        - :attr:`~discord.AuditLogDiff.privacy_level`
        - :attr:`~discord.ScheduledEvent.location`
        - :attr:`~discord.ScheduledEvent.status`
        - :attr:`~discord.ScheduledEventLocation.type`
        - :attr:`~discord.ScheduledEvent.image`

        .. versionadded:: 2.0

    scheduled_event_delete:
        A scheduled event was deleted.

        When this is the action, the type of :attr:`~discord.AuditLogEntry.target` is
        the :class:`~discord.ScheduledEvent` or :class:`~discord.Object` with the ID of the thread which
        was deleted.

        Possible attributes for :class:`~discord.AuditLogDiff`:

        - :attr:`~discord.AuditLogDiff.name`
        - :attr:`~discord.AuditLogDiff.description`
        - :attr:`~discord.AuditLogDiff.channel`
        - :attr:`~discord.AuditLogDiff.privacy_level`
        - :attr:`~discord.ScheduledEvent.location`
        - :attr:`~discord.ScheduledEvent.status`
        - :attr:`~discord.ScheduledEventLocation.type`
        - :attr:`~discord.ScheduledEvent.image`

        .. versionadded:: 2.0

    thread_create:
        A thread was created.

        When this is the action, the type of :attr:`~discord.AuditLogEntry.target` is
        the :class:`~discord.Thread` or :class:`~discord.Object` with the ID of the thread which
        was created.

        Possible attributes for :class:`~discord.AuditLogDiff`:

        - :attr:`~discord.AuditLogDiff.name`
        - :attr:`~discord.AuditLogDiff.archived`
        - :attr:`~discord.AuditLogDiff.locked`
        - :attr:`~discord.AuditLogDiff.auto_archive_duration`
        - :attr:`~discord.AuditLogDiff.invitable`

        .. versionadded:: 2.0

    thread_update:
        A thread was updated.

        When this is the action, the type of :attr:`~discord.AuditLogEntry.target` is
        the :class:`~discord.Thread` or :class:`~discord.Object` with the ID of the thread which
        was updated.

        Possible attributes for :class:`~discord.AuditLogDiff`:

        - :attr:`~discord.AuditLogDiff.name`
        - :attr:`~discord.AuditLogDiff.archived`
        - :attr:`~discord.AuditLogDiff.locked`
        - :attr:`~discord.AuditLogDiff.auto_archive_duration`
        - :attr:`~discord.AuditLogDiff.invitable`

        .. versionadded:: 2.0

    thread_delete:
        A thread was deleted.

        When this is the action, the type of :attr:`~discord.AuditLogEntry.target` is
        the :class:`~discord.Thread` or :class:`~discord.Object` with the ID of the thread which
        was deleted.

        Possible attributes for :class:`~discord.AuditLogDiff`:

        - :attr:`~discord.AuditLogDiff.name`
        - :attr:`~discord.AuditLogDiff.archived`
        - :attr:`~discord.AuditLogDiff.locked`
        - :attr:`~discord.AuditLogDiff.auto_archive_duration`
        - :attr:`~discord.AuditLogDiff.invitable`

        .. versionadded:: 2.0

    application_command_permission_update:
        An application command's permissions were updated.

        When this is the action, the type of :attr:`~discord.AuditLogEntry.target` is
        an :class:`~discord.Object` with the ID of the command that
        had it's permissions edited.

        Possible attributes for :class:`~discord.AuditLogDiff`:

        - :attr:`~discord.AuditLogDiff.command_id`

        .. versionadded:: 2.0

    auto_moderation_rule_create:
        A guild auto moderation rule was created.

        Possible attributes for :class:`~discord.AuditLogDiff`:

        - :attr:`~discord.AuditLogDiff.name`
        - :attr:`~discord.AuditLogDiff.enabled`
        - :attr:`~discord.AuditLogDiff.trigger_type`
        - :attr:`~discord.AuditLogDiff.event_type`
        - :attr:`~discord.AuditLogDiff.trigger_metadata`
        - :attr:`~discord.AuditLogDiff.actions`
        - :attr:`~discord.AuditLogDiff.exempt_roles`
        - :attr:`~discord.AuditLogDiff.exempt_channels`

        .. versionadded:: 2.5

    auto_moderation_rule_update:
        A guild auto moderation rule was updated.

        Possible attributes for :class:`~discord.AuditLogDiff`:

        - :attr:`~discord.AuditLogDiff.name`
        - :attr:`~discord.AuditLogDiff.enabled`
        - :attr:`~discord.AuditLogDiff.trigger_type`
        - :attr:`~discord.AuditLogDiff.trigger_metadata`
        - :attr:`~discord.AuditLogDiff.actions`
        - :attr:`~discord.AuditLogDiff.exempt_roles`
        - :attr:`~discord.AuditLogDiff.exempt_channels`

        .. versionadded:: 2.5

    auto_moderation_rule_delete:
        A guild auto moderation rule was deleted.

        Possible attributes for :class:`~discord.AuditLogDiff`:

        - :attr:`~discord.AuditLogDiff.name`
        - :attr:`~discord.AuditLogDiff.enabled`
        - :attr:`~discord.AuditLogDiff.trigger_type`
        - :attr:`~discord.AuditLogDiff.event_type`
        - :attr:`~discord.AuditLogDiff.trigger_metadata`
        - :attr:`~discord.AuditLogDiff.actions`
        - :attr:`~discord.AuditLogDiff.exempt_roles`
        - :attr:`~discord.AuditLogDiff.exempt_channels`

        .. versionadded:: 2.5

    auto_moderation_block_message:
        A message was blocked by auto moderation.

        .. versionadded:: 2.5

    auto_moderation_flag_to_channel:
        A message was flagged by auto moderation.

        .. versionadded:: 2.5

    auto_moderation_user_communication_disabled:
        A member was timed out by auto moderation.

        .. versionadded:: 2.5

    creator_monetization_request_created:
        A creator monetization request was created.

        .. versionadded:: 2.5

    creator_monetization_terms_accepted:
        The creator monetization terms were accepted.

        .. versionadded:: 2.5

    voice_channel_status_update:
        A voice channel status was updated.

        When this is the action, the type of :attr:`~discord.AuditLogEntry.target` is
        the :class:`~discord.VoiceChannel` or :class:`~discord.Object` with the ID of the voice
        channel which was updated.

        Possible attributes for :class:`~discord.AuditLogDiff`:

        - :attr:`~discord.AuditLogDiff.status`

        .. versionadded:: 2.5

    voice_channel_status_delete:
        A voice channel status was deleted.

        When this is the action, the type of :attr:`~discord.AuditLogEntry.target` is
        the :class:`~discord.VoiceChannel` or :class:`~discord.Object` with the ID of the voice
        channel which was updated.

        Possible attributes for :class:`~discord.AuditLogDiff`:

        - :attr:`~discord.AuditLogDiff.status`

        .. versionadded:: 2.5
    """

    guild_update = 1
    channel_create = 10
    channel_update = 11
    channel_delete = 12
    overwrite_create = 13
    overwrite_update = 14
    overwrite_delete = 15
    channel_position_update = 16
    kick = 20
    member_prune = 21
    ban = 22
    unban = 23
    member_update = 24
    member_role_update = 25
    member_move = 26
    member_disconnect = 27
    bot_add = 28
    role_create = 30
    role_update = 31
    role_delete = 32
    role_position_update = 33
    invite_create = 40
    invite_update = 41
    invite_delete = 42
    webhook_create = 50
    webhook_update = 51
    webhook_delete = 52
    emoji_create = 60
    emoji_update = 61
    emoji_delete = 62
    message_delete = 72
    message_bulk_delete = 73
    message_pin = 74
    message_unpin = 75
    integration_create = 80
    integration_update = 81
    integration_delete = 82
    stage_instance_create = 83
    stage_instance_update = 84
    stage_instance_delete = 85
    sticker_create = 90
    sticker_update = 91
    sticker_delete = 92
    scheduled_event_create = 100
    scheduled_event_update = 101
    scheduled_event_delete = 102
    thread_create = 110
    thread_update = 111
    thread_delete = 112
    application_command_permission_update = 121
    auto_moderation_rule_create = 140
    auto_moderation_rule_update = 141
    auto_moderation_rule_delete = 142
    auto_moderation_block_message = 143
    auto_moderation_flag_to_channel = 144
    auto_moderation_user_communication_disabled = 145
    creator_monetization_request_created = 150
    creator_monetization_terms_accepted = 151
    onboarding_question_create = 163
    onboarding_question_update = 164
    onboarding_update = 167
    server_guide_create = 190
    server_guide_update = 191
    voice_channel_status_update = 192
    voice_channel_status_delete = 193

    @property
    def category(self) -> AuditLogActionCategory | None:
        lookup: dict[AuditLogAction, AuditLogActionCategory | None] = {
            AuditLogAction.guild_update: AuditLogActionCategory.update,
            AuditLogAction.channel_create: AuditLogActionCategory.create,
            AuditLogAction.channel_update: AuditLogActionCategory.update,
            AuditLogAction.channel_delete: AuditLogActionCategory.delete,
            AuditLogAction.overwrite_create: AuditLogActionCategory.create,
            AuditLogAction.overwrite_update: AuditLogActionCategory.update,
            AuditLogAction.overwrite_delete: AuditLogActionCategory.delete,
            AuditLogAction.channel_position_update: AuditLogActionCategory.update,
            AuditLogAction.kick: None,
            AuditLogAction.member_prune: None,
            AuditLogAction.ban: None,
            AuditLogAction.unban: None,
            AuditLogAction.member_update: AuditLogActionCategory.update,
            AuditLogAction.member_role_update: AuditLogActionCategory.update,
            AuditLogAction.member_move: None,
            AuditLogAction.member_disconnect: None,
            AuditLogAction.bot_add: None,
            AuditLogAction.role_create: AuditLogActionCategory.create,
            AuditLogAction.role_update: AuditLogActionCategory.update,
            AuditLogAction.role_delete: AuditLogActionCategory.delete,
            AuditLogAction.role_position_update: AuditLogActionCategory.update,
            AuditLogAction.invite_create: AuditLogActionCategory.create,
            AuditLogAction.invite_update: AuditLogActionCategory.update,
            AuditLogAction.invite_delete: AuditLogActionCategory.delete,
            AuditLogAction.webhook_create: AuditLogActionCategory.create,
            AuditLogAction.webhook_update: AuditLogActionCategory.update,
            AuditLogAction.webhook_delete: AuditLogActionCategory.delete,
            AuditLogAction.emoji_create: AuditLogActionCategory.create,
            AuditLogAction.emoji_update: AuditLogActionCategory.update,
            AuditLogAction.emoji_delete: AuditLogActionCategory.delete,
            AuditLogAction.message_delete: AuditLogActionCategory.delete,
            AuditLogAction.message_bulk_delete: AuditLogActionCategory.delete,
            AuditLogAction.message_pin: None,
            AuditLogAction.message_unpin: None,
            AuditLogAction.integration_create: AuditLogActionCategory.create,
            AuditLogAction.integration_update: AuditLogActionCategory.update,
            AuditLogAction.integration_delete: AuditLogActionCategory.delete,
            AuditLogAction.stage_instance_create: AuditLogActionCategory.create,
            AuditLogAction.stage_instance_update: AuditLogActionCategory.update,
            AuditLogAction.stage_instance_delete: AuditLogActionCategory.delete,
            AuditLogAction.sticker_create: AuditLogActionCategory.create,
            AuditLogAction.sticker_update: AuditLogActionCategory.update,
            AuditLogAction.sticker_delete: AuditLogActionCategory.delete,
            AuditLogAction.scheduled_event_create: AuditLogActionCategory.create,
            AuditLogAction.scheduled_event_update: AuditLogActionCategory.update,
            AuditLogAction.scheduled_event_delete: AuditLogActionCategory.delete,
            AuditLogAction.thread_create: AuditLogActionCategory.create,
            AuditLogAction.thread_update: AuditLogActionCategory.update,
            AuditLogAction.thread_delete: AuditLogActionCategory.delete,
            AuditLogAction.application_command_permission_update: (
                AuditLogActionCategory.update
            ),
            AuditLogAction.auto_moderation_rule_create: AuditLogActionCategory.create,
            AuditLogAction.auto_moderation_rule_update: AuditLogActionCategory.update,
            AuditLogAction.auto_moderation_rule_delete: AuditLogActionCategory.delete,
            AuditLogAction.auto_moderation_block_message: None,
            AuditLogAction.auto_moderation_flag_to_channel: None,
            AuditLogAction.auto_moderation_user_communication_disabled: None,
            AuditLogAction.creator_monetization_request_created: None,
            AuditLogAction.creator_monetization_terms_accepted: None,
            AuditLogAction.onboarding_question_create: AuditLogActionCategory.create,
            AuditLogAction.onboarding_question_update: AuditLogActionCategory.update,
            AuditLogAction.onboarding_update: AuditLogActionCategory.update,
            AuditLogAction.server_guide_create: AuditLogActionCategory.create,
            AuditLogAction.server_guide_update: AuditLogActionCategory.update,
            AuditLogAction.voice_channel_status_update: AuditLogActionCategory.update,
            AuditLogAction.voice_channel_status_delete: AuditLogActionCategory.delete,
        }
        return lookup[self]

    @property
    def target_type(self) -> str | None:
        v = self.value
        if v == -1:
            return "all"
        elif v < 10:
            return "guild"
        elif v < 20:
            return "channel"
        elif v < 30:
            return "user"
        elif v < 40:
            return "role"
        elif v < 50:
            return "invite"
        elif v < 60:
            return "webhook"
        elif v < 70:
            return "emoji"
        elif v == 73:
            return "channel"
        elif v < 80:
            return "message"
        elif v < 83:
            return "integration"
        elif v < 90:
            return "stage_instance"
        elif v < 93:
            return "sticker"
        elif v < 103:
            return "scheduled_event"
        elif v < 113:
            return "thread"
        elif v < 122:
            return "application_command_permission"
        elif v < 146:
            return "auto_moderation_rule"
        elif v < 152:
            return "monetization"
        elif v < 168:
            return "onboarding"
        elif v < 192:
            return "server_guide"
        elif v < 194:
            return "voice_channel_status"


class UserFlags(Enum):
    """
    Represents Discord User flags.

    Attributes
    ----------
    staff:
        The user is a Discord Employee.
    partner:
        The user is a Discord Partner.
    hypesquad:
        The user is a HypeSquad Events member.
    bug_hunter:
        The user is a Bug Hunter.
    mfa_sms:
        The user has SMS recovery for Multi Factor Authentication enabled.
    premium_promo_dismissed:
        The user has dismissed the Discord Nitro promotion.
    hypesquad_bravery:
        The user is a HypeSquad Bravery member.
    hypesquad_brilliance:
        The user is a HypeSquad Brilliance member.
    hypesquad_balance:
        The user is a HypeSquad Balance member.
    early_supporter:
        The user is an Early Supporter.
    team_user:
        The user is a Team User.
    partner_or_verification_application:
        Relates to partner/verification applications.
    system:
        The user is a system user (i.e. represents Discord officially).
    has_unread_urgent_messages:
        The user has an unread system message.
    bug_hunter_level_2:
        The user is a Bug Hunter Level 2.
    underage_deleted:
        The user was deleted for being underage.
    verified_bot:
        The user is a Verified Bot.
    verified_bot_developer:
        The user is an Early Verified Bot Developer.
    discord_certified_moderator:
        The user is a Moderator Programs Alumni.
    bot_http_interactions:
        The bot has set an interactions endpoint url.
    spammer:
        The user is disabled for being a spammer.
    active_developer:
        The user is an Active Developer.
    """

    staff = 1
    partner = 2
    hypesquad = 4
    bug_hunter = 8
    mfa_sms = 16
    premium_promo_dismissed = 32
    hypesquad_bravery = 64
    hypesquad_brilliance = 128
    hypesquad_balance = 256
    early_supporter = 512
    team_user = 1024
    partner_or_verification_application = 2048
    system = 4096
    has_unread_urgent_messages = 8192
    bug_hunter_level_2 = 16384
    underage_deleted = 32768
    verified_bot = 65536
    verified_bot_developer = 131072
    discord_certified_moderator = 262144
    bot_http_interactions = 524288
    spammer = 1048576
    active_developer = 4194304


class ActivityType(Enum):
    """
    Specifies the type of :class:`~discord.Activity`. This is used to check how to
    interpret the activity itself.

    Attributes
    ----------
    unknown:
        An unknown activity type. This should generally not happen.
    playing:
        A "Playing" activity type.
    streaming:
        A "Streaming" activity type.
    listening:
        A "Listening" activity type.
    watching:
        A "Watching" activity type.
    custom:
        A custom activity type.
    competing:
        A competing activity type.
    """

    unknown = -1
    playing = 0
    streaming = 1
    listening = 2
    watching = 3
    custom = 4
    competing = 5

    def __int__(self):
        return self.value


class TeamMembershipState(Enum):
    """
    Represents the membership state of a team member retrieved through :func:`~discord.Client.application_info`.

    Attributes
    ----------
    invited:
        Represents an invited member.
    accepted:
        Represents a member currently in the team.
    """

    invited = 1
    accepted = 2


class TeamRole(Enum):
    """
    Represents a app team role.

    .. versionadded:: 2.8

    Attributes
    ----------
    owner:
        Represents the team owner role.
    admin:
        Represents the team admin role.
    developer:
        Represents the team developer role.
    read_only:
        Represents the team read only role.
    """

    owner = "owner"
    admin = "admin"
    developer = "developer"
    read_only = "read_only"


class WebhookType(Enum):
    """
    Represents the type of webhook that can be received.

    Attributes
    ----------
    incoming:
        Represents a webhook that can post messages to channels with a token.
    channel_follower:
        Represents a webhook that is internally managed by Discord, used for following channels.
    application:
        Represents a webhook that is used for interactions or applications.

        .. versionadded:: 2.0
    """

    incoming = 1
    channel_follower = 2
    application = 3


class ExpireBehaviour(Enum):
    """
    Represents the behaviour the :class:`~discord.Integration` should perform
    when a user's subscription has finished.

    There is an alias for this called ``ExpireBehavior``.

    Attributes
    ----------
    remove_role:
        This will remove the :attr:`~discord.StreamIntegration.role` from the user
        when their subscription is finished.
    kick:
        This will kick the user when their subscription is finished.
    """

    remove_role = 0
    kick = 1


ExpireBehavior = ExpireBehaviour


class StickerType(Enum):
    """
    Represents the type of sticker.

    .. versionadded:: 2.0

    Attributes
    ----------
    standard:
        Represents a standard sticker that all Nitro users can use.
    guild:
        Represents a custom sticker created in a guild.
    """

    standard = 1
    guild = 2


class StickerFormatType(Enum):
    """
    Represents the type of sticker images.

    Attributes
    ----------
    png:
        Represents a sticker with a png image.
    apng:
        Represents a sticker with an apng image.
    lottie:
        Represents a sticker with a lottie image.
    gif:
        Represents a sticker with a gif image.

        .. versionadded:: 2.4
    """

    png = 1
    apng = 2
    lottie = 3
    gif = 4

    @property
    def file_extension(self) -> str:
        lookup: dict[StickerFormatType, str] = {
            StickerFormatType.png: "png",
            StickerFormatType.apng: "png",
            StickerFormatType.lottie: "json",
            StickerFormatType.gif: "gif",
        }
        return lookup.get(self, "png")


class InviteTarget(Enum):
    """
    Represents the invite type for voice channel invites.

    .. versionadded:: 2.0

    Attributes
    ----------
    unknown:
        The invite doesn't target anyone or anything.
    stream:
        A stream invite that targets a user.
    embedded_application:
        A invite that targets an embedded application.
    """

    unknown = 0
    stream = 1
    embedded_application = 2


class InteractionType(Enum):
    """
    Specifies the type of :class:`~discord.Interaction`.

    .. versionadded:: 2.0

    Attributes
    ----------
    ping:
        Represents Discord pinging to see if the interaction response server is alive.
    application_command:
        Represents a slash command interaction.
    component:
        Represents a component-based interaction, i.e. using the Discord Bot UI Kit.
    auto_complete:
        Represents a autocomplete interaction for slash commands.
    modal_submit:
        Represents a modal-based interaction.
    """

    ping = 1
    application_command = 2
    component = 3
    auto_complete = 4
    modal_submit = 5


class InteractionResponseType(Enum):
    """
    Specifies the response type for the interaction.

    .. versionadded:: 2.0

    Attributes
    ----------
    pong:
        Pongs the interaction when given a ping.

        See also :meth:`~discord.InteractionResponse.pong`
    channel_message:
        Respond to the interaction with a message.

        See also :meth:`~discord.InteractionResponse.send_message`
    deferred_channel_message:
        Responds to the interaction with a message at a later time.

        See also :meth:`~discord.InteractionResponse.defer`
    deferred_message_update:
        Acknowledges the component interaction with a promise that
        the message will update later (though there is no need to actually update the message).

        See also :meth:`~discord.InteractionResponse.defer`
    message_update:
        Responds to the interaction by editing the message.

        See also :meth:`~discord.InteractionResponse.edit_message`
    auto_complete_result:
        Responds to the interaction by sending the autocomplete choices.

        See also :meth:`~discord.InteractionResponse.send_autocomplete_result`
    modal:
        Responds to the interaction by sending a modal dialog.

        See also :meth:`~discord.InteractionResponse.send_modal`
    """

    pong = 1
    channel_message = 4  # (with source)
    deferred_channel_message = 5  # (with source)
    deferred_message_update = 6  # for components
    message_update = 7  # for components
    auto_complete_result = 8  # for autocomplete interactions
    modal = 9  # for modal dialogs
    premium_required = 10


class VideoQualityMode(Enum):
    """
    Represents the camera video quality mode for voice channel participants.

    .. versionadded:: 2.0

    Attributes
    ----------
    auto:
        Represents auto camera video quality.
    full:
        Represents full camera video quality.
    """

    auto = 1
    full = 2

    def __int__(self):
        return self.value


class ComponentType(Enum):
    """
    Represents the component type of a component.

    .. versionadded:: 2.0

    Attributes
    ----------
    action_row:
        Represents the group component which holds different components in a row.
    button:
        Represents a button component.
    select:
        Represents a string select component.

        .. deprecated:: 2.3
            Use :attr:`string_select` instead.
    string_select:
        Represents a string select component.
    input_text:
        Represents an input_text component.
    user_select:
        Represents a user select component.
    role_select:
        Represents a role select component.
    mentionable_select:
        Represents a mentionable select component.
    channel_select:
        Represents a channel select component.
    section:
        Represents a section component.
    text_display:
        Represents a text display component.
    thumbnail:
        Represents a thumbnail component.
    media_gallery:
        Represents a media gallery component.
    file:
        Represents a file component.
    separator:
        Represents a separator component.
    content_inventory_entry:
        Represents a content inventory entry component.
    container:
        Represents a container component.
    label:
        Represents a label component.
    file_upload:
        Represents a file upload component.
    radio_group:
        Represents a radio group component.
    checkbox_group:
        Represents a checkbox group component.
    checkbox:
        Represents a checkbox component.
    """

    action_row = 1
    button = 2
    string_select = 3
    select = string_select  # (deprecated) alias for string_select
    input_text = 4
    user_select = 5
    role_select = 6
    mentionable_select = 7
    channel_select = 8
    section = 9
    text_display = 10
    thumbnail = 11
    media_gallery = 12
    file = 13
    separator = 14
    content_inventory_entry = 16
    container = 17
    label = 18
    file_upload = 19
    radio_group = 21
    checkbox_group = 22
    checkbox = 23

    def __int__(self):
        return self.value


class ButtonStyle(Enum):
    """
    Represents the style of the button component.

    .. versionadded:: 2.0

    Attributes
    ----------
    primary:
        Represents a blurple button for the primary action.
    secondary:
        Represents a grey button for the secondary action.
    success:
        Represents a green button for a successful action.
    danger:
        Represents a red button for a dangerous action.
    link:
        Represents a link button.
    premium:
        Represents a premium button.
    blurple:
        An alias for :attr:`primary`.
    grey:
        An alias for :attr:`secondary`.
    gray:
        An alias for :attr:`secondary`.
    green:
        An alias for :attr:`success`.
    red:
        An alias for :attr:`danger`.
    url:
        An alias for :attr:`link`.
    """

    primary = 1
    secondary = 2
    success = 3
    danger = 4
    link = 5
    premium = 6

    # Aliases
    blurple = primary
    grey = secondary
    gray = secondary
    green = success
    red = danger
    url = link

    def __int__(self):
        return self.value


class InputTextStyle(Enum):
    """
    Represents the style of the input text component.

    .. versionadded:: 2.0

    Attributes
    ----------
    short:
        Represents a single-line input text field.
    long:
        Represents a multi-line input text field.
    singleline:
        An alias for :attr:`short`.
    multiline:
        An alias for :attr:`long`.
    paragraph:
        An alias for :attr:`long`.
    """

    short = 1
    long = 2
    singleline = short
    paragraph = long
    multiline = long
    

@deprecated(
    "ApplicationType is deprecated since version 2.9 and will be removed in version 3.0."
)
class ApplicationType(Enum):
    """
    Application type.
    
    .. deprecated:: 2.9

    Attributes
    ----------
    game
    music
    ticketed_events
    guild_role_subscriptions
    """

    game = 1
    music = 2
    ticketed_events = 3
    guild_role_subscriptions = 4


class StagePrivacyLevel(Enum):
    """
    Represents a stage instance's privacy level.
    Stage event privacy levels can only have 1 possible value at the moment so
    this shouldn't really be used.

    .. versionadded:: 2.0

    Attributes
    ----------
    closed:
        The stage instance can only be joined by members of the guild.
    guild_only:
        Alias for :attr:`closed`.
    """
    closed = 2
    guild_only = closed


class NSFWLevel(Enum, comparable=True):
    """
    Represents the NSFW level of a guild.

    .. versionadded:: 2.0

    .. container:: operations

        .. describe:: x == y

            Checks if two NSFW levels are equal.
        .. describe:: x != y

            Checks if two NSFW levels are not equal.
        .. describe:: x > y

            Checks if a NSFW level is higher than another.
        .. describe:: x < y

            Checks if a NSFW level is lower than another.
        .. describe:: x >= y

            Checks if a NSFW level is higher or equal to another.
        .. describe:: x <= y

            Checks if a NSFW level is lower or equal to another.

    Attributes
    ----------
    default:
        The guild has not been categorised yet.
    explicit:
        The guild contains NSFW content.
    safe:
        The guild does not contain any NSFW content.
    age_restricted:
        The guild may contain NSFW content.
    """

    default = 0
    explicit = 1
    safe = 2
    age_restricted = 3


class SlashCommandOptionType(Enum):
    """
    Specifies the input type of an option.

    .. versionadded:: 2.0

    Attributes
    ----------
    sub_command:
        A slash subcommand.
    sub_command_group:
        A slash command group.
    string:
        A string.
    integer:
        An integer where :math:`-2^{53} < x < 2^{53}`.

        .. note::

            Discord IDs, such as ``881224361015672863``, are too big for this input type.
    boolean:
        A boolean.
    user:
        A user from the current channel. This will be converted to an instance of :class:`~discord.User` in private channels, else :class:`~discord.Member`
    channel:
        A channel from the current guild.
    role:
        A role from the current guild.
    mentionable:
        A mentionable (user or role).
    number:
        A floating-point number where :math:`-2^{53} < x < 2^{53}`.

        .. note::

            Discord IDs, such as ``881224361015672863``, are too big for this input type.
    attachment:
        An attachment.
    """

    sub_command = 1
    sub_command_group = 2
    string = 3
    integer = 4
    boolean = 5
    user = 6
    channel = 7
    role = 8
    mentionable = 9
    number = 10
    attachment = 11

    @classmethod
    def from_datatype(cls, datatype):
        if isinstance(datatype, tuple):  # typing.Union has been used
            datatypes = [cls.from_datatype(op) for op in datatype]
            if all(x == cls.channel for x in datatypes):
                return cls.channel
            elif all(x == cls.user for x in datatypes):
                return cls.user
            elif set(datatypes) <= {cls.role, cls.user}:
                return cls.mentionable
            else:
                raise TypeError("Invalid usage of typing.Union")

        if (
            isinstance(datatype, types.UnionType)
            or getattr(datatype, "__origin__", None) is Union
        ):
            # Python 3.10+ "|" operator or typing.Union has been used. The __args__ attribute is a tuple of the types.
            # Type checking fails for this case, so ignore it.
            return cls.from_datatype(datatype.__args__)  # type: ignore

        if isinstance(datatype, str):
            datatype_name = datatype
        else:
            datatype_name = datatype.__name__
        if datatype_name in ["Member", "User"]:
            return cls.user
        if datatype_name in [
            "GuildChannel",
            "TextChannel",
            "VoiceChannel",
            "StageChannel",
            "CategoryChannel",
            "ThreadOption",
            "Thread",
            "ForumChannel",
            "MediaChannel",
            "DMChannel",
        ]:
            return cls.channel
        if datatype_name == "Role":
            return cls.role
        if datatype_name == "Attachment":
            return cls.attachment
        if datatype_name == "Mentionable":
            return cls.mentionable

        if isinstance(datatype, str) or issubclass(datatype, str):
            return cls.string
        if issubclass(datatype, bool):
            return cls.boolean
        if issubclass(datatype, int):
            return cls.integer
        if issubclass(datatype, float):
            return cls.number

        from .commands.context import ApplicationContext
        from .ext.bridge import BridgeContext

        if not issubclass(
            datatype, (ApplicationContext, BridgeContext)
        ):  # TODO: prevent ctx being passed here in cog commands
            raise TypeError(
                f"Invalid class {datatype} used as an input type for an Option"
            )  # TODO: Improve the error message


@deprecated(
    "EmbeddedActivity is deprecated since version 2.9 and will be removed in version 3.0."
)
class EmbeddedActivity(Enum):
    """
    Represents an embedded activity application.

    Some might be boost-only or gated.

    .. warning::

        This enum is very old, and many of it's members may have been discontinued or removed entirely by Discord.

    .. versionadded:: 2.0

    .. deprecated:: 2.9

    Attributes
    ----------
    ask_away:
        Represents the embedded application Ask Away.

        .. versionadded:: 2.4
    awkword:
        Represents the embedded application Awkword.
    awkword_dev:
        Development version of :attr:`awkword`.
    bash_out:
        Represents the embedded application Bash Out.

        .. versionadded:: 2.4
    betrayal:
        Represents the embedded application Betrayal.io.
    blazing_8s:
        Represents the embedded application Blazing 8s.

        .. versionadded:: 2.4
    blazing_8s_dev:
        Development version of :attr:`blazing_8s`.

        .. versionadded:: 2.4
    blazing_8s_qa:
        QA version of :attr:`blazing_8s`.

        .. versionadded:: 2.4
    blazing_8s_staging:
        Staging version of :attr:`blazing_8s`.

        .. versionadded:: 2.4
    bobble_league:
        Represents the embedded application Bobble League.

        .. versionadded:: 2.4
    checkers_in_the_park:
        Represents the embedded application Checkers in the Park.
    checkers_in_the_park_dev:
        Development version of :attr:`checkers_in_the_park`.
    checkers_in_the_park_qa:
        QA version of :attr:`checkers_in_the_park`.
    checkers_in_the_park_staging:
        Staging version of :attr:`checkers_in_the_park`.
    chess_in_the_park:
        Represents the embedded application Chess in the Park.
    chess_in_the_park_dev:
        Development version of :attr:`chess_in_the_park`.
    chess_in_the_park_qa:
        QA version of :attr:`chess_in_the_park`.
    chess_in_the_park_staging:
        Staging version of :attr:`chess_in_the_park`.
    decoders_dev:
        Represents the embedded application Decoders Development.
    doodle_crew:
        Represents the embedded application Doodle Crew.
    doodle_crew_dev:
        Development version of :attr:`doodle_crew`.
    fishington:
        Represents the embedded application Fishington.io.
    gartic_phone:
        Represents the embedded application Gartic Phone.

        .. versionadded:: 2.5
    jamspace:
        Represents the embedded application Jamspace.

        .. versionadded:: 2.5
    know_what_i_meme:
        Represents the embedded application Know What I Meme.

        .. versionadded:: 2.4
    land:
        Represents the embedded application Land.io.

        .. versionadded:: 2.4
    letter_league:
        Represents the embedded application Letter League.
    letter_league_dev:
        Development version of :attr:`letter_league`.

        .. versionadded:: 2.4
    poker_night:
        Represents the embedded application Poker Night.
    poker_night_dev:
        Development version of :attr:`poker_night`.

        .. versionadded:: 2.4
    poker_night_qa:
        QA version of :attr:`poker_night`.
    poker_night_staging:
        Staging version of :attr:`poker_night`.
    putt_party:
        Represents the embedded application Putt Party.

        .. versionadded:: 2.4
    putt_party_dev:
        Development version of :attr:`putt_party`.

        .. versionadded:: 2.4
    putt_party_qa:
        QA version of :attr:`putt_party`.

        .. versionadded:: 2.4
    putt_party_staging:
        Staging version of :attr:`putt_party`.

        .. versionadded:: 2.4
    putts:
        Represents the embedded application Putts.

        .. warning::

            This activity has been removed.
    sketch_heads:
        Represents the embedded application Sketch Heads.

        .. versionadded:: 2.4
    sketch_heads_dev:
        Development version of :attr:`sketch_heads`.

        .. versionadded:: 2.4
    sketchy_artist:
        Represents the embedded application Sketchy Artist.

        .. warning::

            This activity has been removed.
    sketchy_artist_dev:
        Development version of :attr:`sketchy_artist`.
    spell_cast:
        Represents the embedded application Spell Cast.
    spell_cast_staging:
        Staging version of :attr:`spell_cast`.

        .. versionadded:: 2.4
    watch_together:
        Same as :attr:`EmbeddedActivity.youtube_together` with remote feature which allows guild admins to limit the playlist access.
    watch_together_dev:
        Development version of :attr:`watch_together`.
    word_snacks:
        Represents the embedded application word snacks.
    word_snacks_dev:
        Development version of :attr:`word_snacks`.
    youtube_together:
        Represents the embedded application Youtube Together.
    """

    ask_away = 976052223358406656
    awkword = 879863881349087252
    awkword_dev = 879863923543785532
    bash_out = 1006584476094177371
    betrayal = 773336526917861400
    blazing_8s = 832025144389533716
    blazing_8s_dev = 832013108234289153
    blazing_8s_qa = 832025114077298718
    blazing_8s_staging = 832025061657280566
    bobble_league = 947957217959759964
    checkers_in_the_park = 832013003968348200
    checkers_in_the_park_dev = 832012682520428625
    checkers_in_the_park_qa = 832012894068801636
    checkers_in_the_park_staging = 832012938398400562
    chess_in_the_park = 832012774040141894
    chess_in_the_park_dev = 832012586023256104
    chess_in_the_park_qa = 832012815819604009
    chess_in_the_park_staging = 832012730599735326
    decoders_dev = 891001866073296967
    doodle_crew = 878067389634314250
    doodle_crew_dev = 878067427668275241
    fishington = 814288819477020702
    gartic_phone = 1007373802981822582
    jamspace = 1070087967294631976
    know_what_i_meme = 950505761862189096
    land = 903769130790969345
    letter_league = 879863686565621790
    letter_league_dev = 879863753519292467
    poker_night = 755827207812677713
    poker_night_dev = 763133495793942528
    poker_night_qa = 801133024841957428
    poker_night_staging = 763116274876022855
    putt_party = 945737671223947305
    putt_party_dev = 910224161476083792
    putt_party_qa = 945748195256979606
    putt_party_staging = 945732077960188005
    putts = 832012854282158180
    sketch_heads = 902271654783242291
    sketch_heads_dev = 902271746701414431
    sketchy_artist = 879864070101172255
    sketchy_artist_dev = 879864104980979792
    spell_cast = 852509694341283871
    spell_cast_staging = 893449443918086174
    watch_together = 880218394199220334
    watch_together_dev = 880218832743055411
    word_snacks = 879863976006127627
    word_snacks_dev = 879864010126786570
    youtube_together = 755600276941176913


class ScheduledEventStatus(Enum):
    """
    Represents the status of a scheduled event.

    .. versionadded:: 2.0

    Attributes
    ----------
    scheduled:
        The scheduled event hasn't started or been canceled yet.
    active:
        The scheduled event is in progress.
    completed:
        The scheduled event is over.
    canceled:
        The scheduled event has been canceled before it can start.
    cancelled:
        Alias to :attr:`canceled`.
    """

    scheduled = 1
    active = 2
    completed = 3
    canceled = 4
    cancelled = canceled

    def __int__(self):
        return self.value


class ScheduledEventPrivacyLevel(Enum):
    """
    Represents the privacy level of a scheduled event.
    Scheduled event privacy levels can only have 1 possible value at the moment so
    this shouldn't really be used.

    Attributes
    ----------
    guild_only:
        Represents a scheduled event that is only available to members inside the guild.
    """

    guild_only = 2

    def __int__(self):
        return self.value


class ScheduledEventLocationType(Enum):
    """
    Represents a scheduled event location type (otherwise known as the entity type on the API).

    .. versionadded:: 2.0

    Attributes
    ----------
    stage_instance:
        Represents a scheduled event that is happening in a :class:`~discord.StageChannel`.
    voice:
        Represents a scheduled event that is happening in a :class:`~discord.VoiceChannel`.
    external:
        Represents a generic location as a :class:`str`.
    """

    stage_instance = 1
    voice = 2
    external = 3


class AutoModTriggerType(Enum):
    """
    Represents an AutoMod trigger type.

    .. versionadded:: 2.0

    Attributes
    ----------
    keyword:
        Represents a keyword rule trigger, which are customizable by a guild.

        Possible attributes for :class:`~discord.AutoModTriggerMetadata`:

        - :attr:`~discord.AutoModTriggerMetadata.keyword_filter`
        - :attr:`~discord.AutoModTriggerMetadata.regex_patterns`
        - :attr:`~discord.AutoModTriggerMetadata.allow_list`
    keyword_preset:
        Represents a preset keyword rule trigger.

        Possible attributes for :class:`~discord.AutoModTriggerMetadata`:

        - :attr:`~discord.AutoModTriggerMetadata.presets`
        - :attr:`~discord.AutoModTriggerMetadata.allow_list`
    spam:
        Represents the spam rule trigger.

        There are no possible attributes for :class:`~discord.AutoModTriggerMetadata`.
    mention_spam:
        Represents a mention spam rule trigger.

        Possible attributes for :class:`~discord.AutoModTriggerMetadata`:

        - :attr:`~discord.AutoModTriggerMetadata.mention_total_limit`

        .. versionadded:: 2.4
    harmful_link:
        Represents a harmful link rule trigger.

        .. deprecated:: 2.4
            Removed by Discord and merged into :attr:`spam`.
    member_profile:
        Represents a member profile keyword rule trigger.

        Possible attributes for :class:`~discord.AutoModTriggerMetadata`:

        - :attr:`~discord.AutoModTriggerMetadata.keyword_filter`
        - :attr:`~discord.AutoModTriggerMetadata.regex_patterns`
        - :attr:`~discord.AutoModTriggerMetadata.allow_list`

        .. versionadded:: 2.9
    """

    keyword = 1
    harmful_link = 2
    spam = 3
    keyword_preset = 4
    mention_spam = 5
    member_profile = 6


class AutoModEventType(Enum):
    """
    Represents an AutoMod event type.

    .. versionadded:: 2.0

    Attributes
    ----------
    message_send:
        When a member sends or edits a message in the guild.
    member_update:
        When a member edits their profile
    """

    message_send = 1
    member_update = 2


class AutoModActionType(Enum):
    """
    Represents the type of action AutoMod is performing.

    .. versionadded:: 2.0

    Attributes
    ----------
    block_message:
        Blocks a member's message and prevents it from being posted.
    send_alert_message:
        Logs user content to a specified channel.
    timeout:
        Timeout user for a specified duration.
    block_member_interaction:
        Prevents a member from using text, voice, or other interactions

        .. versionadded:: 2.9
    """

    block_message = 1
    send_alert_message = 2
    timeout = 3
    block_member_interaction = 4


class AutoModKeywordPresetType(Enum):
    """
    Represents an AutoMod keyword preset type.

    .. versionadded:: 2.0

    Attributes
    ----------
    profanity:
        Represents the profanity keyword preset rule.
    sexual_content:
        Represents the sexual content keyword preset rule.
    slurs:
        Represents the slurs keyword preset rule.
    """

    profanity = 1
    sexual_content = 2
    slurs = 3


class ApplicationRoleConnectionMetadataType(Enum):
    """
    Represents an application role connection metadata type.

    Each metadata type offers a comparison operation that allows guilds to
    configure role requirements based on metadata values stored by the bot.
    Bots specify a ``metadata value`` for each user and guilds specify the
    required ``guild's configured value`` within the guild role settings.

    .. versionadded:: 2.4

    Attributes
    ----------
    integer_less_than_or_equal:
        The metadata value (``integer``) is less than or equal to the guild's configured value (``integer``).
    integer_greater_than_or_equal:
        The metadata value (``integer``) is greater than or equal to the guild's configured value (``integer``).
    integer_equal:
        The metadata value (``integer``) is equal to the guild's configured value (``integer``).
    integer_not_equal:
        The metadata value (``integer``) is not equal to the guild's configured value (``integer``).
    datetime_less_than_or_equal:
        The metadata value (``datetime``) is less than or equal to the guild's configured value
        (``integer``; the number of days before the current date).
    datetime_greater_than_or_equal:
        The metadata value (``datetime``) is greater than or equal to the guild's configured value
        (``integer``; the number of days before the current date).
    boolean_equal:
        The metadata value (``integer``) is equal to the guild's configured value (``integer``; 1).
    boolean_not_equal:
        The metadata value (``integer``) is not equal to the guild's configured value (``integer``; 1).
    """

    integer_less_than_or_equal = 1
    integer_greater_than_or_equal = 2
    integer_equal = 3
    integer_not_equal = 4
    datetime_less_than_or_equal = 5
    datetime_greater_than_or_equal = 6
    boolean_equal = 7
    boolean_not_equal = 8


class PromptType(Enum):
    """
    Represents how each prompt's options are displayed.

    .. versionadded:: 2.5

    Attributes
    ----------
    multiple_choice:
        The options will appear in a grid form, showing the name and description.
    dropdown:
        The options will appear in a dropdown (similar to select menus), but without the description displayed. 
        This is **enforced** if there are more than 12 options in the prompt.
    """

    multiple_choice = 0
    dropdown = 1


class OnboardingMode(Enum):
    """
    Represents the current mode of the guild's onboarding flow.

    .. versionadded:: 2.5

    Attributes
    ----------
    default:
        Only default channels are counted towards the Onboarding requirements.
    advanced:
        Both default channels and questions will count towards the Onboarding requirements.
    """

    default = 0
    advanced = 1


class ReactionType(Enum):
    """Represents a Reaction's type.

    .. versionadded:: 2.5

    Attributes
    ----------
    normal:
        Represents a normal reaction.
    burst:
        Represents a super reaction.
    """

    normal = 0
    burst = 1


class SKUType(Enum):
    """
    Represents an SKU's type.

    .. versionadded:: 2.5

    Attributes
    ----------
    durable:
       A one-time purchase that is permanent and is not subject to either renewal
       or consumption, such as lifetime access to an app's premium features.
    consumable:
       A one-time, non-renewable purchase that provides access, such as a temporary
       power-up or boost in a game.
    subscription:
        Represents a recurring subscription.
    subscription_group:
        A system-generated group for each subscription SKU created.

        .. note::

            This SKU type is not used at this time. 
            SKUs of type :attr:`subscription` should be used instead.
    """

    durable = 2
    consumable = 3
    subscription = 5
    subscription_group = 6


class EntitlementType(Enum):
    """
    Represents an entitlement's type.

    .. versionadded:: 2.5

    Attributes
    ----------
    purchase:
        Entitlement was purchased by the user.
    premium_subscription:
        Entitlement is for a Discord Nitro subscription.
    developer_gift:
        Entitlement was gifted by the developer.
    test_mode_purchase:
        Entitlement was purchased by a developer in the application's test mode.
    free_purchase:
        Entitlement was granted when the SKU was free.
    user_gift:
        Entitlement was gifted by another user.
    premium_purchase:
        Entitlement was claimed by a user for free as a Nitro subscriber.
    application_subscription:
        Entitlement was purchased as an app subscription.
    """

    purchase = 1
    premium_subscription = 2
    developer_gift = 3
    test_mode_purchase = 4
    free_purchase = 5
    user_gift = 6
    premium_purchase = 7
    application_subscription = 8


class EntitlementOwnerType(Enum):
    """
    Represents an entitlement's ownership type.

    .. versionadded:: 2.5

    Attributes
    ----------
    guild:
        Entitlement is owned by a guild.
    user:
        Entitlement is owned by a user.
    """

    guild = 1
    user = 2


class IntegrationType(Enum):
    """
    The integration type for an application.

    .. versionadded:: 2.6

    Attributes
    ----------
    guild_install:
        The integration is added to a guild.
    user_install:
        The integration is added to a user account.
    """

    guild_install = 0
    user_install = 1


class InteractionContextType(Enum):
    """The context where an interaction occurs.

    .. versionadded:: 2.6

    Attributes
    ----------
    guild:
        The interaction is in a guild.
    bot_dm:
        The interaction is in the bot's own DM channel with the user.
    private_channel:
        The interaction is in a private DM or group DM channel.
    """

    guild = 0
    bot_dm = 1
    private_channel = 2


class PollLayoutType(Enum):
    """
    Represents a poll's layout type.

    .. versionadded:: 2.6
    
    Attributes
    ----------
    default:
        Represents the default layout.
    """

    default = 1


class VoiceChannelEffectAnimationType(Enum):
    """
    Represents the type of animation for a voice channel effect.

    .. versionadded:: 2.7

    Attributes
    ----------
    premium:
        The animation is a premium effect.
    basic:
        The animation is a basic effect.
    """

    premium = 0
    basic = 1


class MessageReferenceType(Enum):
    """
    The type of reference this message used.
    
    Attributes
    ----------
    default:
        The default type of reference, used by replies.
    forward:
        A reference used to point to a snapshot of a message at a point in time.
    reply:
        Alias for :attr:`default`.

        .. versionadded:: 2.9
    """

    default = 0
    forward = 1
    reply = default


class SubscriptionStatus(Enum):
    """
    Represents a subscription's status.

    .. versionadded:: 2.7

    Attributes
    ----------
    active:
        The subscription is active and is scheduled to renew.
    ending:
        The subscription is active but will not renew.
    inactive:
        The subscription is inactive and the subscription owner is not being charged.
    """

    active = 0
    inactive = 1
    ending = 2


class ThreadArchiveDuration(IntEnum):
    """
    Represents the time before a thread is archived.
    The values of these members are the archival durations in minutes.

    .. versionadded:: 2.7

    Attributes
    ----------
    one_hour:
        Indicates that the thread will be archived after 1 hour of inactivity.
    one_day:
        Indicates that the thread will be archived after 1 day of inactivity.
    three_days:
        Indicates that the thread will be archived after 3 days of inactivity.
    one_week:
        Indicates that the thread will be archived after 1 week of inactivity.
    """

    one_hour = 60
    one_day = 1440
    three_days = 4320
    one_week = 10080


class SeparatorSpacingSize(Enum):
    """
    Represents the padding size around a separator component.

    .. versionadded:: 2.7

    Attributes
    ----------
    small:
        The separator uses small padding.
    large:
        The separator uses large padding.
    """

    small = 1
    large = 2

    def __int__(self):
        return self.value


class SelectDefaultValueType(Enum):
    """
    Represents the default value type of a select menu.

    Attributes
    ----------
    channel:
        The default value is a channel.
    role:
        The default value is a role.
    user:
        The default value is a user.
    """

    channel = "channel"
    role = "role"
    user = "user"


class RoleType(IntEnum):
    """Represents the type of role.

    This is NOT provided by Discord but is rather computed from :attr:`~discord.Role.tags`.

    .. versionadded:: 2.8

    Attributes
    ----------
    NORMAL:
        The role is a normal role.
    APPLICATION:
        The role is an application (bot) role.
    BOOSTER:
        The role is a guild's booster role.
    GUILD_PRODUCT:
        The role is a guild product role.

        .. note::
            This is not possible to determine at times because role tags seem to be missing altogether, notably when
            a guild product role is fetched.
            In such cases :attr:`~discord.Role.type` will be :attr:`NORMAL` and :attr:`~discord.Role.tags` will be :obj:`None`.
    PREMIUM_SUBSCRIPTION_BASE:
        The role is a base subscription role.

        .. note::
            This is not possible to determine currently, will be :attr:`INTEGRATION` if it's a base subscription.
    PREMIUM_SUBSCRIPTION_TIER:
        The role is a subscription role.
    DRAFT_PREMIUM_SUBSCRIPTION_TIER:
        The role is a draft subscription role.
    INTEGRATION: 
        The role is an integration role, such as Twitch or YouTube, or a base subscription role.
    CONNECTION: 
        The role is a guild connections role.
    UNKNOWN:
        The role type is unknown.
    """

    NORMAL = 0
    APPLICATION = 1
    BOOSTER = 2
    GUILD_PRODUCT = 3  # Not possible to determine *at times* because role tags seem to be missing altogether when fetched
    PREMIUM_SUBSCRIPTION_BASE = 4  # Not possible to determine currently, will be INTEGRATION if it's a base subscription
    PREMIUM_SUBSCRIPTION_TIER = 5
    DRAFT_PREMIUM_SUBSCRIPTION_TIER = 6
    INTEGRATION = 7
    CONNECTION = 8
    UNKNOWN = 9


class ApplicationEventWebhookStatus(Enum):
    """
    Represents the application event webhook status.

    .. versionadded:: 2.8

    Attributes
    ----------
    disabled:
        The application webhook is disabled.
    enabled:
        The application webhook is enabled.
    disabled_by_discord:
        The application webhook is disabled by Discord.
    """

    disabled = 1
    enabled = 2
    disabled_by_discord = 3


class InviteTargetUsersJobStatusCode(Enum):
    """
    The status of the asynchronous processing of a users CSV file for updating target users.

    Attributes
    ----------
    unspecified:
        The default value.
    processing:
        The job is still being processed.
    completed:
        The job has been completes successfully.
    failed:
        The job has failed.
    """
    unspecified = 0
    processing = 1
    completed = 2
    failed = 3


class SharedClientThemeBaseType(Enum):
    """
    The base theme mode of a :class:`~discord.SharedClientTheme`.

    .. versionadded:: 2.9

    Attributes
    ----------
    unset:
        No explicit base theme. Treated as :attr:`dark` by Discord.
    dark:
        The dark base theme.
    light:
        The light base theme.
    darker:
        The darker base theme.
    midnight:
        The midnight base theme.
    """
    unset = 0
    dark = 1
    light = 2
    darker = 3
    midnight = 4


class FileType(Enum):
    """
    Represents the allowed file types in an attachment option or component. 
    
    .. note::

        The file extensions that are accepted under each type category may be changed by Discord without warning.

    .. versionadded:: 2.9

    Attributes
    ----------
    image:
        Allow image files. This includes ``.png``, ``.gif``, ``.jpg``, ``.jpeg``, ``.jfif``, ``.webp``, and ``.avif``.
    video:
        Allow video files. This includes ``.mp4``, ``.mov``, ``.qt``, and ``.webm``.
    audio:
        Allow audio files. This includes ``.mp3``, ``.m4a``, ``.wav``, ``.ogg``, ``.opus``, and ``.flac``.
    """

    image = "image"
    video = "video"
    audio = "audio"

    def __str__(self):
        return self.value


T = TypeVar("T")


def create_unknown_value(cls: type[T], val: Any) -> T:
    value_cls = cls._enum_value_cls_  # type: ignore
    name = f"unknown_{val}"
    return value_cls(name=name, value=val)


def try_enum(cls: type[T], val: Any) -> T:
    """A function that tries to turn the value into enum ``cls``.

    If it fails it returns a proxy invalid value instead.
    """

    try:
        return cls._enum_value_map_[val]  # type: ignore
    except (KeyError, TypeError, AttributeError):
        return create_unknown_value(cls, val)
