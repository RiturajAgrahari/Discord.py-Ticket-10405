import discord
from datetime import datetime
from constant import ASSETS, BASIC_TIMEOUT, HERO_HOT_LIST_ROLE_OPTIONS, HERO_HOT_LIST_RANK_OPTIONS, EMOJI
import weakref


class HeroHotListLayout(discord.ui.LayoutView):
    """The main UI component layout for the hero hot list."""

    def __init__(
        self,
        main_interaction: discord.Interaction,
        list_range: range,
        list_type: str,
        heroes: list[dict],
        active_role: str = 'ALL',
        order_by: str = 'Pick-Rate-Desc',
        private: bool = False,
    ):
        """Setting up timeout."""
        super().__init__(timeout=(BASIC_TIMEOUT.seconds - 1) if private else None)
        self.main_interaction = main_interaction

        # ("UPDATE TIME", "YYYY / MM / DD")
        update_time_title, update_time_value = str(main_interaction.client.hero_hot_list.get('update_time')).split(':')
        # ("YYYY", "MM", "DD")
        update_year, update_month, update_date = update_time_value.split('/')
        update_timestamp = datetime(year=int(update_year), month=int(update_month), day=int(update_date)).timestamp()

        # Preparing the whole component.
        container = discord.ui.Container()
        # Adding Hero Hot List Header to the Component.
        container.add_item(discord.ui.Section(
            f"# HERO HOT LIST\n-# {update_time_title} : <t:{int(update_timestamp)}:D>",
            accessory=discord.ui.Button(
                label="Hero Hot List",
                style=discord.ButtonStyle.url,
                url=ASSETS.get('HERO_HOT_LIST_PAGE_URL')
            )))
        # Adding Hero Hot List Banner Image to the Component.
        container.add_item(discord.ui.MediaGallery(discord.MediaGalleryItem(
            discord.UnfurledMediaItem(url=ASSETS.get('HERO_HOT_LIST_IMAGE'))
        )))
        # Adding a Separator to the Component.
        container.add_item(discord.ui.Separator())
        # Adding Hero Hot List Category Selection View to the Component.
        container.add_item(HotListCategories(
            list_type=list_type, order_by=order_by, private=private, heroes=heroes, parent_view=self
        ))
        # Adding a Separator to the Component.
        container.add_item(discord.ui.Separator())
        # Adding Hero Hot List Role Selection View to the Component.
        container.add_item(HeroHotListRoles(
            active_role=active_role, list_type=list_type, order_by=order_by, private=private, heroes=heroes,
            parent_view=self
        ))
        # Adding Hero Hot List Rank Selection View to the Component if the mode is Competitive.
        if 'COMPETITIVE' in list_type:
            container.add_item(HeroHotListRanks(
                list_type=list_type, order_by=order_by, private=private, heroes=heroes, parent_view=self
            ))
        # Adding Hero Hot List Sorting View to the Component.
        container.add_item(HeroHotListSort(
            active_role=active_role, order_by=order_by, private=private, list_type=list_type, heroes=heroes,
            parent_view=self
        ))
        # Adding a separator and a timeout message if the view is private to the component.
        if private is True:
            container.add_item(discord.ui.Separator())
            container.add_item(discord.ui.TextDisplay(
                f'This menu will expire <t:{int((datetime.now() + BASIC_TIMEOUT).timestamp())}:R> if no selection is made.'
            ))
        # Adding Hero info for the given range to the Component.
        for i in list_range:
            msg = create_hero_host_list_detail_msg(heroes=heroes, idx=i)
            container.add_item(discord.ui.Section(
                discord.ui.TextDisplay(msg),
                accessory=discord.ui.Thumbnail(media=heroes[i].get('image'))
            ))
        # Adding Hero Hot List Pagination View to the Component.
        container.add_item(HeroHotListToggleView(
            list_range=list_range, private=private, order_by=order_by, list_type=list_type, heroes=heroes,
            active_role=active_role, parent_view=self
        ))
        self.add_item(container)

    async def on_timeout(self) -> None:
        """If user haven't responded within the timeout"""
        try:
            await self.main_interaction.delete_original_response()
        except (discord.NotFound, discord.HTTPException, discord.Forbidden):
            # NotFound: Message already deleted by user
            # HTTPException: Token expired or Discord side error
            # Forbidden: Bot lacks permissions
            pass
        finally:
            self.stop()


