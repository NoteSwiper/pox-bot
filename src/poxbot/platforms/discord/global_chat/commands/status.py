from discord import Color, Embed, Interaction

from .....persistence.models.guild_settings_v2 import (
    AntiSpamFilter,
    GlobalChatDeliveryType,
    ProfanityFilter,
)
from ..utils import _censor_server_name
from .base import GlobalChatCommandContext


class GlobalChatStatusCommands(GlobalChatCommandContext):
    async def globalchat_status(self, interaction: Interaction):
        await interaction.response.defer()
        loc = await self.bot.get_locale(interaction)
        if not interaction.guild or not self.bot.database.guild:
            return await interaction.followup.send(
                self.bot.internal_translator.T(
                    'error.embeds.database_not_available.description',
                    loc,
                ),
            )
        config = await self.bot.database.guild.get_config(interaction.guild.id)
        gc = config.global_chat
        channel_mention = (
            f'<#{gc.channel_id}>'
            if gc.channel_id
            else self.bot.internal_translator.T('text.unset', loc)
        )
        status_text = self.bot.internal_translator.T(
            'text.run_status.running' if gc.enabled else 'text.run_status.stopped',
            loc,
        )
        embed = Embed(
            title=self.bot.internal_translator.T(
                'command.global_chat.status.embeds.default.title',
                loc,
                guild_name=_censor_server_name(
                    interaction.guild.name,
                    self.bot.resources.profanity_filter.is_profane,
                ),
            ),
            color=Color.blue(),
        )
        embed.add_field(
            name=self.bot.internal_translator.T('label.global_chat_status', loc),
            value=status_text,
            inline=False,
        )
        embed.add_field(
            name=self.bot.internal_translator.T('label.global_chat_channel', loc),
            value=channel_mention,
            inline=False,
        )
        embed.add_field(
            name='Delivery mode',
            value=(
                'Webhook'
                if gc.message_delivery_type == GlobalChatDeliveryType.webhook
                else 'Bot'
            ),
            inline=False,
        )
        embed.add_field(
            name='Silent mode',
            value='Enabled' if gc.silent else 'Disabled',
            inline=False,
        )
        embed.add_field(
            name='Server log channel',
            value=(
                f'<#{config.logs.channel_id}>'
                if config.logs.enabled and config.logs.channel_id is not None
                else 'Disabled'
            ),
            inline=False,
        )
        filtering = config.filtering
        if filtering and filtering.enabled:
            antispam = filtering.filters.get('anti_spam')
            if antispam and antispam.enabled and isinstance(antispam, AntiSpamFilter):
                embed.add_field(
                    name=self.bot.internal_translator.T(
                        'label.global_chat_antispam',
                        loc,
                    ),
                    value=self.bot.internal_translator.T(
                        'command.global_chat.status.labels.anti_spam',
                        loc,
                        {
                            'per': antispam.window_length,
                            'count': antispam.messages_per_window,
                        },
                    ),
                    inline=False,
                )
            profanity = filtering.filters.get('profanity')
            if (
                profanity
                and profanity.enabled
                and isinstance(profanity, ProfanityFilter)
            ):
                embed.add_field(
                    name=self.bot.internal_translator.T(
                        'label.global_chat_profanity_filter',
                        loc,
                    ),
                    value=self.bot.internal_translator.T(
                        'command.global_chat.status.labels.profanity_filter',
                        loc,
                    ),
                    inline=False,
                )
        await interaction.followup.send(embed=embed)
        return None

    async def globalchat_pending(self, interaction: Interaction):
        await interaction.response.defer(ephemeral=True)
        loc = str(await self.bot.get_locale(interaction))
        if not interaction.guild or not self.bot.database.guild:
            return await interaction.followup.send(
                self.bot.internal_translator.T(
                    'error.embeds.database_not_available.description',
                    loc,
                ),
            )
        cases = await self.bot.database.guild.get_pending_global_chat_moderation_cases(
            interaction.guild.id,
        )
        if not cases:
            return await interaction.followup.send(
                self.bot.internal_translator.T(
                    'command.global_chat.pending.responses.empty',
                    loc,
                ),
            )
        embed = Embed(
            title=self.bot.internal_translator.T(
                'command.global_chat.pending.embeds.default.title',
                loc,
            ),
            description=self.bot.internal_translator.T(
                'command.global_chat.pending.embeds.default.description',
                loc,
            ),
            color=Color.orange(),
        )
        for case in cases:
            message_link = (
                f'https://discord.com/channels/{case.guild_id}/'
                f'{case.channel_id}/{case.message_id}'
            )
            reason_labels = self.service.moderation.get_moderation_reason_labels(
                case.reason_codes,
                loc,
            )
            separator = '、' if loc.lower().startswith('ja') else '; '
            reason_text = separator.join(reason_labels) or (
                self.bot.internal_translator.T(
                    'text.moderation.global_chat.reasons.indicator_match',
                    loc,
                )
            )
            embed.add_field(
                name=str(case.message_id),
                value=self.bot.internal_translator.T(
                    'command.global_chat.pending.embeds.default.case',
                    loc,
                    message_link=message_link,
                    reasons=reason_text,
                ),
                inline=False,
            )
        await interaction.followup.send(embed=embed)
        return None
