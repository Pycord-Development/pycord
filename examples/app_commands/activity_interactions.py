# Activities must be enabled in the Discord developer portal for this app.

import discord

bot = discord.Bot()


# You can only have one entry point command per app.
# There are 2 different ways to handle an entrypoint command.
# For this example to work you must comment out one of them.


# This handler allows you to respond to the interaction like a normal app command.
@bot.entry_point_command(handler=discord.EntryPointHandler.app_handler)
async def enter(ctx: discord.ApplicationContext):
    await ctx.response.launch_activity()
    await ctx.respond("You step into the maze...")


# This handler tells Discord to launch the apps attached activity.
# No interaction is sent by Discord so the callback does not need to do anything.
@bot.entry_point_command(
    name="launch_activity", handler=discord.EntryPointHandler.discord_launch_activity
)
async def dummy(ctx):
    pass


# Activities can be launched from any interaction, not only entry point commands
@bot.slash_command()
async def other(ctx: discord.ApplicationContext):
    await ctx.response.launch_activity()
    await ctx.respond("You step into a different maze...")


bot.run("TOKEN")