class HotListCategories(discord.ui.ActionRow):
    """This ui component handles the list type for the hot list [PC|Console]-[Quickplay|Competitive]"""

    def __init__(self, list_type: str, order_by: str, private: bool, heroes: list[dict], parent_view):
        super().__init__()
        self._updated_heroes = heroes
        self.list_type = list_type
        self.order_by = order_by
        self.private = private
        self.parent_view = weakref.proxy(parent_view)
        # Setting up buttons
        self.platform_pc.style = discord.ButtonStyle.green if 'PC' in self.list_type else discord.ButtonStyle.gray
        self.platform_pc.disabled = True if 'PC' in self.list_type else False
        self.platform_console.style = discord.ButtonStyle.green if 'CONSOLE' in self.list_type else discord.ButtonStyle.gray
        self.platform_console.disabled = True if 'CONSOLE' in self.list_type else False
        self.game_mode_quickplay.style = discord.ButtonStyle.green if 'QUICKPLAY' in self.list_type else discord.ButtonStyle.gray
        self.game_mode_quickplay.disabled = True if 'QUICKPLAY' in self.list_type else False
        self.game_mode_competitive.style = discord.ButtonStyle.green if 'COMPETITIVE' in self.list_type else discord.ButtonStyle.gray
        self.game_mode_competitive.disabled = True if 'COMPETITIVE' in self.list_type else False

    @property
    def _get_range(self):
        """Returns the default range 0 to 5"""
        return range(0, len(self._updated_heroes)) if len(self._updated_heroes) < 5 else range(0, 5)

    @discord.ui.button(label='PC', emoji='💻')
    async def platform_pc(self, interaction: discord.Interaction, button: discord.ui.Button):
        """To update the embed with new set of heroes ranking based on PC platform."""
        if self.private:
            self.parent_view.stop()
        # Updating list type.
        updated_list_type = self.list_type.replace('CONSOLE', 'PC')
        # Redirecting back to the function with updated args.
        kwargs = {
            'main_interaction': interaction,
            'list_range': self._get_range,
            'list_type': updated_list_type,
            'heroes': interaction.client.hero_hot_list.get(updated_list_type),
            'order_by': self.order_by,
            'active_role': 'ALL'
        }
        await master_hero_hot_list_view(**kwargs, edit=True, private=self.private)

    @discord.ui.button(label='CONSOLE', emoji='🎮')
    async def platform_console(self, interaction: discord.Interaction, button: discord.ui.Button):
        """To update the embed with new set of heroes ranking based on CONSOLE platform."""
        if self.private:
            self.parent_view.stop()
        # Updating list type.
        updated_list_type = self.list_type.replace('PC', 'CONSOLE')

        # Redirecting back to the function with updated args.
        kwargs = {
            'main_interaction': interaction,
            'list_range': self._get_range,
            'list_type': updated_list_type,
            'heroes': interaction.client.hero_hot_list.get(updated_list_type),
            'order_by': self.order_by,
            'active_role': 'ALL'
        }
        await master_hero_hot_list_view(**kwargs, edit=True, private=self.private)

    @discord.ui.button(label='QUICKPLAY', emoji='🕹️')
    async def game_mode_quickplay(self, interaction: discord.Interaction, button: discord.ui.Button):
        """To update the embed with new set of heroes ranking based on QUICKPLAY game mode."""
        if self.private:
            self.parent_view.stop()
        # Updating list type.
        updated_list_type = f"{str(self.list_type).split("-")[0]}-QUICKPLAY"
        # Redirecting back to the function with updated args.
        kwargs = {
            'main_interaction': interaction,
            'list_range': self._get_range,
            'list_type': updated_list_type,
            'heroes': interaction.client.hero_hot_list.get(updated_list_type),
            'order_by': self.order_by,
            'active_role': 'ALL'
        }
        await master_hero_hot_list_view(**kwargs, edit=True, private=self.private)

    @discord.ui.button(label='COMPETITIVE', emoji='⚔️')
    async def game_mode_competitive(self, interaction: discord.Interaction, button: discord.ui.Button):
        """To update the embed with new set of heroes ranking based on COMPETITIVE game mode."""
        if self.private:
            self.parent_view.stop()
        # Updating list type.
        updated_list_type = f"{str(self.list_type).split("-")[0]}-COMPETITIVE-ALL"
        # Redirecting back to the function with updated args.
        kwargs = {
            'main_interaction': interaction,
            'list_range': self._get_range,
            'list_type': updated_list_type,
            'heroes': interaction.client.hero_hot_list.get(updated_list_type),
            'order_by': self.order_by,
            'active_role': 'ALL'
        }
        await master_hero_hot_list_view(**kwargs, edit=True, private=self.private)


