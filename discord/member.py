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

import datetime
import inspect
import itertools
import sys
from operator import attrgetter
from typing import TYPE_CHECKING, Any, TypeVar

import discord.abc

from . import utils
from .activity import ActivityTypes, create_activity
from .asset import Asset
from .collectibles import Collectibles
from .colour import Colour
from .enums import Status, try_enum
from .errors import InvalidArgument
from .flags import MemberFlags
from .object import Object
from .permissions import Permissions
from .primary_guild import PrimaryGuild
from .role import RoleColours
from .types.collectibles import AvatarDecoration
from .user import BaseUser, User, _UserTag
from .utils import MISSING, utcnow

__all__ = (
    "VoiceState",
    "Member",
)

if TYPE_CHECKING:
    from .abc import Snowflake
    from .channel import DMChannel, VocalGuildChannel
    from .client import Client
    from .flags import PublicUserFlags
    from .guild import Guild
    from .message import Message
    from .role import Role
    from .state import ConnectionState
    from .types.activity import PartialPresenceUpdate
    from .types.member import Member as MemberPayload
    from .types.member import MemberUpdateEvent as MemberUpdateEventPayload
    from .types.member import MemberWithUser as MemberWithUserPayload
    from .types.member import UserWithMember as UserWithMemberPayload
    from .types.user import User as UserPayload
    from .types.voice import VoiceState as GuildVoiceStatePayload
    from .types.voice import VoiceState as VoiceStatePayload


class VoiceState:
    """Represents a Discord user's voice state.

    Attributes
    ----------
    deaf: :class:`bool`
        Indicates if the user is currently deafened by the guild.
    mute: :class:`bool`
        Indicates if the user is currently muted by the guild.
    self_mute: :class:`bool`
        Indicates if the user is currently muted by their own accord.
    self_deaf: :class:`bool`
        Indicates if the user is currently deafened by their own accord.
    self_stream: :class:`bool`
        Indicates if the user is currently streaming via 'Go Live' feature.

        .. versionadded:: 1.3

    self_video: :class:`bool`
        Indicates if the user is currently broadcasting video.
    suppress: :class:`bool`
        Indicates if the user is suppressed from speaking.

        Only applies to stage channels.

        .. versionadded:: 1.7

    requested_to_speak_at: :class:`datetime.datetime` | :obj:`None`
        An aware datetime object that specifies the date and time in UTC that the member
        requested to speak. It will be ``None`` if they are not requesting to speak
        anymore or have been accepted to speak.

        Only applicable to stage channels.

        .. versionadded:: 1.7

    afk: :class:`bool`
        Indicates if the user is currently in the AFK channel in the guild.
    channel: :class:`VoiceChannel` | :class:`StageChannel` | :obj:`None`
        The voice channel that the user is currently connected to. ``None`` if the user
        is not currently in a voice channel.
    """

    __slots__ = (
        "session_id",
        "deaf",
        "mute",
        "self_mute",
        "self_stream",
        "self_video",
        "self_deaf",
        "afk",
        "channel",
        "requested_to_speak_at",
        "suppress",
    )

    def __init__(
        self,
        *,
        data: VoiceStatePayload | GuildVoiceStatePayload,
        channel: VocalGuildChannel | None = None,
    ):
        self.session_id: str = data.get("session_id")
        self._update(data, channel)

    def _update(
        self,
        data: VoiceStatePayload | GuildVoiceStatePayload,
        channel: VocalGuildChannel | None,
    ):
        self.self_mute: bool = data.get("self_mute", False)
        self.self_deaf: bool = data.get("self_deaf", False)
        self.self_stream: bool = data.get("self_stream", False)
        self.self_video: bool = data.get("self_video", False)
        self.afk: bool = data.get("suppress", False)
        self.mute: bool = data.get("mute", False)
        self.deaf: bool = data.get("deaf", False)
        self.suppress: bool = data.get("suppress", False)
        self.requested_to_speak_at: datetime.datetime | None = utils.parse_time(
            data.get("request_to_speak_timestamp")
        )
        self.channel: VocalGuildChannel | None = channel

    def __repr__(self) -> str:
        attrs = [
            ("self_mute", self.self_mute),
            ("self_deaf", self.self_deaf),
            ("self_stream", self.self_stream),
            ("suppress", self.suppress),
            ("requested_to_speak_at", self.requested_to_speak_at),
            ("channel", self.channel),
        ]
        inner = " ".join("%s=%r" % t for t in attrs)
        return f"<{self.__class__.__name__} {inner}>"

    @classmethod
    def _create_default(cls, channel: VocalGuildChannel, client: Client) -> VoiceState:
        self = cls(
            data={
                "channel_id": channel.id,
                "guild_id": channel.guild.id,
                "self_deaf": False,
                "self_mute": False,
                "user_id": client._connection.self_id,  # type: ignore
            },
            channel=channel,
        )
        return self


