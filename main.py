# Inbuilt module
import os
from aiohttp.client_exceptions import ClientConnectorDNSError

# Installed module
import discord

# Installed module / libraries
from dotenv import load_dotenv
from discord import app_commands
from discord.errors import Forbidden
from ui import master_hero_hot_list_view
from constant import data, EMOJI


# Loading environment variables.
load_dotenv()


# Fetching guild IDs
guilds = [int(os.getenv("MY_GUILD"))]


class MyClient(discord.Client):
    """Discord Bot Client"""
    def __init__(self, *, intents: discord.Intents):
        super().__init__(intents=intents)
        # Initializing slash commands.
        self.tree = app_commands.CommandTree(self)
        self.hero_hot_list = data

    async def setup_hook(self) -> None:
        """Initializing guilds and connecting it to the bot."""

        for guild in guilds:
            guild_obj = discord.Object(id=guild)
            try:
                self.tree.copy_global_to(guild=guild_obj)
                await self.tree.sync(guild=guild_obj)

            except Forbidden:
                print(f'[ CLIENT ] GUILD ID : [{guild}] Bot has Missing Access')

            except Exception as e:
                print(f'Something went wrong: {e}')


# Allowing specific permissions to the client.
intents = discord.Intents.default()
intents.message_content = True

client = MyClient(intents=intents)


@client.event
async def on_ready():
    """Event get triggered when bot get ready."""
    # Logging.
    print(f'[ CLIENT ] Your bot in successfully started as {client.user} (ID: {client.user.id})')
    print('-----')

    await sync_emojis(client=client)


@client.tree.command(name="hero-hot-list", description="Get hero stats.")
async def hero_hot_list_command(interaction: discord.Interaction):
    """
    This command is used to check the hero hot list information
    scraped from the official site.
    """
    # Deferring the response.
    await interaction.response.defer(ephemeral=True, thinking=True)
    try:

        # Fetching heroes information for current list type.
        heroes = data.get("PC-QUICKPLAY")

        # Sending response to the user
        await master_hero_hot_list_view(
            main_interaction=interaction,
            list_range=range(0, len(heroes)) if len(heroes) < 5 else range(0, 5),
            list_type="PC-QUICKPLAY",
            heroes=heroes,
            private=True
        )

    # Handling exception.
    except Exception as e:
        # Sending response to user.
        await interaction.followup.send(content=f"> **Exception Occurred:**\n {e}")


@client.tree.command(name="check_view_store", description="Send layout View.")
async def check_view_command(interaction: discord.Interaction):
    import gc
    gc.collect()  # This forces Python to look for objects with 0 references
    active_views = client._connection._view_store._views
    await interaction.response.send_message(f"Active views after GC: {len(active_views)}", ephemeral=True)


async def sync_emojis(client: discord.Client):
    try:
        # Fetching all emojis.
        emojis = await client.fetch_application_emojis()
        # Iterating through each emoji.
        for emoji in emojis:
            # IF emoji name is not in EMOJIS keys add the emoji to the update info string.
            # Adding emoji to the EMOJI cache/dict.
            EMOJI[emoji.name] = f"{emoji}"

    except Exception as e:
        print(e)


if __name__ == '__main__':
    try:
        client.run(token=os.getenv("TOKEN"))
    except ClientConnectorDNSError:
        print('\n--------------------------')
        print("No internet connection....")
        print('--------------------------\n')