class HeroHotListRoles(discord.ui.ActionRow):
    """This ui component filters down the heroes details based on the specific role"""

    def __init__(self, active_role: str, list_type: str, order_by: str, private: bool, heroes: list[dict], parent_view):
        super().__init__()
        self._updated_heroes = heroes
        self.active_role = active_role
        self.list_type = list_type
        self.order_by = order_by
        self.private = private
        self.parent_view = weakref.proxy(parent_view)
        # Setting up select menu
        self.select_a_role.placeholder = active_role if active_role != 'ALL' else 'All Roles'

    @property
    def _get_range(self):
        return range(0, len(self._updated_heroes)) if len(self._updated_heroes) < 5 else range(0, 5)

    @discord.ui.select(options=HERO_HOT_LIST_ROLE_OPTIONS, max_values=1, row=0)
    async def select_a_role(self, interaction: discord.Interaction, select: discord.ui.Select):
        """To update the ui by applying filter on the list on the basis of role."""
        if self.private:
            self.parent_view.stop()
        selected_role = select.values[0]
        # Fetching list.
        all_heroes = interaction.client.hero_hot_list.get(self.list_type)
        # Redirecting back to the function with updated args.
        kwargs = {
            'main_interaction': interaction,
            'list_range': self._get_range,
            'list_type': self.list_type,
            'heroes': [hero for hero in all_heroes if hero.get('role') == str(selected_role) or selected_role == 'ALL'],
            'order_by': self.order_by,
            'active_role': selected_role
        }
        await master_hero_hot_list_view(**kwargs, edit=True, private=self.private)


class HeroHotListRanks(discord.ui.ActionRow):
    """This is a view component that handles the heroes rank requested by the user"""

    def __init__(self, list_type: str, order_by: str, private: bool, heroes: list[dict], parent_view):
        super().__init__()
        self._updated_heroes = heroes
        self.list_type = list_type
        self.order_by = order_by
        self.private = private
        self.parent_view = weakref.proxy(parent_view)
        self.selected_rank = list_type.split("-")[2] if len(list_type.split("-")) == 3 else 'ALL'
        self.select_a_rank.placeholder = self.selected_rank if self.selected_rank != 'ALL' else 'All Ranks'

    @property
    def _get_range(self):
        return range(0, len(self._updated_heroes)) if len(self._updated_heroes) < 5 else range(0, 5)

    @discord.ui.select(options=HERO_HOT_LIST_RANK_OPTIONS, max_values=1)
    async def select_a_rank(self, interaction: discord.Interaction, select: discord.ui.Select):
        """To update the embed with new set of heroes based on the rank."""
        if self.private:
            self.parent_view.stop()
        # Updating list type.
        current_rank = self.list_type[self.list_type.rindex('-'):len(self.list_type)]
        updated_list_type = self.list_type.replace(current_rank, f"-{select.values[0]}")
        # Redirecting back to the function with updated args.
        kwargs = {
            'main_interaction': interaction,
            'list_range': self._get_range,
            'list_type': updated_list_type,
            'heroes': interaction.client.hero_hot_list.get(updated_list_type),
            'order_by': self.order_by,
            'active_role': 'ALL'
        }
        await master_hero_hot_list_view(**kwargs, edit=True, private=self.private)


