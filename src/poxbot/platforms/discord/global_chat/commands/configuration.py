from typing import Literal

from discord import Interaction, TextChannel

from .....persistence.models.guild_settings_v2 import (
    GlobalChatDeliveryType,
    GuildConfigV2,
)
from .base import GlobalChatCommandContext


class GlobalChatConfigurationCommands(GlobalChatCommandContext):
    async def globalchat_setup(
        self, interaction: Interaction, channel: TextChannel
    ) -> None:
        await interaction.response.defer(ephemeral=True)
        loc = await self.bot.get_locale(interaction)

        database = self.bot.database.guild

        if not interaction.guild or not database:
            await interaction.followup.send(
                self.bot.internal_translator.T(
                    'error.embeds.database_not_available.description',
                    loc,
                ),
            )
            return

        guild_id = interaction.guild.id

        def configure(config: GuildConfigV2) -> tuple[bool, str | None]:
            config.global_chat.channel_id = channel.id
            config.global_chat.enabled = True

            return True, None

        await database.mutate_config(guild_id, configure)
        await self.service.delivery.send_audit_log(
            guild_id,
            title='Global chat configured',
            description=f'The global-chat channel was set to {channel.mention}.',
            fields={'Changed by user ID': str(interaction.user.id)},
        )

        await interaction.followup.send(
            self.bot.internal_translator.T(
                'command.global_chat.setup.embeds.default.description',
                loc,
                channel=channel.mention,
            ),
        )

    async def globalchat_delivery(
        self,
        interaction: Interaction,
        mode: Literal['bot', 'webhook'],
    ) -> None:
        await interaction.response.defer(ephemeral=True)
        loc = await self.bot.get_locale(interaction)

        database = self.bot.database.guild

        if not interaction.guild or not database:
            await interaction.followup.send(
                self.bot.internal_translator.T(
                    'error.embeds.database_not_available.description',
                    loc,
                ),
            )
            return

        guild_id = interaction.guild.id

        def mutation(config: GuildConfigV2) -> tuple[bool, str | None]:
            global_chat = config.global_chat

            if not global_chat.enabled:
                return False, 'not_configured'

            delivery_type = (
                GlobalChatDeliveryType.webhook
                if mode.lower() == 'webhook'
                else GlobalChatDeliveryType.bot
            )
            config.global_chat.message_delivery_type = delivery_type
            return True, None

        _, updated, message = await database.mutate_config(guild_id, mutation)

        if not updated and message == 'not_configured':
            await interaction.followup.send(
                self.bot.internal_translator.T(
                    'error.embeds.feature_not_available.description',
                    loc,
                ),
            )
            return

        await self.service.delivery.send_audit_log(
            guild_id,
            title='Global-chat delivery mode changed',
            description=f'Delivery mode changed to {mode.lower()}.',
            fields={'Changed by user ID': str(interaction.user.id)},
        )

        await interaction.followup.send(
            self.bot.internal_translator.T(
                'command.global_chat.delivery.texts.success',
                loc,
                {'mode': mode.capitalize()},
            )
        )

    async def globalchat_set_silent(self, interaction: Interaction, value: bool):
        await interaction.response.defer(ephemeral=True)
        loc = await self.bot.get_locale(interaction)

        database = self.bot.database.guild

        if not interaction.guild or not database:
            return await interaction.followup.send(
                self.bot.internal_translator.T(
                    'error.embeds.database_not_available.description',
                    loc,
                ),
            )

        guild_id = interaction.guild.id

        def mutation(config: GuildConfigV2) -> tuple[bool, str | None]:
            global_chat = config.global_chat

            if not global_chat.enabled:
                return False, 'not_configured'

            config.global_chat.silent = value
            return True, None

        config, updated, message = await database.mutate_config(guild_id, mutation)

        if not updated and message == 'not_configured':
            return await interaction.followup.send(
                self.bot.internal_translator.T(
                    'error.embeds.feature_not_available.description',
                    loc,
                ),
            )

        await self.service.delivery.send_audit_log(
            guild_id,
            title='Global-chat silent mode changed',
            description=f'Silent mode is now {"enabled" if value else "disabled"}.',
            fields={'Changed by user ID': str(interaction.user.id)},
        )

        status_text = self.bot.internal_translator.T(
            'text.boolean.true' if config.global_chat.silent else 'text.boolean.false',
            loc,
        )
        await interaction.followup.send(
            self.bot.internal_translator.T(
                'command.global_chat.silentmode.embeds.default.description',
                loc,
                toggle=status_text,
            ),
        )
        return None

    async def globalchat_toggle(self, interaction: Interaction):
        await interaction.response.defer(ephemeral=True)
        loc = await self.bot.get_locale(interaction)

        database = self.bot.database.guild

        if not interaction.guild or not database:
            return await interaction.followup.send(
                self.bot.internal_translator.T(
                    'error.embeds.database_not_available.description',
                    loc,
                ),
            )

        guild_id = interaction.guild.id

        def toggle(config: GuildConfigV2) -> tuple[bool, str | None]:
            global_chat = config.global_chat

            if not global_chat.channel_id:
                return False, 'not_configured'

            global_chat.enabled = not global_chat.enabled
            return True, None

        config, toggled, message = await database.mutate_config(guild_id, toggle)

        if not toggled and message == 'not_configured':
            return await interaction.followup.send(
                self.bot.internal_translator.T(
                    'error.embeds.feature_not_available.description',
                    loc,
                ),
            )

        await self.service.delivery.send_audit_log(
            guild_id,
            title='Global chat toggled',
            description=(
                f'Global chat is now '
                f'{"enabled" if config.global_chat.enabled else "disabled"}.'
            ),
            fields={'Changed by user ID': str(interaction.user.id)},
        )

        status_text = self.bot.internal_translator.T(
            'text.boolean.true' if config.global_chat.enabled else 'text.boolean.false',
            loc,
        )
        await interaction.followup.send(
            self.bot.internal_translator.T(
                'command.global_chat.toggle.embeds.default.description',
                loc,
                status_text=status_text,
            ),
        )
        return None
