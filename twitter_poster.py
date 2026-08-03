import json
import logging
import os
import asyncio
from datetime import datetime
from typing import Dict, Any, List
import re
from tweety import TwitterAsync
from enhanced_utils import format_number

# Logging config
logging.basicConfig(
    format="%(asctime)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)

SESSION_FILE = "session"  # Will save as session.tw_session
TWITTER_DELAY = 5  # seconds between tweets to avoid spam/rate limits


def load_twitter_credentials():
    try:
        with open("twitter_credentials.json", "r") as f:
            creds = json.load(f)
            return creds.get("username"), creds.get("password"), creds.get("email")
    except FileNotFoundError:
        return (
            os.getenv("TWITTER_USERNAME"),
            os.getenv("TWITTER_PASSWORD"),
            os.getenv("TWITTER_EMAIL"),
        )


def format_twitter_message(token: Dict[str, Any]) -> str:
    score = token.get("security_score", 0)
    if score >= 75:
        risk_emoji, quality_text = "💎", "GEM ALERT"
    elif score >= 60:
        risk_emoji, quality_text = "⭐", "QUALITY"
    else:
        risk_emoji, quality_text = "⚠️", "RISKY"

    msg = (
        f"{risk_emoji} {quality_text} | ${token['name']}\n"
        f"🔒 Score: {score}/100\n"
        f"💰 ${float(token['price']):.8f}\n"
        f"📊 MC: ${format_number(token['market_cap'])}\n"
        f"💧 Liq: ${format_number(token['liquidity'])}\n"
        f"📈 Vol: ${format_number(token['volume'])}\n"
        f"👥 Holders (24h): {format_number(token['holders'])}\n"
        
    )

    warnings = token.get("warnings", [])
    if warnings and len(msg) < 180:
        w = warnings[0][:50] + "..." if len(warnings[0]) > 50 else warnings[0]
        msg += f"\n⚠️ {w}"

    green_flags = token.get("green_flags", [])
    if score >= 75 and green_flags and len(msg) < 200:
        g = green_flags[0][:40] + "..." if len(green_flags[0]) > 40 else green_flags[0]
        msg += f"\n✅ {g}"

    addr = token["address"]
    if len(msg) + len(addr) + 10 <= 280:
        msg += f"\n\n📍 {addr}"
    else:
        msg += f"\n\n📍 {addr[:20]}...{addr[-10:]}"

    clean_name = re.sub(r'[^A-Za-z0-9_]', '', token['name']).split("/")[0]
    hashtags = f"\n\n#Solana #Crypto #MemeCoins #SOL #{clean_name} "
    if len(msg) + len(hashtags) <= 280:
        msg += hashtags

    return msg


async def post_tokens_to_twitter(app: TwitterAsync, token: Dict[str, Any]):
    try:
        message = format_twitter_message(token)
        tweet = await app.create_tweet(message)
        if tweet:
            logging.info(f"✅ Posted: {token['name']} ({token['address'][:10]}...)")
            return True
        logging.error(f"❌ Failed to post tweet for {token['name']}")
        return False
    except Exception as e:
        logging.error(f"❌ Error posting tweet: {e}")
        return False


async def post_tokens_to_twitter_batched(tokens: list[dict]):
    """Posts tokens to Twitter with delay to avoid rate limits."""
    if not tokens:
        logging.info("ℹ️ No tokens to post to Twitter.")
        return

    username, password, email = load_twitter_credentials()
    if not username or not password:
        logging.error("❌ Missing Twitter credentials")
        return

    app = TwitterAsync(SESSION_FILE)

    # Load or sign in
    try:
        await app.connect()
        logging.info("✅ Loaded existing session")
    except Exception:
        logging.info("🔄 No session found, logging in...")
        await app.sign_in(username=username, password=password)

    logging.info(f"✅ Logged in as: @{app.me.username}")

    for token in tokens:
        await post_tokens_to_twitter(app, token)
        await asyncio.sleep(TWITTER_DELAY)


async def main():
    username, password, email = load_twitter_credentials()
    if not username or not password:
        logging.error("❌ Missing Twitter credentials")
        return

    app = TwitterAsync(SESSION_FILE)

    # Try loading session
    try:
        await app.connect()
        logging.info("✅ Loaded existing session")
    except Exception:
        logging.info("🔄 No session found, logging in...")
        await app.sign_in(username=username, password=password)

    logging.info(f"✅ Logged in as: @{app.me.username}")


if __name__ == "__main__":
    asyncio.run(main())