class HeroHotListSort(discord.ui.ActionRow):
    """This is a view component that handles the sorting order of the heroes"""

    def __init__(self, private: bool, order_by: str, list_type: str, heroes: list[dict], active_role: str, parent_view):
        super().__init__()
        self.private = private
        self._updated_heroes = heroes
        self.active_role = active_role
        self.order_by = order_by
        self.list_type = list_type
        self.parent_view = weakref.proxy(parent_view)
        # Setting up button.
        self.sort_by_pick_rate.emoji = f'{'🔽' if 'desc' in order_by.lower() else '🔼'}' if 'Pick-Rate' in order_by else None
        self.sort_by_win_rate.emoji = f'{'🔽' if 'desc' in order_by.lower() else '🔼'}' if 'Win-Rate' in order_by else None

    @property
    def _get_range(self):
        return range(0, len(self._updated_heroes)) if len(self._updated_heroes) < 5 else range(0, 5)

    @discord.ui.button(label='SORT BY :', style=discord.ButtonStyle.gray, disabled=True)
    async def description(self, interaction: discord.Interaction, button: discord.ui.Button):
        """This button has been used as a header"""
        pass

    @discord.ui.button(label='Pick Rate', style=discord.ButtonStyle.gray, disabled=False)
    async def sort_by_pick_rate(self, interaction: discord.Interaction, button: discord.ui.Button):
        """To update the order of the heroes details based on Pick Rate [Aesc|Desc-default]"""
        if self.private:
            self.parent_view.stop()
        updated_order = 'Pick-Rate-Aesc' if 'Pick-Rate-Desc' == self.order_by else 'Pick-Rate-Desc'
        # Sorts the current list of heroes with the requested sorting pattern [ Pick-Rate | Win-Rate ][Desc | Aesc]
        self._updated_heroes.sort(
            key=lambda item: float(str(item[updated_order[:-5].replace('-', '_').lower()]).rstrip('%')),
            reverse=True if 'Desc' in updated_order else False
        )
        # Redirecting back to the function with updated args.
        kwargs = {
            'main_interaction': interaction,
            'list_range': self._get_range,
            'list_type': self.list_type,
            'heroes': self._updated_heroes,
            'order_by': updated_order,
            'active_role': self.active_role
        }
        await master_hero_hot_list_view(**kwargs, edit=True, private=self.private)

    @discord.ui.button(label='Win Rate', style=discord.ButtonStyle.gray, disabled=False)
    async def sort_by_win_rate(self, interaction: discord.Interaction, button: discord.ui.Button):
        """To update the order of the heroes details based on Win Rate [Aesc|Desc-default]"""
        if self.private:
            self.parent_view.stop()
        updated_order = 'Win-Rate-Aesc' if 'Win-Rate-Desc' == self.order_by else 'Win-Rate-Desc'
        # Sorts the current list of heroes with the requested sorting pattern [ Pick-Rate | Win-Rate ][Desc | Aesc]
        self._updated_heroes.sort(
            key=lambda item: float(str(item[updated_order[:-5].replace('-', '_').lower()]).rstrip('%')),
            reverse=True if 'Desc' in updated_order else False
        )
        # Redirecting back to the function with updated args.
        kwargs = {
            'main_interaction': interaction,
            'list_range': self._get_range,
            'list_type': self.list_type,
            'heroes': self._updated_heroes,
            'order_by': updated_order,
            'active_role': self.active_role
        }
        await master_hero_hot_list_view(**kwargs, edit=True, private=self.private)


def create_hero_host_list_detail_msg(heroes: list[dict], idx: int):
    # Extracting hero name.
    hero_name = heroes[idx].get("hero_name")
    # Extracting hero ability logo from the emoji constants.
    hero_ability_logo = EMOJI.get(str(hero_name).lower().replace(' ', '').replace('-', '').replace('&', ''), '')
    # Preparing Message.
    # First line should contain the hero name with its ability logo.
    msg = (f"**{idx + 1} {hero_name}** {hero_ability_logo if hero_ability_logo is not None else ''}\n"
           # Second line will contain the role icon and its name.
           f"> **Role    {EMOJI.get(str(heroes[idx].get('role')).lower())} -** _{heroes[idx].get('role')}_\n"
           # Third line will contain the pick rate information.
           f"> **Pick Rate -** `{heroes[idx].get('pick_rate')}`\n"
           # Fourth line will contain the hero win rate.
           f"> **Win Rate  -** `{heroes[idx].get('win_rate')}`")
    # Returning the message
    return msg


