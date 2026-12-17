from typing import cast

from discord import (
    ButtonStyle,
    Embed,
    Interaction,
    SelectOption,
    TextStyle,
    app_commands,
    ui,
)
from discord.ext import commands

from ....application import PoxBot
from ....persistence.database import SettingsDatabase
from ....persistence.models import SettingsData
from ....persistence.models.user_settings import BotInfoFormat
from ....shared.utils.embed import EmbedFactory


class EmbedColorModal(ui.Modal):
    def __init__(self, view: 'LocalizedSettingsView'):
        super().__init__(title='Embed color', timeout=180)
        self.view = view
        self.color = ui.TextInput(
            label='Hex color',
            placeholder='#RRGGBB',
            default=view.data.embed_color,
            required=True,
            min_length=6,
            max_length=7,
            style=TextStyle.short,
        )
        self.add_item(self.color)

    async def on_submit(self, interaction: Interaction) -> None:
        color = str(self.color.value).strip()

        if not SettingsData.is_valid_embed_color(color):
            await interaction.response.send_message(
                'Enter a hexadecimal color such as #RRGGBB.',
                ephemeral=True,
            )
            return

        self.view.data.embed_color = SettingsData.normalize_embed_color(color)
        await self.view.db.set_settings(self.view.user_id, self.view.data)
        self.view.build_ui()
        await interaction.response.edit_message(
            embed=self.view.create_embed(),
            view=self.view,
        )


class LocalizedSettingsView(ui.View):
    def __init__(
        self,
        bot: PoxBot,
        user_id: int,
        initial_data: SettingsData,
        db_manager: SettingsDatabase,
    ):
        super().__init__(timeout=180)
        self.bot = bot
        self.user_id = user_id
        self.data = initial_data
        self.db = db_manager

        self.build_ui()

    def build_ui(self):
        self.clear_items()
        self.add_language_menu()
        self.add_bot_info_format_menu()
        self.add_embed_color_button()

    def add_language_menu(self):
        options = self.bot.i18n_manager.get_select_options(self.data.locale)

        select_menu = ui.Select(placeholder='Select Language', options=options, row=0)

        select_menu.callback = self.on_language_select
        self.add_item(select_menu)

    def add_bot_info_format_menu(self):
        loc = self.data.locale
        options = [
            SelectOption(
                label=self.bot.internal_translator.T(
                    'settings.fields.bot_info_format.options.components',
                    loc,
                ),
                value='components',
            ),
            SelectOption(
                label=self.bot.internal_translator.T(
                    'settings.fields.bot_info_format.options.embed',
                    loc,
                ),
                value='embed',
            ),
            SelectOption(
                label=self.bot.internal_translator.T(
                    'settings.fields.bot_info_format.options.code_block',
                    loc,
                ),
                value='code_block',
            ),
        ]
        select_menu = ui.Select(
            placeholder=self.bot.internal_translator.T(
                'settings.fields.bot_info_format.placeholder',
                loc,
            ),
            options=options,
            row=1,
        )
        select_menu.callback = self.on_bot_info_format_select
        self.add_item(select_menu)

    def add_embed_color_button(self):
        button = ui.Button(
            label=self.bot.internal_translator.T(
                'settings.buttons.embed_color',
                self.data.locale,
            ),
            style=ButtonStyle.primary,
            row=2,
        )
        button.callback = self.on_embed_color_button
        self.add_item(button)

    async def on_language_select(self, interaction: Interaction):
        if interaction.data and 'values' in interaction.data:
            selected_locale = interaction.data['values'][0]
        else:
            selected_locale = self.data.locale

        if isinstance(selected_locale, list):
            selected_locale = selected_locale[0]

        normalized = self.bot.i18n_manager.normalize_language_code(selected_locale)
        self.data.locale = normalized

        await self.db.set_settings(self.user_id, self.data)

        self.build_ui()
        await interaction.response.edit_message(embed=self.create_embed(), view=self)

    async def on_bot_info_format_select(self, interaction: Interaction):
        if interaction.data and 'values' in interaction.data:
            selected_format = interaction.data['values'][0]
        else:
            selected_format = self.data.bot_info_format

        if selected_format not in {'components', 'embed', 'code_block'}:
            selected_format = 'components'

        self.data.bot_info_format = cast(BotInfoFormat, selected_format)
        await self.db.set_settings(self.user_id, self.data)
        self.build_ui()
        await interaction.response.edit_message(embed=self.create_embed(), view=self)

    async def on_embed_color_button(self, interaction: Interaction):
        await interaction.response.send_modal(EmbedColorModal(self))

    def create_embed(self) -> Embed:
        loc = self.data.locale

        embed = EmbedFactory.create(
            self.data.embed_color,
            title=self.bot.internal_translator.T('settings.title', loc),
        )

        info = self.bot.i18n_manager.lang_info.get(loc, {'name': loc, 'emoji': '🌐'})
        emoji = info.get('emoji', '🌐')
        name = info.get('display', info.get('name', 'Unknown'))
        lang_display = f'{emoji} {name}'

        embed.description = (
            f'{self.bot.internal_translator.T("settings.header_description", loc)}\n\n'
            f'**{
                self.bot.internal_translator.T(
                    "settings.fields.locale", loc, {"lang_code": lang_display}
                )
            }\n\n'
            f'**{
                self.bot.internal_translator.T(
                    "settings.fields.embed_color", loc, {"hex": self.data.embed_color}
                )
            }\n\n'
            f'**{
                self.bot.internal_translator.T(
                    "settings.fields.bot_info_format.label",
                    loc,
                    {"format": self.data.bot_info_format},
                )
            }'
        )

        embed.set_footer(text=f'{self.bot.internal_translator.T("settings.page", loc)}')
        return embed


class SettingsCog(commands.Cog):
    def __init__(self, bot) -> None:
        self.bot: PoxBot = bot

    @app_commands.command(
        name='settings',
        description=app_commands.locale_str('command.settings.description'),
    )
    async def show_settings(self, interaction: Interaction):
        loc = (
            await self.bot.database.settings.get_locale(interaction)
            if self.bot.database.settings
            else interaction.locale
        )
        embed = EmbedFactory.create(SettingsData().embed_color)

        if not self.bot.database.settings:
            embed.description = self.bot.internal_translator.T(
                'error.embeds.no_connection.description',
                loc,
            )
            return await interaction.response.send_message(embed=embed)

        data = await self.bot.database.settings.get_settings(interaction.user.id)

        self.bot.logger.debug('BEFORE DISPLAY: %s %s', data.locale, type(data.locale))
        view = LocalizedSettingsView(
            self.bot,
            interaction.user.id,
            data,
            self.bot.database.settings,
        )

        await interaction.response.send_message(
            embed=view.create_embed(),
            view=view,
            ephemeral=True,
        )


async def setup(bot):
    await bot.add_cog(SettingsCog(bot))