def flatten_user(cls):
    for attr, value in itertools.chain(
        BaseUser.__dict__.items(), User.__dict__.items()
    ):
        # ignore private/special methods
        if attr.startswith("_"):
            continue

        # don't override what we already have
        if attr in cls.__dict__:
            continue

        # if it's a slotted attribute or a property, redirect it
        # slotted members are implemented as member_descriptors in Type.__dict__
        if not hasattr(value, "__annotations__"):
            getter = attrgetter(f"_user.{attr}")
            setattr(
                cls, attr, property(getter, doc=f"Equivalent to :attr:`User.{attr}`")
            )
        else:
            # Technically, this can also use attrgetter
            # However I'm not sure how I feel about "functions" returning properties
            # It probably breaks something in Sphinx.
            # probably a member function by now
            def generate_function(x):
                # We want sphinx to properly show coroutine functions as coroutines
                if inspect.iscoroutinefunction(value):

                    async def general(self, *args, **kwargs):  # type: ignore
                        return await getattr(self._user, x)(*args, **kwargs)

                else:

                    def general(self, *args, **kwargs):
                        return getattr(self._user, x)(*args, **kwargs)

                general.__name__ = x
                return general

            func = generate_function(attr)
            func = utils.copy_doc(value)(func)
            setattr(cls, attr, func)

    return cls


M = TypeVar("M", bound="Member")


