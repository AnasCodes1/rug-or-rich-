# enhanced_bot.py
import requests
import logging
from random import randint
from collections import deque
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    ContextTypes,
    CallbackContext,
)
from telegram.request import HTTPXRequest
from datetime import timedelta
import time
import asyncio
from html import escape
from telegram.constants import ParseMode

from enhanced_utils import (
    human_readable_time,
    format_number,
    is_recently_created,
    extract_token_info,
    passes_info_filter,
    passes_advanced_security_filter,
    get_detailed_token_info,
)



# Logging config
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)

# Replace with your own token and chat ID
with open("token.txt", "r") as f:
    BOT_TOKEN = f.read().strip()

CHAT_ID = "@Rug_orRich"

sent_tokens = deque(maxlen=100)
gem_alerts = deque(maxlen=50)  # Track high-scoring tokens

# Security score thresholds
GEM_SCORE_THRESHOLD = 75  # High-quality gems
DECENT_SCORE_THRESHOLD = 60  # Decent tokens
MIN_SCORE_THRESHOLD = 45  # Minimum to send


def format_security_analysis(score: int, warnings: list, green_flags: list) -> str:
    """Format security analysis for message display."""
    analysis = f"🛡️ Security Score: {score}/100 "

    if score >= 75:
        analysis += "🟢 (HIGH QUALITY GEM)"
    elif score >= 60:
        analysis += "🟡 (DECENT)"
    elif score >= 45:
        analysis += "🟠 (RISKY)"
    else:
        analysis += "🔴 (HIGH RISK)"

    analysis += "\n"

    # Add green flags first
    if green_flags:
        analysis += "\n".join(green_flags) + "\n"

    # Add warnings
    if warnings:
        analysis += "\n".join(warnings[:3])  # Limit to 3 warnings to save space
        if len(warnings) > 3:
            analysis += f"\n... and {len(warnings) - 3} more warnings"

    return analysis


def get_risk_emoji(score: int) -> str:
    """Get risk level emoji based on score."""
    if score >= 75:
        return "💎"  # Gem
    elif score >= 60:
        return "⭐"  # Good
    elif score >= 45:
        return "⚠️"  # Warning
    else:
        return "🚨"  # High risk


def fetch_json_data(url):
    """Fetches JSON data from the specified API endpoint and returns it."""
    try:
        response = requests.get(url)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        logging.error(f"Error fetching data: {e}")
        return None

# Rate limit for Twitter posting (seconds between posts)
TWITTER_DELAY = 5