class HeroHotListToggleView(discord.ui.ActionRow):
    """This is a view component that handles the pagination for the hero"""

    def __init__(self, list_range: range, private: bool, order_by: str, list_type: str, heroes: list[dict], active_role: str, parent_view):
        super().__init__()
        self.private = private
        self.list_range = list_range
        self.order_by = order_by
        self.list_type = list_type
        self.heroes = heroes
        self.active_role = active_role
        self.parent_view = weakref.proxy(parent_view)
        # Setting up buttons
        self.previous_hero_hot_list.style = discord.ButtonStyle.gray if list_range.start == 0 else discord.ButtonStyle.green
        self.previous_hero_hot_list.disabled = True if list_range.start == 0 else False
        self.next_hero_hot_list.style = discord.ButtonStyle.green if list_range.stop < len(heroes) else discord.ButtonStyle.gray
        self.next_hero_hot_list.disabled = False if list_range.stop < len(heroes) else True

    @discord.ui.button(label='Previous', emoji='⬅️', row=0)
    async def previous_hero_hot_list(self, interaction: discord.Interaction, button: discord.ui.Button):
        """To update the hero list with previous iteration of hero."""
        if self.private:
            self.parent_view.stop()
        # Redirecting back to the function with updated args.
        kwargs = {
            'main_interaction': interaction,
            'list_range': range(self.list_range.start - 5, self.list_range.start),
            'list_type': self.list_type,
            'heroes': self.heroes,
            'order_by': self.order_by,
            'active_role': self.active_role
        }
        await master_hero_hot_list_view(**kwargs, edit=True, private=self.private)

    @discord.ui.button(label='Next', emoji='➡️', row=0)
    async def next_hero_hot_list(self, interaction: discord.Interaction, button: discord.ui.Button):
        """To update the hero list with next iteration of hero."""
        if self.private:
            self.parent_view.stop()
        # Redirecting back to the function with updated args.
        kwargs = {
            'main_interaction': interaction,
            'list_range': range(self.list_range.stop, len(self.heroes) if (len(self.heroes) - self.list_range.stop) < 5 else self.list_range.stop + 5),
            'list_type': self.list_type,
            'heroes': self.heroes,
            'order_by': self.order_by,
            'active_role': self.active_role
        }
        await master_hero_hot_list_view(**kwargs, edit=True, private=self.private)


async def master_hero_hot_list_view(
    main_interaction: discord.Interaction,
    list_range: range,
    list_type: str,
    heroes: list[dict],
    active_role: str = 'ALL',
    order_by: str = 'Pick-Rate-Desc',
    edit: bool = False,
    private: bool = False,
    channel=None
):
    """
    ---------------------------------------------------------------------------
    This function handles all operations for hero hot list view
    ---------------------------------------------------------------------------
    :param main_interaction:                User who has used the command [Admin|User]
    :param list_range:                      Requested Hero Range
    :param list_type:                       [PC/Console] and [Quickplay/Competitive] request mode
    :param heroes:                          List of Heroes based on the requested mode.
    :param active_role:                     Active role - Bronze, Silver, Gold, Platinum, Diamond, Master, Celestial...
    :param order_by:                        Heroes List Sorting category ( By Pick Rate or By Win Rate )
    :param edit:                            This call is to edit the prior view or to send a new one
    :param private:                         Does this view needs to be set to ephemeral for normal user interaction
    :param channel:                         If the view needs to be sent in a specific channel.
    ---------------------------------------------------------------------------
    :return:                                Hero Hot List View
    ---------------------------------------------------------------------------
    """

    layout = HeroHotListLayout(
        main_interaction=main_interaction,
        list_range=list_range,
        list_type=list_type,
        heroes=heroes,
        active_role=active_role,
        order_by=order_by,
        private=private
    )

    try:

        # If channel is given.
        if channel:
            response = await channel.send(view=layout)
            return response

        # IF a fresh response needs to be sent.
        if not edit:
            await main_interaction.followup.send(view=layout, ephemeral=True)

        # IF the response needs to be updated.
        else:
            if not private:
                kwargs = {
                    'main_interaction': main_interaction,
                    'list_range': list_range,
                    'list_type': list_type,
                    'heroes': heroes,
                    'order_by': order_by,
                    'active_role': active_role,
                }
                await main_interaction.response.defer(ephemeral=True, thinking=True)
                await master_hero_hot_list_view(**kwargs, edit=False, private=True)
            else:
                await main_interaction.response.edit_message(view=layout)

    # Handling Exception.
    except Exception as e:
        print(e)

