# config.py
"""
Configuration file for the Enhanced Gem Hunter Bot
Adjust these values to fine-tune the bot's behavior
"""

# Security Score Thresholds
GEM_SCORE_THRESHOLD = 75  # High-quality gems (💎)
DECENT_SCORE_THRESHOLD = 60  # Decent tokens (⭐)
MIN_SCORE_THRESHOLD = 45  # Minimum to send (⚠️)

# Token Age Filtering
MAX_TOKEN_AGE_MINUTES = 60  # Maximum age for "new" tokens
MIN_TOKEN_AGE_MINUTES = 5  # Minimum age to avoid immediate scams

# Holder Requirements
MIN_HOLDERS = 10  # Minimum number of holders
MAX_TOP10_PERCENTAGE = 90  # Maximum percentage held by top 10 wallets

# Financial Thresholds
MIN_MARKET_CAP = 1000  # Minimum market cap in USD
MIN_LIQUIDITY = 5000  # Minimum liquidity in USD
MAX_VOLUME_LIQUIDITY_RATIO = 15  # Max volume/liquidity ratio (anti-pump detection)

# Social Media Requirements
REQUIRE_SOCIAL_PRESENCE = False  # Whether to require social media
MIN_SOCIAL_CHANNELS = 1  # Minimum number of social channels

# Contract Security
REQUIRE_MINT_REVOKED = True  # Must have mint authority revoked
REQUIRE_FREEZE_REVOKED = True  # Must have freeze authority revoked

# Bot Behavior
SCAN_INTERVAL_SECONDS = 10  # How often to check for new tokens
MAX_MESSAGES_PER_SCAN = 5  # Limit messages per scan to avoid spam
DELAY_BETWEEN_MESSAGES = 1.0  # Seconds between messages
GEM_DELAY_MULTIPLIER = 2.0  # Extra delay for high-quality gems

# Message Formatting
SHOW_DETAILED_ANALYSIS = True  # Show full security analysis
MAX_WARNINGS_DISPLAYED = 3  # Maximum warnings to show in message
INCLUDE_ADDITIONAL_LINKS = True  # Include RugCheck, Solscan links

# Strict Mode (for higher quality filtering)
STRICT_MODE_ENABLED = False  # Enable stricter filtering
STRICT_MODE_MIN_SCORE = 70  # Minimum score in strict mode
STRICT_MODE_MIN_HOLDERS = 50  # Minimum holders in strict mode
STRICT_MODE_MAX_TOP10 = 70  # Max top 10% in strict mode

# API Configuration
API_TIMEOUT_SECONDS = 10  # Timeout for API requests
MAX_RETRIES = 3  # Maximum API retry attempts

# Advanced Features
ENABLE_TRADING_ANALYSIS = True  # Enable trading pattern analysis
ENABLE_CONTRACT_SIMILARITY = True  # Enable contract duplication detection
ENABLE_VOLUME_ANALYSIS = True  # Enable volume/liquidity analysis

# Notification Settings
SEND_GEM_SUMMARY = True  # Send summary when gems are found
SEND_DAILY_STATS = False  # Send daily statistics (not implemented)

# Risk Categories and Emojis
RISK_EMOJIS = {
    "gem": "💎",  # Score >= 75
    "good": "⭐",  # Score >= 60
    "warning": "⚠️",  # Score >= 45
    "danger": "🚨",  # Score < 45
}

# Warning Messages
CRITICAL_WARNINGS = [
    "Mint authority NOT revoked",
    "Freeze authority NOT revoked",
    "Very high concentration",
    "Suspicious trading patterns",
]

# Green Flag Messages
POSITIVE_INDICATORS = [
    "Mint authority revoked",
    "Freeze authority revoked",
    "Well distributed holders",
    "Multiple social channels",
    "Established token",
]