async def send_new_tokens(context: CallbackContext):
    start = time.time()
    url = "https://api.geckoterminal.com/api/v2/networks/solana/new_pools?include=base_token%2Cquote_token%2Cdex&page=10"

    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        data = response.json()

        pools = data.get("data", [])
        if not pools:
            logging.info("No new pools found")
            return

        tokens = []
        gems_found = 0

        for pool in pools:
            token = extract_token_info(pool)
            if not token:
                continue

            if not is_recently_created(token["pool_created_at"], threshold_minutes=60):
                continue
            if token["address"] in sent_tokens:
                continue

            try:
                passes, score, warnings, green_flags = passes_advanced_security_filter(
                    token["address"], strict_mode=False
                )

                if score < MIN_SCORE_THRESHOLD:
                    logging.info(
                        f"Token {token['name']} filtered out: score {score} too low"
                    )
                    continue

                token.update(
                    {
                        "security_score": score,
                        "warnings": warnings,
                        "green_flags": green_flags,
                        "passes_filter": passes,
                    }
                )

                if score >= GEM_SCORE_THRESHOLD:
                    gems_found += 1
                    gem_alerts.append(token["address"])

            except Exception as e:
                logging.warning(f"Security analysis failed for {token['name']}: {e}")
                continue

            tokens.append(token)

        tokens.sort(key=lambda x: x.get("security_score", 0), reverse=True)

        twitter_tokens = []
        gem_count = 0

        if tokens:
            for token in tokens:
                try:
                    risk_emoji = get_risk_emoji(token["security_score"])
                    security_analysis = format_security_analysis(
                        token["security_score"], token["warnings"], token["green_flags"]
                    )

                    if token["security_score"] >= GEM_SCORE_THRESHOLD:
                        gem_indicator = "💎 POTENTIAL GEM DETECTED! 💎\n"
                    elif token["security_score"] >= DECENT_SCORE_THRESHOLD:
                        gem_indicator = "⭐ QUALITY TOKEN ⭐\n"
                    else:
                        gem_indicator = ""

                    message = (
                        f"{gem_indicator}"
                        f"{risk_emoji} <b>{token['name']}</b>\n"
                        f"🌐 Network: <b>Solana</b>\n"
                        f"💰 Price: ${float(token['price']):.12f}\n"
                        f"💱 SOL Price: ${format_number(token['sol'])}\n"
                        f"🕒 Created: {human_readable_time(token['pool_created_at'])}\n"
                        f"👥 Holders (24h): {format_number(token['holders'])}\n"
                        f"📊 Market Cap: ${format_number(token['market_cap'])}\n"
                        f"💧 Liquidity: ${format_number(token['liquidity'])}\n"
                        f"📈 Volume (24h): ${format_number(token['volume'])}\n"
                        f"\n{escape(security_analysis)}\n"
                        f"🏷️ Address: <code>{token['address']}</code>\n"
                    )

                    keyboard = [
                        [
                            InlineKeyboardButton("GeckoTerminal", url=token["link"]),
                            InlineKeyboardButton(
                                "DexScreener",
                                url=f"https://dexscreener.com/solana/{token['address']}",
                            ),
                        ],
                        [
                            InlineKeyboardButton(
                                "RugCheck",
                                url=f"https://rugcheck.xyz/tokens/{token['address']}",
                            ),
                            InlineKeyboardButton(
                                "Solscan",
                                url=f"https://solscan.io/token/{token['address']}",
                            ),
                        ],
                    ]

                    if token.get("image_url"):
                        try:
                            await context.bot.send_photo(
                                chat_id=CHAT_ID,
                                photo=token["image_url"],
                                caption=message,
                                parse_mode=ParseMode.HTML,
                                reply_markup=InlineKeyboardMarkup(keyboard),
                            )
                        except Exception as img_error:
                            logging.warning(
                                f"Failed to send image for {token['name']}: {img_error}"
                            )
                            await context.bot.send_message(
                                chat_id=CHAT_ID,
                                text=message,
                                parse_mode=ParseMode.HTML,
                                reply_markup=InlineKeyboardMarkup(keyboard),
                            )
                    else:
                        await context.bot.send_message(
                            chat_id=CHAT_ID,
                            text=message,
                            parse_mode=ParseMode.HTML,
                            reply_markup=InlineKeyboardMarkup(keyboard),
                        )

                    sent_tokens.append(token["address"])
                    await asyncio.sleep(1)  # async-friendly delay

                    if token["security_score"] >= 45:
                        twitter_tokens.append(token)
                        if token["security_score"] >= GEM_SCORE_THRESHOLD:
                            gem_count += 1

                except Exception as send_error:
                    logging.error(
                        f"Failed to send message for {token['name']}: {send_error}"
                    )
                    continue

            if gems_found > 0:
                await context.bot.send_message(
                    chat_id=CHAT_ID,
                    text=f"🚨 GEM ALERT: Found {gems_found} high-quality tokens in this scan! 💎",
                    parse_mode=ParseMode.HTML,
                )

        

    except requests.RequestException as e:
        logging.error(f"API request failed: {e}")
    except Exception:
        logging.exception("Unexpected error while sending new tokens")

    logging.info(
        f"⏱️ Execution time: {time.time() - start:.2f} sec - Processed {len(tokens) if 'tokens' in locals() else 0} tokens"
    )



async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "🤖 <b>Enhanced Gem Hunter Bot Started!</b>\n\n"
        "🔍 <b>Security Analysis Features:</b>\n"
        "• Smart contract authority checks\n"
        "• Holder distribution analysis\n"
        "• Volume/liquidity ratio monitoring\n"
        "• Age and social presence verification\n"
        "• Trading pattern analysis\n"
        "• Multi-factor security scoring\n\n"
        "💎 <b>Gem Detection Criteria:</b>\n"
        "• Security Score ≥75: 💎 POTENTIAL GEM\n"
        "• Security Score ≥60: ⭐ QUALITY TOKEN\n"
        "• Security Score ≥45: ⚠️ RISKY (minimum threshold)\n\n"
        "🛡️ <b>Safety Filters:</b>\n"
        "• Mint authority must be revoked\n"
        "• Freeze authority must be revoked\n"
        "• Minimum 10 holders required\n"
        f"• Top 10 wallets hold {escape('<90%')} \n"
        "• Contract duplication detection\n\n"
        "⏱️ Scanning every 10 seconds for fresh opportunities!",
        parse_mode=ParseMode.HTML,
    )


