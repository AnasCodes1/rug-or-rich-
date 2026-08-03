# 💎 Enhanced Gem Hunter Bot

An advanced Telegram bot that monitors new Solana tokens and identifies potential gems using comprehensive security analysis and scam detection algorithms.

## 📸 Live in Action

![Rug or Rich live channel screenshot](./Screenshot.png)

*Live scans from the [Rug or Rich](https://t.me/Rug_orRich) Telegram channel — real-time security scoring on newly launched Solana tokens.*

## 🚀 Features

### 🛡️ Advanced Security Analysis
- **Smart Contract Authority Checks**: Verifies mint and freeze authorities are revoked
- **Holder Distribution Analysis**: Prevents whale-controlled tokens
- **Volume/Liquidity Ratio Monitoring**: Detects suspicious pump schemes
- **Contract Similarity Detection**: Identifies copied contracts
- **Trading Pattern Analysis**: Spots wash trading and bot activity
- **Multi-Factor Security Scoring**: 0-100 score based on multiple criteria

### 💎 Gem Detection System
- **💎 POTENTIAL GEM** (Score ≥75): High-quality tokens with excellent security
- **⭐ QUALITY TOKEN** (Score ≥60): Good tokens with decent fundamentals  
- **⚠️ RISKY** (Score ≥45): Minimum threshold tokens with warnings
- **🚨 HIGH RISK** (Score <45): Filtered out automatically

### 🔍 Enhanced Filtering Criteria
- Mint authority must be revoked (anti-rug protection)
- Freeze authority must be revoked (prevents freezing)
- Minimum holder count requirements
- Maximum concentration limits (top 10 holders)
- Age verification (avoids brand new tokens)
- Social presence validation
- Financial health checks

## 📋 Installation

### Prerequisites
```bash
pip install python-telegram-bot requests
```

### Setup Steps

1. **Get Telegram Bot Token**
   - Message @BotFather on Telegram
   - Create new bot with `/newbot`
   - Save the token to `token.txt`

2. **Configure Channel**
   - Create/use existing Telegram channel
   - Add your bot as administrator
   - Update `CHAT_ID` in the code

3. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Run the Bot**
   ```bash
   python enhanced_bot.py
   ```

## 🎛️ Configuration Options

Edit `config.py` to customize bot behavior:

### Security Thresholds
```python
GEM_SCORE_THRESHOLD = 75      # Minimum score for gems
MIN_SCORE_THRESHOLD = 45      # Minimum score to send
MIN_HOLDERS = 10              # Minimum holder count
MAX_TOP10_PERCENTAGE = 90     # Max top 10 wallet concentration
```

### Timing Settings
```python
SCAN_INTERVAL_SECONDS = 10    # Check frequency
MAX_TOKEN_AGE_MINUTES = 60    # Maximum token age
DELAY_BETWEEN_MESSAGES = 1.0  # Rate limiting
```

### Advanced Features
```python
STRICT_MODE_ENABLED = False   # Enable stricter filtering
ENABLE_TRADING_ANALYSIS = True # Trading pattern detection
SHOW_DETAILED_ANALYSIS = True  # Full security breakdown
```

## 🤖 Bot Commands

- `/start` - Initialize bot and show features
- `/stats` - Display bot statistics and metrics
- `/threshold <number>` - Adjust minimum security score (0-100)

## 📊 Security Scoring System

### Scoring Factors

| Factor | Impact | Description |
|--------|--------|-------------|
| **Token Age** | ±20 points | Newer = riskier, established = safer |
| **Volume/Liquidity Ratio** | ±25 points | High ratio indicates manipulation |
| **Market Cap** | ±10 points | Very low cap = higher risk |
| **Holder Count** | ±15 points | More holders = better distribution |
| **Top 10 Concentration** | ±20 points | High concentration = whale risk |
| **Mint Authority** | ±30 points | Not revoked = critical risk |
| **Freeze Authority** | ±20 points | Not revoked = major risk |
| **Social Presence** | ±10 points | Multiple channels = legitimacy |
| **Contract Similarity** | -25 points | Copied contracts = suspicious |

### Risk Categories

- **💎 GEM (75-100)**: Excellent security, low risk, potential for growth
- **⭐ GOOD (60-74)**: Solid fundamentals, moderate risk
- **⚠️ RISKY (45-59)**: Some concerns, higher risk
- **🚨 DANGER (<45)**: Multiple red flags, avoid

## 🚨 Key Anti-Scam Features

### 🛡️ Honeypot Detection
- Checks for sell restrictions in smart contracts
- Validates liquidity can be withdrawn
- Monitors for dynamic tax changes

### 🐋 Anti-Whale Protection
- Analyzes holder distribution patterns
- Flags tokens with excessive concentration
- Monitors for coordinated buying/selling

### 📊 Volume Analysis
- Compares volume to liquidity ratios
- Detects artificial volume inflation
- Identifies wash trading patterns

### 🔒 Authority Verification
- Ensures mint authority is revoked (prevents infinite minting)
- Confirms freeze authority is revoked (prevents freezing tokens)
- Validates contract ownership status

## 📈 Message Format Example

Each alert includes network, price, market cap, liquidity, volume, and a full security breakdown with a 0-100 score — see the [live screenshot above](#-live-in-action) for a real example.

```
💎 POTENTIAL GEM DETECTED! 💎
💎 SafeMoonKiller
🧠 Network: Solana
💰 Price: $0.000000123456
💱 SOL Price: $89.45
🕒 Created: 2 hours ago
👥 Holders (24h): 245
📊 Market Cap: $125.50K
💧 Liquidity: $45.30K
📈 Volume (24h): $67.80K

🛡️ Security Score: 82/100 🟢 (HIGH QUALITY GEM)
✅ Mint authority revoked
✅ Freeze authority revoked
✅ Well distributed (<40% top 10)
✅ Multiple social channels
✅ Healthy trading activity

🏷️ Address: 7xKHD8...9mF2p
```

## ⚠️ Important Disclaimers

1. **NOT FINANCIAL ADVICE**: This bot is for informational purposes only
2. **HIGH RISK**: Memecoins are extremely risky investments
3. **DO YOUR RESEARCH**: Always verify information independently
4. **START SMALL**: Never invest more than you can afford to lose
5. **SCAM AWARENESS**: Even "gems" can be elaborate scams

## 🔧 Troubleshooting

### Common Issues

**Bot not starting:**
- Check `token.txt` file exists and contains valid bot token
- Verify bot has admin permissions in target channel

**No tokens being sent:**
- Lower `MIN_SCORE_THRESHOLD` in config
- Check API endpoints are accessible
- Verify network connectivity

**Rate limiting:**
- Increase `DELAY_BETWEEN_MESSAGES`
- Reduce `MAX_MESSAGES_PER_SCAN`
- Check Telegram bot limits

### Logs and Debugging
- Check console output for error messages
- Enable debug logging: `logging.basicConfig(level=logging.DEBUG)`
- Monitor API response codes and errors

## 🚀 Advanced Usage

### Custom Filtering
Modify `passes_advanced_security_filter()` to add custom logic:
```python
# Add custom criteria
if token_data.get('custom_metric') < threshold:
    score -= 15
    warnings.append("⚠️ Custom warning")
```

### Additional APIs
Integrate more data sources:
- Birdeye API for advanced metrics
- Jupiter API for DEX data
- Custom contract analysis tools

### Notifications
Add custom notification channels:
- Discord webhooks
- Email alerts
- Mobile push notifications

## 📞 Support

For issues, suggestions, or contributions:
1. Check existing issues first
2. Provide detailed error logs
3. Include configuration details
4. Test with minimal setup

---

**Remember**: This tool helps identify potentially safer tokens, but ALL crypto investments carry significant risk. Never invest more than you can afford to lose!