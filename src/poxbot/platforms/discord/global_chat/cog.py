import asyncio
from contextlib import suppress
from datetime import datetime
from typing import Literal

from discord import (
    Color,
    Forbidden,
    HTTPException,
    Interaction,
    Member,
    Message,
    NotFound,
    RawBulkMessageDeleteEvent,
    RawMessageDeleteEvent,
    TextChannel,
    Thread,
    app_commands,
)
from discord.ext import commands, tasks
from pytz import UTC

from poxbot.application import PoxBot

from ....persistence.models.guild_settings_v2 import AntiMessageFilter, AntiSpamFilter
from ....services.spam import AntiSpamManager
from ..checks.is_owner import is_bot_owner
from .commands.configuration import GlobalChatConfigurationCommands
from .commands.review import GlobalChatReviewCommands
from .commands.status import GlobalChatStatusCommands
from .commands.whitelist import GlobalChatWhitelistCommands
from .service import GlobalChatService
from .utils import _find_emojis, _is_emoji_spam


class GlobalChatCog(commands.Cog):
    def __init__(
        self,
        bot: PoxBot,
        service: GlobalChatService,
    ) -> None:
        self.bot = bot
        self.service = service

        self.configuration_commands = GlobalChatConfigurationCommands(
            bot,
            service,
        )
        self.review_commands = GlobalChatReviewCommands(bot, service)
        self.status_commands = GlobalChatStatusCommands(bot, service)
        self.whitelist_commands = GlobalChatWhitelistCommands(bot, service)

    group = app_commands.Group(
        name='globalchat',
        description=app_commands.locale_str('command.global_chat.description'),
        guild_only=True,
    )

    async def cog_load(self) -> None:
        self.cleanup_antispam.start()

    async def cog_unload(self) -> None:
        task = self.cleanup_antispam.get_task()
        self.cleanup_antispam.cancel()

        if task is not None:
            with suppress(asyncio.CancelledError):
                await task

    @tasks.loop(seconds=30)
    async def cleanup_antispam(self) -> None:
        self.bot.spam.cleanup()

        for guild_id, manager in tuple(
            self.service.antispam_managers.items()
        ):
            manager.cleanup()

            if not manager.user_message_timestamps:
                del self.service.antispam_managers[guild_id]

    @commands.Cog.listener()
    async def on_message(self, message: Message):
        db_manager = self.bot.database
        if message.author.bot or not message.guild or not db_manager.guild:
            return

        config = await db_manager.guild.get_config(message.guild.id)

        global_chat = config.global_chat
        if (
            not global_chat
            or not global_chat.enabled
            or message.channel.id != global_chat.channel_id
        ):
            return

        filtering = config.filtering
        anti_message_setting = filtering.filters.get('anti_message')
        if (
            filtering.enabled
            and isinstance(anti_message_setting, AntiMessageFilter)
            and anti_message_setting.enabled
            and message.author.id in anti_message_setting.blocked_user_ids
        ):
            return

        restrictions = await db_manager.guild.get_moderation_entries(
            item_type='user',
            item_scope=(message.guild.id, -1, -2),
        )

        now = datetime.now(UTC).timestamp()
        restriction = next(
            (
                entry
                for entry in restrictions
                if entry.value == str(message.author.id)
                and (entry.expires_at is None or entry.expires_at > now)
            ),
            None,
        )

        if restriction is not None:
            return

        filtering = config.filtering
        antispam_setting = filtering.filters.get('anti_spam')

        if (
            filtering.enabled
            and antispam_setting
            and isinstance(antispam_setting, AntiSpamFilter)
            and antispam_setting.enabled
        ):
            if message.guild.id not in self.service.antispam_managers:
                self.service.antispam_managers[message.guild.id] = AntiSpamManager(
                    database_manager=db_manager,
                    time_window=antispam_setting.window_length,
                    max_messages_per_window=antispam_setting.messages_per_window,
                )

            manager = self.service.antispam_managers[message.guild.id]

            manager.time_window = antispam_setting.window_length
            manager.max_messages_per_window = antispam_setting.messages_per_window

            manager.record_message(message.author)

            if manager.is_spamming(message.author):
                self.service.record_counter(
                    name='bot_global_chat_messages_total',
                    description=(
                        'Total count of messages sent to the global chat system'
                    ),
                    labels={'guild_id': str(message.guild.id), 'status': 'spam'},
                )
                await self.service.handle_spam(message)
                return

        is_whitelisted = message.author.id in global_chat.whitelisted_user_ids
        if not is_whitelisted:
            emoji_matches = _find_emojis(message.content)
            emoji_tokens = [token for _, _, token in emoji_matches]
            if _is_emoji_spam(message.content, emoji_matches) or (
                self.service.emoji_spam_tracker.is_spamming(
                    (message.guild.id, message.author.id),
                    emoji_tokens,
                )
            ):
                self.service.record_counter(
                    name='bot_global_chat_messages_total',
                    description=(
                        'Total count of messages sent to the global chat system'
                    ),
                    labels={'guild_id': str(message.guild.id), 'status': 'emoji_spam'},
                )
                await self.service.handle_spam(message)
                return

        await self.service.delivery.broadcast_global_message(message, config=config)

    @commands.Cog.listener()
    async def on_raw_message_delete(self, payload: RawMessageDeleteEvent) -> None:
        if payload.guild_id is None:
            return

        await self._handle_global_chat_message_deletion(
            payload.message_id,
            origin_guild_id=payload.guild_id,
        )

    @commands.Cog.listener()
    async def on_raw_bulk_message_delete(
        self,
        payload: RawBulkMessageDeleteEvent,
    ) -> None:
        if payload.guild_id is None:
            return

        for message_id in payload.message_ids:
            await self._handle_global_chat_message_deletion(
                message_id,
                origin_guild_id=payload.guild_id,
            )

    async def _handle_global_chat_message_deletion(
        self,
        message_id: int,
        *,
        origin_guild_id: int,
    ) -> None:
        database = self.bot.database.guild
        if database is None:
            return

        origin_message_id = await database.get_global_chat_origin_message_id(
            message_id,
        )
        if origin_message_id is None or origin_message_id != message_id:
            return

        replicas: dict[int, tuple[int, int]] = await database.get_global_chat_replicas(
            origin_message_id
        )
        deleted_count = 0
        failed_count = 0
        for replica_guild_id, (
            replica_channel_id,
            replica_message_id,
        ) in replicas.items():
            if replica_message_id == origin_message_id:
                continue

            channel = self.bot.get_channel(replica_channel_id)
            if channel is None:
                try:
                    channel = await self.bot.fetch_channel(replica_channel_id)
                except NotFound:
                    continue
                except Forbidden:
                    self.service.logger.warning(
                        'Cannot access global-chat replica channel %s',
                        replica_channel_id,
                    )
                    continue
                except HTTPException:
                    self.service.logger.exception(
                        'Failed to fetch global-chat replica channel %s',
                        replica_channel_id,
                    )
                    continue

            if not isinstance(channel, (TextChannel, Thread)):
                continue

            try:
                await channel.get_partial_message(replica_message_id).delete()
                deleted_count += 1
            except NotFound:
                pass
            except Forbidden:
                failed_count += 1
                self.service.logger.warning(
                    'Cannot delete global-chat replica message %s in channel %s',
                    replica_message_id,
                    replica_channel_id,
                )
                await self.service.delivery.send_audit_log(
                    replica_guild_id,
                    title='Global-chat replica deletion failed',
                    description=(
                        'The bot lacks permission to delete a mirrored message.'
                    ),
                    color=Color.red(),
                    fields={'Origin message ID': str(origin_message_id)},
                )
            except HTTPException:
                failed_count += 1
                self.service.logger.exception(
                    'Failed to delete global-chat replica message %s in channel %s',
                    replica_message_id,
                    replica_channel_id,
                )
                await self.service.delivery.send_audit_log(
                    replica_guild_id,
                    title='Global-chat replica deletion failed',
                    description=(
                        'Discord returned an error while deleting a mirrored message.'
                    ),
                    color=Color.red(),
                    fields={'Origin message ID': str(origin_message_id)},
                )

        await database.delete_global_chat_message_references(origin_message_id)

    @group.command(
        name='setup',
        description=app_commands.locale_str(
            'command.global_chat.setup.description',
        ),
    )
    @app_commands.describe(
        channel=app_commands.locale_str(
            'command.global_chat.setup.parameters.channel',
        ),
    )
    @app_commands.checks.has_permissions(manage_channels=True)
    async def globalchat_setup(
        self,
        interaction: Interaction,
        channel: TextChannel,
    ) -> None:
        await self.configuration_commands.globalchat_setup(
            interaction,
            channel,
        )

    @group.command(
        name='delivery',
        description=app_commands.locale_str(
            'command.global_chat.delivery.description',
        ),
    )
    @app_commands.describe(
        mode=app_commands.locale_str(
            'command.global_chat.delivery.parameters.mode',
        ),
    )
    @app_commands.checks.has_permissions(manage_guild=True)
    async def globalchat_delivery(
        self,
        interaction: Interaction,
        mode: Literal['bot', 'webhook'],
    ) -> None:
        await self.configuration_commands.globalchat_delivery(
            interaction,
            mode,
        )

    @group.command(
        name='silent',
        description=app_commands.locale_str(
            'command.global_chat.silentmode.description',
        ),
    )
    @app_commands.checks.has_permissions(manage_guild=True)
    async def globalchat_set_silent(
        self,
        interaction: Interaction,
        value: bool,
    ) -> None:
        await self.configuration_commands.globalchat_set_silent(
            interaction,
            value,
        )

    @group.command(
        name='toggle',
        description=app_commands.locale_str(
            'command.global_chat.toggle.description',
        ),
    )
    @app_commands.checks.has_permissions(manage_guild=True)
    async def globalchat_toggle(
        self,
        interaction: Interaction,
    ) -> None:
        await self.configuration_commands.globalchat_toggle(interaction)

    @group.command(
        name='status',
        description=app_commands.locale_str(
            'command.global_chat.status.description',
        ),
    )
    async def globalchat_status(
        self,
        interaction: Interaction,
    ) -> None:
        await self.status_commands.globalchat_status(interaction)

    @group.command(
        name='pending',
        description=app_commands.locale_str(
            'command.global_chat.pending.description',
        ),
    )
    @app_commands.checks.has_permissions(manage_messages=True)
    async def globalchat_pending(
        self,
        interaction: Interaction,
    ) -> None:
        await self.status_commands.globalchat_pending(interaction)

    @group.command(
        name='review',
        description=app_commands.locale_str(
            'command.global_chat.review.description',
        ),
    )
    @app_commands.describe(
        message_id=app_commands.locale_str(
            'command.global_chat.review.parameters.message_id',
        ),
        decision=app_commands.locale_str(
            'command.global_chat.review.parameters.decision',
        ),
    )
    @app_commands.choices(
        decision=[
            app_commands.Choice(
                name=app_commands.locale_str(
                    'command.global_chat.review.choices.approve',
                ),
                value='approve',
            ),
            app_commands.Choice(
                name=app_commands.locale_str(
                    'command.global_chat.review.choices.deny',
                ),
                value='deny',
            ),
        ],
    )
    @app_commands.checks.has_permissions(manage_messages=True)
    async def globalchat_review(
        self,
        interaction: Interaction,
        message_id: str,
        decision: app_commands.Choice[str],
    ) -> None:
        await self.review_commands.globalchat_review(
            interaction,
            message_id,
            decision,
        )

    @group.command(
        name='whitelist',
        description=app_commands.locale_str(
            'command.global_chat.whitelist.description',
        ),
    )
    @app_commands.describe(
        user=app_commands.locale_str(
            'command.global_chat.whitelist.parameters.user',
        ),
    )
    @app_commands.checks.has_permissions(manage_guild=True)
    @is_bot_owner()
    async def globalchat_whitelist(
        self,
        interaction: Interaction,
        user: Member,
    ) -> None:
        await self.whitelist_commands.globalchat_whitelist(
            interaction,
            user,
        )

    @group.command(
        name='unwhitelist',
        description=app_commands.locale_str(
            'command.global_chat.unwhitelist.description',
        ),
    )
    @app_commands.describe(
        user=app_commands.locale_str(
            'command.global_chat.unwhitelist.parameters.user',
        ),
    )
    @app_commands.checks.has_permissions(manage_guild=True)
    async def globalchat_unwhitelist(
        self,
        interaction: Interaction,
        user: Member,
    ) -> None:
        await self.whitelist_commands.globalchat_unwhitelist(
            interaction,
            user,
        )

    @group.command(
        name='whitelist_list',
        description=app_commands.locale_str(
            'command.global_chat.whitelist_list.description',
        ),
    )
    @app_commands.checks.has_permissions(manage_guild=True)
    async def globalchat_whitelist_list(
        self,
        interaction: Interaction,
    ) -> None:
        await self.whitelist_commands.globalchat_whitelist_list(interaction)
