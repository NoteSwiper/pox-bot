from discord import Color, Embed, Interaction, Member

from .....persistence.models.guild_settings_v2 import GuildConfigV2
from .base import GlobalChatCommandContext


class GlobalChatWhitelistCommands(GlobalChatCommandContext):
    async def globalchat_whitelist(
        self,
        interaction: Interaction,
        user: Member,
    ) -> None:
        await interaction.response.defer(ephemeral=True)
        loc = await self.bot.get_locale(interaction)

        database = self.bot.database.guild
        guild = interaction.guild

        if not guild or not database:
            await interaction.followup.send(
                self.bot.internal_translator.T(
                    'error.embeds.database_not_available.description',
                    loc,
                ),
            )
            return

        guild_id = guild.id

        def mutation(config: GuildConfigV2) -> tuple[bool, str | None]:
            global_chat = config.global_chat

            if user.id in global_chat.whitelisted_user_ids:
                return False, 'no_change'

            global_chat.whitelisted_user_ids.append(user.id)
            global_chat.whitelisted_user_ids.sort()

            return True, None

        _, updated, message = await database.mutate_config(guild_id, mutation)

        if not updated and message == 'no_change':
            await interaction.followup.send(
                self.bot.internal_translator.T(
                    'command.global_chat.whitelist.texts.already_whitelisted',
                    loc,
                    {'mention': user.mention},
                ),
                ephemeral=True,
            )
            return

        await self.service.delivery.send_audit_log(
            guild.id,
            title='Global-chat whitelist updated',
            description='A member was added to the moderation whitelist.',
            color=Color.green(),
            fields={
                'Member': f'{user} ({user.id})',
                'Changed by': (f'{interaction.user} ({interaction.user.id})'),
            },
        )

        await interaction.followup.send(
            self.bot.internal_translator.T(
                'command.global_chat.whitelist.texts.whitelisted',
                loc,
                {'mention': user.mention},
            ),
            ephemeral=True,
        )

    async def globalchat_unwhitelist(
        self,
        interaction: Interaction,
        user: Member,
    ) -> None:
        await interaction.response.defer(ephemeral=True)
        loc = await self.bot.get_locale(interaction)

        database = self.bot.database.guild
        guild = interaction.guild

        if not guild or not database:
            await interaction.followup.send(
                self.bot.internal_translator.T(
                    'error.embeds.database_not_available.description',
                    loc,
                ),
            )
            return

        guild_id = guild.id

        def mutate(config: GuildConfigV2) -> tuple[bool, str | None]:
            global_chat = config.global_chat

            if user.id not in global_chat.whitelisted_user_ids:
                return False, 'no_change'

            global_chat.whitelisted_user_ids.remove(user.id)

            return True, None

        _, updated, message = await database.mutate_config(
            guild_id,
            mutate,
        )

        if not updated and message == 'no_change':
            await interaction.followup.send(
                self.bot.internal_translator.T(
                    'command.global_chat.unwhitelist.texts.not_whitelisted',
                    loc,
                    {'mention': user.mention},
                ),
                ephemeral=True,
            )
            return

        await self.service.delivery.send_audit_log(
            guild.id,
            title='Global-chat whitelist updated',
            description='A member was removed from the moderation whitelist.',
            color=Color.orange(),
            fields={
                'Member': f'{user} ({user.id})',
                'Changed by': (f'{interaction.user} ({interaction.user.id})'),
            },
        )

        await interaction.followup.send(
            self.bot.internal_translator.T(
                'command.global_chat.unwhitelist.texts.unwhitelisted',
                loc,
                {'mention': user.mention},
            ),
            ephemeral=True,
        )

    async def globalchat_whitelist_list(
        self,
        interaction: Interaction,
    ) -> None:
        await interaction.response.defer(ephemeral=True)
        loc = await self.bot.get_locale(interaction)

        database = self.bot.database.guild
        guild = interaction.guild

        if not guild or not database:
            await interaction.followup.send(
                self.bot.internal_translator.T(
                    'error.embeds.database_not_available.description',
                    loc,
                ),
            )
            return

        config = await database.get_config(guild.id)
        user_ids = sorted(config.global_chat.whitelisted_user_ids)

        embed = Embed(
            title=self.bot.internal_translator.T(
                'command.global_chat.whitelist_list.embeds.default.title',
                loc,
            ),
            description=(
                '\n'.join(f'<@{user_id}> (`{user_id}`)' for user_id in user_ids)
                if user_ids
                else self.bot.internal_translator.T(
                    'command.global_chat.whitelist_list.embeds.default.description',
                    loc,
                )
            ),
            color=Color.blurple(),
        )

        await interaction.followup.send(
            embed=embed,
            ephemeral=True,
        )