async def stats(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Show enhanced bot statistics"""
    recent_gems = len([addr for addr in gem_alerts if addr])

    await update.message.reply_text(
        f"📊 <b>Gem Hunter Bot Statistics</b>\n\n"
        f"🏷️ Total tokens sent: {len(sent_tokens)}\n"
        f"💎 Recent gems found: {recent_gems}\n"
        f"⏰ Check interval: 60 seconds\n"
        f"📡 Network: Solana\n"
        f"🎯 Min security score: {MIN_SCORE_THRESHOLD}/100\n"
        f"💎 Gem threshold: {GEM_SCORE_THRESHOLD}/100\n"
        f"⭐ Quality threshold: {DECENT_SCORE_THRESHOLD}/100\n\n"
        f"🛡️ <b>Active Security Filters:</b>\n"
        f"• Authority revocation checks ✅\n"
        f"• Holder distribution analysis ✅\n"
        f"• Volume/liquidity monitoring ✅\n"
        f"• Contract similarity detection ✅\n"
        f"• Trading pattern analysis ✅",
        parse_mode=ParseMode.HTML,
    )


async def set_threshold(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Allow users to adjust the minimum security score threshold"""
    global MIN_SCORE_THRESHOLD

    try:
        new_threshold = int(context.args[0])
        if 0 <= new_threshold <= 100:
            MIN_SCORE_THRESHOLD = new_threshold
            await update.message.reply_text(
                f"✅ Minimum security score threshold updated to {new_threshold}/100"
            )
        else:
            await update.message.reply_text("❌ Threshold must be between 0 and 100")
    except (IndexError, ValueError):
        await update.message.reply_text(
            f"Current threshold: {MIN_SCORE_THRESHOLD}/100\n"
            f"Usage: /threshold <number>\n"
            f"Example: /threshold 55"
        )


# Add job execution tracking to prevent overlaps
job_running = False


async def send_new_tokens_with_lock(context: CallbackContext):
    """
    Wrapper for send_new_tokens that prevents overlapping executions
    """
    global job_running

    if job_running:
        logging.warning("⚠️ Previous job still running, skipping this execution")
        return

    job_running = True
    try:
        # Pass the context.bot if your send_new_tokens function needs it
        await send_new_tokens(
            context
        )  # or just await send_new_tokens() if no params needed
    except Exception as e:
        logging.error(f"❌ Error in send_new_tokens: {e}")
    finally:
        job_running = False


def main() -> None:
    """
    Recommended: Combination approach with longer interval and overlap protection
    """
    request = HTTPXRequest(
        connection_pool_size=10, read_timeout=15, write_timeout=25, connect_timeout=25
    )

    application = ApplicationBuilder().token(BOT_TOKEN).request(request).build()

    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("stats", stats))
    application.add_handler(CommandHandler("threshold", set_threshold))

    job_queue = application.job_queue

    # Fixed: Remove the context parameter and use proper job scheduling
    job_queue.run_repeating(
        send_new_tokens_with_lock,
        interval=timedelta(minutes=5),  # 5 minutes
        first=0,
    )

    logging.info("🤖 Enhanced Gem Hunter Bot started successfully!")
    logging.info(f"🎯 Minimum security score: {MIN_SCORE_THRESHOLD}/100")
    logging.info(f"💎 Gem threshold: {GEM_SCORE_THRESHOLD}/100")
    logging.info("⚡ Using 5-minute intervals with overlap protection")

    try:
        application.run_polling(
            poll_interval=2.0,
            timeout=20,
            bootstrap_retries=3,
        )
    except KeyboardInterrupt:
        logging.info("👋 Bot stopped by user")
    except Exception as e:
        logging.error(f"❌ Bot crashed: {e}")


if __name__ == "__main__":
    main()
