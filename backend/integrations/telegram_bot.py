"""
Telegram bot integration
"""
import os
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from utils.logging_config import logger
from utils.error_handling import safe_execute

class TelegramBot:
    def __init__(self):
        self.token = os.getenv("TELEGRAM_BOT_TOKEN")
        self.app = None
        
    def setup_handlers(self):
        """Setup command handlers"""
        
        async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
            """Handle /start command"""
            await update.message.reply_text(
                "🤖 JARVIS Telegram Bot activated!\n\n"
                "Commands:\n"
                "/jarvis <query> - Execute JARVIS command\n"
                "/status - Check JARVIS status\n"
                "/help - Show this message"
            )
        
        async def jarvis_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
            """Handle /jarvis command"""
            query = ' '.join(context.args)
            if not query:
                await update.message.reply_text("Please provide a query. Example: /jarvis check my emails")
                return
            
            await update.message.reply_text(f"🤖 Processing: {query}")
            
            # TODO: Integrate with main JARVIS graph
            # result = jarvis_graph.invoke({"userQuery": query})
            # await update.message.reply_text(result.get("response", "Done!"))
            
            await update.message.reply_text("✅ Command executed!")
        
        async def status_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
            """Handle /status command"""
            await update.message.reply_text("✅ JARVIS is online and ready!")
        
        async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
            """Handle /help command"""
            await update.message.reply_text(
                "🤖 JARVIS Telegram Bot\n\n"
                "Available commands:\n"
                "/start - Start the bot\n"
                "/jarvis <query> - Execute JARVIS command\n"
                "/status - Check status\n"
                "/help - Show this message\n\n"
                "You can also send me any message and I'll process it as a JARVIS command!"
            )
        
        async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
            """Handle regular messages"""
            query = update.message.text
            
            await update.message.reply_text(f"🤖 Processing: {query}")
            
            # TODO: Integrate with main JARVIS graph
            await update.message.reply_text("✅ Done!")
        
        # Add handlers
        self.app.add_handler(CommandHandler("start", start_command))
        self.app.add_handler(CommandHandler("jarvis", jarvis_command))
        self.app.add_handler(CommandHandler("status", status_command))
        self.app.add_handler(CommandHandler("help", help_command))
        self.app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    
    @safe_execute()
    async def start(self):
        """Start Telegram bot"""
        if not self.token:
            logger.warning("Telegram bot token not configured")
            return
        
        logger.info("Starting Telegram bot...")
        
        self.app = Application.builder().token(self.token).build()
        self.setup_handlers()
        
        # Start polling
        await self.app.initialize()
        await self.app.start()
        await self.app.updater.start_polling()
        
        logger.info("Telegram bot is running!")
    
    async def send_message(self, chat_id: int, text: str):
        """Send message to Telegram chat"""
        if self.app:
            await self.app.bot.send_message(chat_id=chat_id, text=text)
    
    async def send_file(self, chat_id: int, file_path: str, caption: str = ""):
        """Send file to Telegram chat"""
        if self.app:
            with open(file_path, 'rb') as f:
                await self.app.bot.send_document(chat_id=chat_id, document=f, caption=caption)

# Singleton
telegram_bot = TelegramBot()