@flatten_user
class Member(discord.abc.Messageable, _UserTag):
    """Represents a Discord member to a :class:`Guild`.

    This implements a lot of the functionality of :class:`User`.

    .. container:: operations

        .. describe:: x == y

            Checks if two members are equal.
            Note that this works with :class:`User` instances too.

        .. describe:: x != y

            Checks if two members are not equal.
            Note that this works with :class:`User` instances too.

        .. describe:: hash(x)

            Returns the member's hash.

        .. describe:: str(x)

            Returns the member's name with the discriminator or global_name.

    Attributes
    ----------
    joined_at: :class:`datetime.datetime` | :obj:`None`
        An aware datetime object that specifies the date and time in UTC that the member joined the guild.
        If the member left and rejoined the guild, this will be the latest date. In certain cases, this can be ``None``.
    activities: Tuple[:class:`BaseActivity` | :class:`Spotify`]
        The activities that the user is currently doing.

        .. note::

            Due to a Discord API limitation, a user's Spotify activity may not appear
            if they are listening to a song with a title longer
            than 128 characters.

    guild: :class:`Guild`
        The guild that the member belongs to.
    nick: :class:`str` | :obj:`None`
        The guild specific nickname of the user.
    pending: :class:`bool`
        Whether the member is pending member verification.

        .. versionadded:: 1.6
    premium_since: :class:`datetime.datetime` | :obj:`None`
        An aware datetime object that specifies the date and time in UTC when the member used their
        "Nitro boost" on the guild, if available. This could be ``None``.
    communication_disabled_until: :class:`datetime.datetime` | :obj:`None`
        An aware datetime object that specifies the date and time in UTC when the member will be removed from timeout.

        .. versionadded:: 2.0
    flags: :class:`MemberFlags`
        Extra attributes of the member.

        .. versionadded:: 2.6
    """

    __slots__ = (
        "_roles",
        "joined_at",
        "premium_since",
        "activities",
        "guild",
        "pending",
        "nick",
        "_client_status",
        "_user",
        "_state",
        "_avatar",
        "_banner",
        "communication_disabled_until",
        "flags",
        "_avatar_decoration",
    )

    if TYPE_CHECKING:
        name: str
        id: int
        discriminator: str
        bot: bool
        system: bool
        created_at: datetime.datetime
        default_avatar: Asset
        avatar: Asset | None
        dm_channel: DMChannel | None
        create_dm = User.create_dm
        mutual_guilds: list[Guild]
        public_flags: PublicUserFlags
        banner: Asset | None
        accent_color: Colour | None
        accent_colour: Colour | None
        communication_disabled_until: datetime.datetime | None
        primary_guild: PrimaryGuild | None
        collectibles: Collectibles | None
        avatar_decoration: Asset | None

    def __init__(
        self, *, data: MemberWithUserPayload, guild: Guild, state: ConnectionState
    ):
        self._state: ConnectionState = state
        self._user: User = state.store_user(data["user"])
        self.guild: Guild = guild
        self.joined_at: datetime.datetime | None = utils.parse_time(
            data.get("joined_at")
        )
        self.premium_since: datetime.datetime | None = utils.parse_time(
            data.get("premium_since")
        )
        self._roles: utils.SnowflakeList = utils.SnowflakeList(map(int, data["roles"]))
        self._client_status: dict[str | None, str] = {None: "offline"}
        self.activities: tuple[ActivityTypes, ...] = ()
        self.nick: str | None = data.get("nick", None)
        self.pending: bool = data.get("pending", False)
        self._avatar: str | None = data.get("avatar")
        self._banner: str | None = data.get("banner")
        self.communication_disabled_until: datetime.datetime | None = utils.parse_time(
            data.get("communication_disabled_until")
        )
        self.flags: MemberFlags = MemberFlags._from_value(data.get("flags", 0))
        self._avatar_decoration: AvatarDecoration | None = data.get(
            "avatar_decoration_data"
        )

    def __str__(self) -> str:
        return str(self._user)

    def __repr__(self) -> str:
        if self._user.is_migrated:
            if self.global_name is not None:
                return (
                    "<Member"
                    f" id={self._user.id} name={self._user.name!r} global_name={self.global_name!r}"
                    f" bot={self._user.bot} nick={self.nick!r} guild={self.guild!r}>"
                )
            else:
                return (
                    "<Member"
                    f" id={self._user.id} name={self._user.name!r}"
                    f" bot={self._user.bot} nick={self.nick!r} guild={self.guild!r}>"
                )
        return (
            "<Member"
            f" id={self._user.id} name={self._user.name!r} discriminator={self._user.discriminator!r}"
            f" bot={self._user.bot} nick={self.nick!r} guild={self.guild!r}>"
        )

    def __eq__(self, other: Any) -> bool:
        return isinstance(other, _UserTag) and other.id == self.id

    def __hash__(self) -> int:
        return hash(self._user)

    @classmethod
    def _from_message(cls: type[M], *, message: Message, data: MemberPayload) -> M:
        author = message.author
        data["user"] = author._to_minimal_user_json()  # type: ignore
        return cls(data=data, guild=message.guild, state=message._state)  # type: ignore

    def _update_from_message(self, data: MemberPayload) -> None:
        self.joined_at = utils.parse_time(data.get("joined_at"))
        self.premium_since = utils.parse_time(data.get("premium_since"))
        self._roles = utils.SnowflakeList(map(int, data["roles"]))
        self.nick = data.get("nick", None)
        self.pending = data.get("pending", False)

    @classmethod
    def _try_upgrade(
        cls: type[M],
        *,
        data: UserWithMemberPayload,
        guild: Guild,
        state: ConnectionState,
    ) -> User | M:
        # A User object with a 'member' key
        try:
            member_data = data.pop("member")
        except KeyError:
            return state.create_user(data)
        else:
            member_data["user"] = data  # type: ignore
            return cls(data=member_data, guild=guild, state=state)  # type: ignore

    @classmethod
    def _copy(cls: type[M], member: M) -> M:
        self: M = cls.__new__(cls)  # to bypass __init__

        self._roles = utils.SnowflakeList(member._roles, is_sorted=True)  # type: ignore # the API is the same
        self.joined_at = member.joined_at
        self.premium_since = member.premium_since
        self._client_status = member._client_status.copy()
        self.guild = member.guild
        self.nick = member.nick
        self.pending = member.pending
        self.activities = member.activities
        self._state = member._state
        self._avatar = member._avatar
        self._banner = member._banner
        self.communication_disabled_until = member.communication_disabled_until
        self.flags = member.flags
        self._avatar_decoration = member._avatar_decoration

        # Reference will not be copied unless necessary by PRESENCE_UPDATE
        # See below
        self._user = member._user
        return self

    async def _get_channel(self):
        ch = await self.create_dm()
        return ch

    def _update(self, data: MemberPayload | MemberUpdateEventPayload) -> None:
        # the nickname change is optional,
        # if it isn't in the payload then it didn't change
        try:
            self.nick = data["nick"]  # type: ignore # handled by the type-except
        except KeyError:
            pass

        try:
            self.pending = data["pending"]  # type: ignore # handled by the type-except
        except KeyError:
            pass

        self.premium_since = utils.parse_time(data.get("premium_since"))
        self._roles = utils.SnowflakeList(map(int, data["roles"]))  # type: ignore # the API is the same
        self._avatar = data.get("avatar")
        self._banner = data.get("banner")
        self.communication_disabled_until = utils.parse_time(
            data.get("communication_disabled_until")
        )
        self.flags = MemberFlags._from_value(data.get("flags") or 0)
        self._avatar_decoration = data.get("avatar_decoration_data")

    def _presence_update(
        self, data: PartialPresenceUpdate, user: UserPayload
    ) -> tuple[User, User] | None:
        self.activities = tuple(map(create_activity, data["activities"]))
        self._client_status = {
            sys.intern(key): sys.intern(value)
            for key, value in data.get("client_status", {}).items()  # type: ignore
        }
        self._client_status[None] = sys.intern(data["status"])

        if len(user) > 1:
            return self._update_inner_user(user)
        return None

    def _update_inner_user(self, user: UserPayload) -> tuple[User, User] | None:
        u = self._user
        original = (
            u.name,
            u._avatar,
            u.discriminator,
            u.global_name,
            u._public_flags,
            u.primary_guild,
            u._collectibles,
            u._avatar_decoration,
        )
        # These keys seem to always be available
        if (
            new_primary_guild_data := user.get("primary_guild")
        ) and new_primary_guild_data.get("identity_enabled"):
            new_primary_guild: PrimaryGuild | None = PrimaryGuild(
                new_primary_guild_data, state=self._state
            )
        else:
            new_primary_guild = None
        modified = (
            user["username"],
            user["avatar"],
            user["discriminator"],
            user.get("global_name", None) or None,
            user.get("public_flags", 0),
            new_primary_guild,
            user.get("collectibles") or u._collectibles,
            user.get("avatar_decoration_data"),
        )
        if original != modified:
            to_return = User._copy(self._user)
            (
                u.name,
                u._avatar,
                u.discriminator,
                u.global_name,
                u._public_flags,
                u.primary_guild,
                u._collectibles,
                u._avatar_decoration,
            ) = modified
            # Signal to dispatch on_user_update
            return to_return, u

    @property
    def status(self) -> Status:
        """The member's overall status.
        If the value is unknown, then it will be a :class:`str` instead.
        """
        return try_enum(Status, self._client_status[None])

    @property
    def raw_status(self) -> str:
        """The member's overall status as a string value.

        .. versionadded:: 1.5
        """
        return self._client_status[None]

    @status.setter
    def status(self, value: Status) -> None:
        # internal use only
        self._client_status[None] = str(value)

    @property
    def mobile_status(self) -> Status:
        """The member's status on a mobile device, if applicable."""
        return try_enum(Status, self._client_status.get("mobile", "offline"))

    @property
    def desktop_status(self) -> Status:
        """The member's status on the desktop client, if applicable."""
        return try_enum(Status, self._client_status.get("desktop", "offline"))

    @property
    def vr_status(self) -> Status:
        """The member's status set for an active virtual reality application session, if applicable.

        .. versionadded:: 2.9
        """
        return try_enum(Status, self._client_status.get("vr", "offline"))

    @property
    def web_status(self) -> Status:
        """The member's status on the web client, if applicable."""
        return try_enum(Status, self._client_status.get("web", "offline"))

    @property
    def global_name(self) -> str | None:
        """The member's global name, if applicable."""
        return self._user.global_name

    def is_on_mobile(self) -> bool:
        """A helper function that determines if a member is active on a mobile device."""
        return "mobile" in self._client_status

    @property
    def colour(self) -> Colour:
        """A property that returns a colour denoting the rendered primary colour
        for the member. If the default colour is the one rendered then an instance
        of :meth:`Colour.default` is returned.

        This is an alias for ``Member.colours.primary``.
        """
        return self.colours.primary

    @property
    def color(self) -> Colour:
        """A property that returns a color denoting the primary rendered color for
        the member. If the default color is the one rendered then an instance of :meth:`Colour.default`
        is returned.

        This is an alias for ``Member.colours.primary``.
        """
        return self.colours.primary

    @property
    def colours(self) -> RoleColours:
        """A property that returns the rendered :class:`RoleColours` for
        the member. If the default color is the one rendered then an instance of :meth:`RoleColours.default`
        is returned.

        There is an alias for this named :attr:`colors`.

        .. versionadded:: 2.8
        """

        roles = self.roles[1:]  # remove @everyone

        # highest order of the colour is the one that gets rendered.
        # if the highest is the default colour then the next one with a colour
        # is chosen instead
        for role in reversed(roles):
            if role.colours.primary.value:
                return role.colours
        return RoleColours.default()

    @property
    def colors(self) -> RoleColours:
        """A property that returns the rendered :class:`RoleColours` for the member.
        If the default color is the one rendered then an instance
        of :meth:`Colour.default` is returned.

        This is an alias for :attr:`colours`.

        .. versionadded:: 2.8
        """
        return self.colours

    @property
    def roles(self) -> list[Role]:
        """A :class:`list` of :class:`Role` that the member belongs to. Note
        that the first element of this list is always the default '@everyone'
        role.

        These roles are sorted by their position in the role hierarchy.
        """
        result = []
        g = self.guild
        for role_id in self._roles:
            role = g.get_role(role_id)
            if role:
                result.append(role)
        if g.default_role:
            result.append(g.default_role)
        result.sort()
        return result

    @property
    def mention(self) -> str:
        """Returns a string that allows you to mention the member."""
        return f"<@{self._user.id}>"

    @property
    def display_name(self) -> str:
        """Returns the user's display name.
        This will either be their guild specific nickname, global name or username.
        """
        return self.nick or self.global_name or self.name

    @property
    def display_avatar(self) -> Asset:
        """Returns the member's display avatar.

        Returns the user's guild avatar.
        If the user does not have a guild avatar, their global avatar is returned instead.

        .. versionadded:: 2.0
        """
        return self.guild_avatar or self._user.avatar or self._user.default_avatar

    @property
    def guild_avatar(self) -> Asset | None:
        """Returns an :class:`Asset` for the guild avatar
        the member has. If unavailable, ``None`` is returned.

        .. versionadded:: 2.0
        """
        if self._avatar is None:
            return None
        return Asset._from_guild_avatar(
            self._state, self.guild.id, self.id, self._avatar
        )

    @property
    def display_avatar_decoration(self) -> Asset | None:
        """Returns the member's displayed avatar decoration.

        Returns the user's guild avatar decoration.
        If the user does not have a guild avatar decoration, their global avatar decoration is returned instead.

        .. versionadded:: 2.8
        """
        return self.guild_avatar_decoration or self._user.avatar_decoration

    @property
    def guild_avatar_decoration(self) -> Asset | None:
        """Returns an :class:`Asset` for the guild specific avatar decoration
        the member has. If unavailable, ``None`` is returned.

        .. versionadded:: 2.8
        """
        if self._avatar_decoration is None:
            return None
        return Asset._from_avatar_decoration(
            self._state, self.id, self._avatar_decoration.get("asset")
        )

    @property
    def display_banner(self) -> Asset | None:
        """Returns the member's display banner.

        Returns the user's guild banner.
        If the user does not have a guild banner, their global banner is returned instead.

        .. versionadded:: 2.7
        """
        return self.guild_banner or self._user.banner

    @property
    def guild_banner(self) -> Asset | None:
        """Returns an :class:`Asset` for the guild banner
        the member has. If unavailable, ``None`` is returned.

        .. versionadded:: 2.7
        """
        if self._banner is None:
            return None
        return Asset._from_guild_banner(
            self._state, self.guild.id, self.id, self._banner
        )

    @property
    def activity(self) -> ActivityTypes | None:
        """Returns the primary
        activity the user is currently doing. Could be ``None`` if no activity is being done.

        .. note::

            Due to a Discord API limitation, this may be ``None`` if
            the user is listening to a song on Spotify with a title longer
            than 128 characters.

        .. note::

            A user may have multiple activities, these can be accessed under :attr:`activities`.
        """
        if self.activities:
            return self.activities[0]

    def mentioned_in(self, message: Message) -> bool:
        """Checks if the member is mentioned in the specified message.

        Parameters
        ----------
        message: :class:`Message`
            The message to check if you're mentioned in.

        Returns
        -------
        :class:`bool`
            Indicates if the member is mentioned in the message.
        """
        if message.guild is None or message.guild.id != self.guild.id:
            return False

        if self._user.mentioned_in(message):
            return True

        return any(self._roles.has(role.id) for role in message.role_mentions)

    @property
    def top_role(self) -> Role:
        """Returns the member's highest role.

        This is useful for figuring where a member stands in the role
        hierarchy chain.
        """
        guild = self.guild
        if len(self._roles) == 0:
            return guild.default_role

        return max(guild.get_role(rid) or guild.default_role for rid in self._roles)

    @property
    def guild_permissions(self) -> Permissions:
        """Returns the member's guild permissions.

        This only takes into consideration the guild permissions
        and not most of the implied permissions or any of the
        channel permission overwrites. For 100% accurate permission
        calculation, please use :meth:`abc.GuildChannel.permissions_for`.

        This does take into consideration guild ownership and the
        administrator implication.
        """

        if self.guild.owner_id == self.id:
            return Permissions.all()

        base = Permissions.none()
        for r in self.roles:
            base.value |= r.permissions.value

        # Pylint doesn't know how to interpret flag_value.__get__
        if base.administrator:  # pylint: disable=using-constant-test
            return Permissions.all()

        return base

    @property
    def voice(self) -> VoiceState | None:
        """Returns the member's current voice state."""
        return self.guild._voice_state_for(self._user.id)

    @property
    def timed_out(self) -> bool:
        """Returns whether the member is timed out.

        .. versionadded:: 2.0
        """
        return (
            self.communication_disabled_until is not None
            and self.communication_disabled_until > utcnow()
        )

    async def ban(
        self,
        *,
        delete_message_seconds: int | None = None,
        reason: str | None = None,
    ) -> None:
        """|coro|

        Bans this member. Equivalent to :meth:`Guild.ban`.
        """
        await self.guild.ban(
            self,
            reason=reason,
            delete_message_seconds=delete_message_seconds,
        )

    async def unban(self, *, reason: str | None = None) -> None:
        """|coro|

        Unbans this member. Equivalent to :meth:`Guild.unban`.
        """
        await self.guild.unban(self, reason=reason)

    async def kick(self, *, reason: str | None = None) -> None:
        """|coro|

        Kicks this member. Equivalent to :meth:`Guild.kick`.
        """
        await self.guild.kick(self, reason=reason)

    async def edit(
        self,
        *,
        nick: str | None = MISSING,
        mute: bool = MISSING,
        deafen: bool = MISSING,
        suppress: bool = MISSING,
        roles: list[discord.abc.Snowflake] = MISSING,
        voice_channel: VocalGuildChannel | None = MISSING,
        reason: str | None = None,
        communication_disabled_until: datetime.datetime | None = MISSING,
        bypass_verification: bool | None = MISSING,
        banner: bytes | None = MISSING,
        avatar: bytes | None = MISSING,
        bio: str | None = MISSING,
    ) -> Member | None:
        """|coro|

        Edits the member's data.

        Depending on the parameter passed, this requires different permissions listed below:

        +------------------------------+--------------------------------------+
        |   Parameter                  |              Permission              |
        +------------------------------+--------------------------------------+
        | nick                         | :attr:`Permissions.manage_nicknames` |
        +------------------------------+--------------------------------------+
        | mute                         | :attr:`Permissions.mute_members`     |
        +------------------------------+--------------------------------------+
        | deafen                       | :attr:`Permissions.deafen_members`   |
        +------------------------------+--------------------------------------+
        | roles                        | :attr:`Permissions.manage_roles`     |
        +------------------------------+--------------------------------------+
        | voice_channel                | :attr:`Permissions.move_members`     |
        +------------------------------+--------------------------------------+
        | communication_disabled_until | :attr:`Permissions.moderate_members` |
        +------------------------------+--------------------------------------+
        | bypass_verification          | See note below                       |
        +------------------------------+--------------------------------------+

        .. note::

            `bypass_verification` may be edited under three scenarios:

            - Client has :attr:`Permissions.manage_guild`

            - Client has :attr:`Permissions.manage_roles`

            - Client has ALL THREE of :attr:`Permissions.moderate_members`, :attr:`Permissions.kick_members`, and :attr:`Permissions.ban_members`

        .. note::

            The following parameters are only available when editing the bot's own member:

            - ``avatar``
            - ``banner``
            - ``bio``

        All parameters are optional.

        .. versionchanged:: 1.1
            Can now pass ``None`` to ``voice_channel`` to kick a member from voice.

        .. versionchanged:: 2.0
            The newly member is now optionally returned, if applicable.

        Parameters
        ----------
        nick: :class:`str` | :obj:`None`
            The member's new nickname. Use ``None`` to remove the nickname.
        mute: :class:`bool`
            Indicates if the member should be guild muted or un-muted.
        deafen: :class:`bool`
            Indicates if the member should be guild deafened or un-deafened.
        suppress: :class:`bool`
            Indicates if the member should be suppressed in stage channels.

            .. versionadded:: 1.7

        roles: List[:class:`Role`]
            The member's new list of roles. This *replaces* the roles.
        voice_channel: :class:`VoiceChannel` | :class:`StageChannel` | :obj:`None`
            The voice channel to move the member to.
            Pass ``None`` to kick them from voice.
        reason: :class:`str` | :obj:`None`
            The reason for editing this member. Shows up on the audit log.
        communication_disabled_until: :class:`datetime.datetime` | :obj:`None`
            Temporarily puts the member in timeout until this time. If the value is ``None``, then the user is removed
            from timeout.

            .. versionadded:: 2.0
        bypass_verification: :class:`bool` | :obj:`None`
            Indicates if the member should bypass the guild's verification requirements.

            .. versionadded:: 2.6
        banner: :class:`bytes` | :obj:`None`
            A :term:`py:bytes-like object` representing the banner.
            Could be ``None`` to denote removal of the banner.

            This is only available when editing the bot's own member (i.e. :attr:`Guild.me`).

            .. versionadded:: 2.7
        avatar: :class:`bytes` | :obj:`None`
            A :term:`py:bytes-like object` representing the avatar.
            Could be ``None`` to denote removal of the avatar.

            This is only available when editing the bot's own member (i.e. :attr:`Guild.me`).

            .. versionadded:: 2.7
        bio: :class:`str` | :obj:`None`
            The new bio for the member. Could be ``None`` to denote removal of the bio.

            This is only available when editing the bot's own member (i.e. :attr:`Guild.me`).

            .. versionadded:: 2.7

        Returns
        -------
        :class:`.Member` | :obj:`None`
            The newly updated member, if applicable. This is only returned
            when certain fields are updated.

        Raises
        ------
        Forbidden
            You do not have the proper permissions to the action requested.
        HTTPException
            The operation failed.
        InvalidArgument
            You tried to edit the avatar, banner, or bio of a member that is not the bot.
        """
        http = self._state.http
        guild_id = self.guild.id
        me = self._state.self_id == self.id
        payload: dict[str, Any] = {}
        bot_payload: dict[str, Any] = {}

        if nick is not MISSING:
            nick = nick or ""
            if me:
                bot_payload["nick"] = nick
            else:
                payload["nick"] = nick

        if deafen is not MISSING:
            payload["deaf"] = deafen

        if mute is not MISSING:
            payload["mute"] = mute

        if suppress is not MISSING:
            voice_state_payload = {
                "channel_id": self.voice.channel.id,
                "suppress": suppress,
            }

            if suppress or self.bot:
                voice_state_payload["request_to_speak_timestamp"] = None

            if me:
                await http.edit_my_voice_state(guild_id, voice_state_payload)
            else:
                if not suppress:
                    voice_state_payload["request_to_speak_timestamp"] = (
                        utcnow().isoformat()
                    )

                await http.edit_voice_state(guild_id, self.id, voice_state_payload)

        if voice_channel is not MISSING:
            payload["channel_id"] = voice_channel and voice_channel.id

        if roles is not MISSING:
            payload["roles"] = tuple(r.id for r in roles)

        if communication_disabled_until is not MISSING:
            if communication_disabled_until is not None:
                payload["communication_disabled_until"] = (
                    communication_disabled_until.isoformat()
                )
            else:
                payload["communication_disabled_until"] = communication_disabled_until

        if bypass_verification is not MISSING:
            flags = MemberFlags._from_value(self.flags.value)
            flags.bypasses_verification = bypass_verification
            payload["flags"] = flags.value

        if avatar is not MISSING:
            if avatar is None:
                bot_payload["avatar"] = None
            else:
                bot_payload["avatar"] = utils._bytes_to_base64_data(avatar)

        if banner is not MISSING:
            if banner is None:
                bot_payload["banner"] = None
            else:
                bot_payload["banner"] = utils._bytes_to_base64_data(banner)

        if bio is not MISSING:
            bot_payload["bio"] = bio or ""

        if bot_payload and not me:
            raise InvalidArgument(
                "Can only edit avatar, banner, or bio for the bot's member."
            )

        data = None

        if payload:
            data = await http.edit_member(guild_id, self.id, reason=reason, **payload)
        if bot_payload:
            data = await http.edit_member(guild_id, "@me", reason=reason, **bot_payload)

        if data is None:
            return None

        return Member(data=data, guild=self.guild, state=self._state)

    async def timeout(
        self, until: datetime.datetime | None, *, reason: str | None = None
    ) -> None:
        """|coro|

        Applies a timeout to a member in the guild until a set datetime.

        You must have the :attr:`~Permissions.moderate_members` permission to timeout a member.

        Parameters
        ----------
        until: :class:`datetime.datetime`
            The date and time to timeout the member for. If this is ``None`` then the member is removed from timeout.
        reason: :class:`str` | :obj:`None`
            The reason for doing this action. Shows up on the audit log.

        Raises
        ------
        Forbidden
            You do not have permissions to timeout members.
        HTTPException
            An error occurred doing the request.
        """
        await self.edit(communication_disabled_until=until, reason=reason)

    async def timeout_for(
        self, duration: datetime.timedelta, *, reason: str | None = None
    ) -> None:
        """|coro|

        Applies a timeout to a member in the guild for a set duration. A shortcut method for :meth:`~.timeout`, and
        equivalent to ``timeout(until=datetime.datetime.now(datetime.UTC) + duration, reason=reason)``.

        You must have the :attr:`~Permissions.moderate_members` permission to
        timeout a member.

        Parameters
        ----------
        duration: :class:`datetime.timedelta`
            The duration to timeout the member for.
        reason: :class:`str` | :obj:`None`
            The reason for doing this action. Shows up on the audit log.

        Raises
        ------
        Forbidden
            You do not have permissions to timeout members.
        HTTPException
            An error occurred doing the request.
        """
        await self.timeout(utcnow() + duration, reason=reason)

    async def remove_timeout(self, *, reason: str | None = None) -> None:
        """|coro|

        Removes the timeout from a member.

        You must have the :attr:`~Permissions.moderate_members` permission to
        remove the timeout.

        This is equivalent to calling :meth:`~.timeout` and passing ``None`` to the ``until`` parameter.

        Parameters
        ----------
        reason: :class:`str` | :obj:`None`
            The reason for doing this action. Shows up on the audit log.

        Raises
        ------
        Forbidden
            You do not have permissions to remove the timeout.
        HTTPException
            An error occurred doing the request.
        """
        await self.edit(communication_disabled_until=None, reason=reason)

    async def request_to_speak(self) -> None:
        """|coro|

        Request to speak in the connected channel.

        Only applies to stage channels.

        .. note::

            Requesting members that are not the client is equivalent
            to :attr:`.edit` providing ``suppress`` as ``False``.

        .. versionadded:: 1.7

        Raises
        ------
        Forbidden
            You do not have the proper permissions to the action requested.
        HTTPException
            The operation failed.
        """
        payload = {
            "channel_id": self.voice.channel.id,
            "request_to_speak_timestamp": utcnow().isoformat(),
        }

        if self._state.self_id != self.id:
            payload["suppress"] = False
            await self._state.http.edit_voice_state(self.guild.id, self.id, payload)
        else:
            await self._state.http.edit_my_voice_state(self.guild.id, payload)

    async def move_to(
        self, channel: VocalGuildChannel | None, *, reason: str | None = None
    ) -> None:
        """|coro|

        Moves a member to a new voice channel (they must be connected first).

        You must have the :attr:`~Permissions.move_members` permission to
        use this.

        This raises the same exceptions as :meth:`edit`.

        .. versionchanged:: 1.1
            Can now pass ``None`` to kick a member from voice.

        Parameters
        ----------
        channel: :class:`VoiceChannel` | :class:`StageChannel` | :obj:`None`
            The new voice channel to move the member to.
            Pass ``None`` to kick them from voice.
        reason: :class:`str` | :obj:`None`
            The reason for doing this action. Shows up on the audit log.
        """
        await self.edit(voice_channel=channel, reason=reason)

    async def add_roles(
        self, *roles: Snowflake, reason: str | None = None, atomic: bool = True
    ) -> None:
        r"""|coro|

        Gives the member a number of :class:`Role`\s.

        You must have the :attr:`~Permissions.manage_roles` permission to
        use this, and the added :class:`Role`\s must appear lower in the list
        of roles than the highest role of the member.

        Parameters
        -----------
        \*roles: :class:`abc.Snowflake`
            An argument list of :class:`abc.Snowflake` representing a :class:`Role`
            to give to the member.
        reason: :class:`str` | :obj:`None`
            The reason for adding these roles. Shows up on the audit log.
        atomic: :class:`bool`
            Whether to atomically add roles. This will ensure that multiple
            operations will always be applied regardless of the current
            state of the cache.

        Raises
        -------
        Forbidden
            You do not have permissions to add these roles.
        HTTPException
            Adding roles failed.
        """

        if not atomic:
            new_roles = utils._unique(
                Object(id=r.id) for s in (self.roles[1:], roles) for r in s
            )
            await self.edit(roles=new_roles, reason=reason)
        else:
            req = self._state.http.add_role
            guild_id = self.guild.id
            user_id = self.id
            for role in roles:
                await req(guild_id, user_id, role.id, reason=reason)

    async def remove_roles(
        self, *roles: Snowflake, reason: str | None = None, atomic: bool = True
    ) -> None:
        r"""|coro|

        Removes :class:`Role`\s from this member.

        You must have the :attr:`~Permissions.manage_roles` permission to
        use this, and the removed :class:`Role`\s must appear lower in the list
        of roles than the highest role of the member.

        Parameters
        -----------
        \*roles: :class:`abc.Snowflake`
            An argument list of :class:`abc.Snowflake` representing a :class:`Role`
            to remove from the member.
        reason: :class:`str` | :obj:`None`
            The reason for removing these roles. Shows up on the audit log.
        atomic: :class:`bool`
            Whether to atomically remove roles. This will ensure that multiple
            operations will always be applied regardless of the current
            state of the cache.

        Raises
        -------
        Forbidden
            You do not have permissions to remove these roles.
        HTTPException
            Removing the roles failed.
        """

        if not atomic:
            new_roles = [Object(id=r.id) for r in self.roles[1:]]  # remove @everyone
            for role in roles:
                try:
                    new_roles.remove(Object(id=role.id))
                except ValueError:
                    pass

            await self.edit(roles=new_roles, reason=reason)
        else:
            req = self._state.http.remove_role
            guild_id = self.guild.id
            user_id = self.id
            for role in roles:
                await req(guild_id, user_id, role.id, reason=reason)

    def get_role(self, role_id: int, /) -> Role | None:
        """Returns a role with the given ID from roles which the member has.

        .. versionadded:: 2.0

        Parameters
        ----------
        role_id: :class:`int`
            The ID to search for.

        Returns
        -------
        :class:`Role` | :obj:`None`
            The role or ``None`` if not found in the member's roles.
        """
        return self.guild.get_role(role_id) if self._roles.has(role_id) else None

    async def fetch_permissions(self) -> Permissions:
        """Fetches the member's permissions from Discord, combining their roles and ``@everyone``'s permissions.

        This can be useful if you do not have a populated role cache for whatever reason.

        .. versionadded:: 2.9

        Returns
        -------
        :class:`Permissions`
            The member's permissions in the guild.

        Raises
        ------
        ~discord.Forbidden
            You do not have proper permissions to get the information.
        ~discord.HTTPException
            An error occurred while fetching the information.
        """
        return await self.guild.fetch_permissions_for(self)
