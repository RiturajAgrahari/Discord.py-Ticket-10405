"""

THIS FILE CONSISTS OF THE PROTOTYPE I DEVELOPED TO CHECK THE VIEW STORES, NOT RELEVANT AT THE MOMENT>...

"""


# Inbuilt module
import os
from aiohttp.client_exceptions import ClientConnectorDNSError

# Installed module
import discord

# Installed module / libraries
from dotenv import load_dotenv
from discord import app_commands
from discord.errors import Forbidden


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


class TimeoutLayoutView(discord.ui.LayoutView):
    def __init__(self):
        super().__init__(timeout=10)
        self.add_item(discord.ui.TextDisplay("> # YO"))

    async def on_timeout(self) -> None:
        self.stop()


@client.tree.command(name="send_view", description="Send layout View.")
async def test_command(interaction: discord.Interaction):
    view = TimeoutLayoutView()
    await interaction.response.send_message(view=view)


@client.tree.command(name="check_views", description="Send layout View.")
async def check_view_command(interaction: discord.Interaction):
    import gc
    gc.collect()  # This forces Python to look for objects with 0 references

    active_views = client._connection._view_store._views
    await interaction.response.send_message(f"Active views after GC: {len(active_views)}", ephemeral=True)


if __name__ == '__main__':
    try:
        client.run(token=os.getenv("TOKEN"))
    except ClientConnectorDNSError:
        print('\n--------------------------')
        print("No internet connection....")
        print('--------------------------\n')





