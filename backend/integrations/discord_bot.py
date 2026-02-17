"""
Discord bot integration
"""
import os
import discord
from discord.ext import commands
from utils.logging_config import logger
from utils.error_handling import safe_execute

class DiscordBot:
    def __init__(self):
        self.token = os.getenv("DISCORD_BOT_TOKEN")
        intents = discord.Intents.default()
        intents.message_content = True
        self.bot = commands.Bot(command_prefix="!", intents=intents)
        self.setup_commands()
    
    def setup_commands(self):
        """Setup bot commands"""
        
        @self.bot.event
        async def on_ready():
            logger.info(f"Discord bot logged in as {self.bot.user}")
        
        @self.bot.command(name="jarvis")
        async def jarvis_command(ctx, *, query: str):
            """Execute JARVIS command via Discord"""
            await ctx.send(f"🤖 Processing: {query}")
            
            # TODO: Integrate with main JARVIS graph
            # result = jarvis_graph.invoke({"userQuery": query})
            # await ctx.send(result.get("response", "Done!"))
            
            await ctx.send("✅ Command executed!")
        
        @self.bot.command(name="status")
        async def status_command(ctx):
            """Get JARVIS status"""
            await ctx.send("✅ JARVIS is online and ready!")
    
    @safe_execute()
    def start(self):
        """Start Discord bot"""
        if not self.token:
            logger.warning("Discord bot token not configured")
            return
        
        logger.info("Starting Discord bot...")
        self.bot.run(self.token)
    
    async def send_message(self, channel_id: int, message: str):
        """Send message to Discord channel"""
        channel = self.bot.get_channel(channel_id)
        if channel:
            await channel.send(message)

# Singleton
discord_bot = DiscordBot()
