from discord import (
    Color,
    Forbidden,
    HTTPException,
    Interaction,
    NotFound,
    TextChannel,
    Thread,
    app_commands,
)

from .base import GlobalChatCommandContext


class GlobalChatReviewCommands(GlobalChatCommandContext):
    async def globalchat_review(
        self,
        interaction: Interaction,
        message_id: str,
        decision: app_commands.Choice[str],
    ):
        await interaction.response.defer(ephemeral=True)
        loc = await self.bot.get_locale(interaction)

        if not interaction.guild or not self.bot.database.guild:
            return await interaction.followup.send(
                self.bot.internal_translator.T(
                    'error.embeds.database_not_available.description',
                    loc,
                ),
            )

        try:
            parsed_message_id = int(message_id)
        except ValueError:
            return await interaction.followup.send(
                self.bot.internal_translator.T(
                    'command.global_chat.review.responses.invalid_id',
                    loc,
                ),
            )

        database = self.bot.database.guild
        guild_id = interaction.guild.id
        case = await database.get_global_chat_moderation_case(
            guild_id,
            parsed_message_id,
        )
        if case is None or case.status != 'pending':
            return await interaction.followup.send(
                self.bot.internal_translator.T(
                    'command.global_chat.review.responses.not_pending',
                    loc,
                ),
            )

        if decision.value == 'deny':
            resolved = await database.resolve_global_chat_moderation_case(
                guild_id=guild_id,
                message_id=parsed_message_id,
                status='denied',
                reviewer_id=interaction.user.id,
            )
            if resolved:
                await self.service.delivery.send_audit_log(
                    guild_id,
                    title='Global-chat message review denied',
                    description=f'Message `{parsed_message_id}` was denied by review.',
                    color=Color.red(),
                    fields={'Reviewer ID': str(interaction.user.id)},
                )
            response_key = 'denied' if resolved else 'already_reviewed'
            return await interaction.followup.send(
                self.bot.internal_translator.T(
                    f'command.global_chat.review.responses.{response_key}',
                    loc,
                ),
            )

        channel = interaction.guild.get_channel_or_thread(case.channel_id)
        try:
            if channel is None:
                channel = await self.bot.fetch_channel(case.channel_id)
            if not isinstance(channel, (TextChannel, Thread)):
                return await interaction.followup.send(
                    self.bot.internal_translator.T(
                        'command.global_chat.review.responses.source_unavailable',
                        loc,
                    ),
                )
            original = await channel.fetch_message(case.message_id)
        except NotFound:
            await database.resolve_global_chat_moderation_case(
                guild_id=guild_id,
                message_id=parsed_message_id,
                status='stale',
                reviewer_id=interaction.user.id,
            )
            return await interaction.followup.send(
                self.bot.internal_translator.T(
                    'command.global_chat.review.responses.message_missing',
                    loc,
                ),
            )
        except Forbidden:
            return await interaction.followup.send(
                self.bot.internal_translator.T(
                    'command.global_chat.review.responses.source_unavailable',
                    loc,
                ),
            )
        except HTTPException:
            self.service.logger.exception(
                'Failed to fetch pending global-chat message %s',
                parsed_message_id,
            )
            return await interaction.followup.send(
                self.bot.internal_translator.T(
                    'command.global_chat.review.responses.failed',
                    loc,
                ),
            )

        if (
            self.service.moderation._message_fingerprint(original)
            != case.message_fingerprint
        ):
            await database.resolve_global_chat_moderation_case(
                guild_id=guild_id,
                message_id=parsed_message_id,
                status='stale',
                reviewer_id=interaction.user.id,
            )
            return await interaction.followup.send(
                self.bot.internal_translator.T(
                    'command.global_chat.review.responses.message_changed',
                    loc,
                ),
            )

        resolved = await database.resolve_global_chat_moderation_case(
            guild_id=guild_id,
            message_id=parsed_message_id,
            status='approved',
            reviewer_id=interaction.user.id,
        )
        if not resolved:
            return await interaction.followup.send(
                self.bot.internal_translator.T(
                    'command.global_chat.review.responses.already_reviewed',
                    loc,
                ),
            )

        await self.service.delivery.broadcast_global_message(original, approved=True)
        await self.service.delivery.send_audit_log(
            guild_id,
            title='Global-chat message review approved',
            description=f'Message `{parsed_message_id}` was approved and broadcast.',
            color=Color.green(),
            fields={'Reviewer ID': str(interaction.user.id)},
        )
        return await interaction.followup.send(
            self.bot.internal_translator.T(
                'command.global_chat.review.responses.approved',
                loc,
            ),
        )
