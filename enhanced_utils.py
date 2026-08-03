# enhanced_utils.py
from datetime import datetime, timedelta, timezone
import requests
import logging
import random
import time
from typing import Dict, List, Optional, Tuple

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# Import the enhanced trading pattern analyzer
try:
    from trading_pattern_analyzer import (
        analyze_trading_patterns as analyze_trading_patterns_advanced,
        get_trading_pattern_summary,
    )

    TRADING_ANALYSIS_AVAILABLE = True
    logging.info("Enhanced trading pattern analyzer imported successfully")
except ImportError as e:
    logging.warning(f"Could not import trading pattern analyzer: {e}")
    TRADING_ANALYSIS_AVAILABLE = False


def human_readable_time(iso_time):
    """Converts ISO time format to human-readable format."""
    try:
        if not iso_time:
            return "Unknown"
        dt = datetime.fromisoformat(iso_time.replace("Z", "+00:00"))
        now = datetime.now(timezone.utc)
        diff = now - dt

        if diff.days > 0:
            return f"{diff.days} days ago"
        elif diff.seconds // 3600 > 0:
            return f"{diff.seconds // 3600} hours ago"
        elif diff.seconds // 60 > 0:
            return f"{diff.seconds // 60} minutes ago"
        else:
            return f"{diff.seconds} seconds ago"
    except Exception as e:
        logging.error(f"Error parsing time {iso_time}: {e}")
        return "Unknown"


def format_number(value):
    """Formats large numbers with suffixes (K, M, B)."""
    if value is None or value == "N/A":
        return "N/A"
    try:
        value = float(value)
    except (ValueError, TypeError):
        return "N/A"

    if value >= 1_000_000_000:
        return f"{value / 1_000_000_000:.2f}B"
    elif value >= 1_000_000:
        return f"{value / 1_000_000:.2f}M"
    elif value >= 1_000:
        return f"{value / 1_000:.2f}K"
    else:
        return f"{value:.2f}"


def is_recently_created(pool_created_at, threshold_minutes=60):
    """Checks if a token was created within the given minutes."""
    try:
        if not pool_created_at:
            return False
        dt = datetime.fromisoformat(pool_created_at.replace("Z", "+00:00"))
        now = datetime.now(timezone.utc)
        diff = now - dt
        return diff <= timedelta(minutes=threshold_minutes)
    except Exception as e:
        logging.error(f"Error checking creation time {pool_created_at}: {e}")
        return False


def safe_get(data, key, default=None):
    """Safely get a value from a dictionary, handling None cases."""
    if data is None:
        return default
    return data.get(key, default)


def safe_float(value, default=0.0):
    """Safely convert a value to float, handling None and invalid cases."""
    if value is None:
        return default
    try:
        return float(value)
    except (ValueError, TypeError):
        return default


def safe_int(value, default=0):
    """Safely convert a value to int, handling None and invalid cases."""
    if value is None:
        return default
    try:
        return int(value)
    except (ValueError, TypeError):
        return default


def calculate_security_score(token_data: Dict) -> Tuple[int, List[str], List[str]]:
    """
    Calculate a security score (0-100) and return warning flags.
    Higher score = more likely to be legitimate.
    """
    if not token_data:
        return 0, ["🚨 CRITICAL: No token data available"], []

    score = 50  # Start with neutral score
    warnings = []
    green_flags = []

    # Age factor (older = more established)
    age_hours = safe_float(token_data.get("age_hours", 0))
    if age_hours < 1:
        score -= 20
        warnings.append("⚠️ VERY NEW TOKEN (<1h)")
    elif age_hours < 24:
        score -= 10
        warnings.append("⚠️ New token (<24h)")
    elif age_hours > 168:  # 1 week
        score += 15
        green_flags.append("✅ Established (>1 week)")

    # Volume to liquidity ratio analysis
    volume = safe_float(token_data.get("volume_24h", 0))
    liquidity = safe_float(token_data.get("liquidity", 0))

    if volume > 0 and liquidity > 0:
        vol_liq_ratio = volume / liquidity
        if vol_liq_ratio > 10:  # Very high volume vs liquidity = suspicious
            score -= 25
            warnings.append("🚨 SUSPICIOUS: Very high volume/liquidity ratio")
        elif vol_liq_ratio > 5:
            score -= 15
            warnings.append("⚠️ High volume/liquidity ratio")
        elif vol_liq_ratio > 1:
            score += 5
            green_flags.append("✅ Healthy trading activity")

    # Market cap analysis
    market_cap = safe_float(token_data.get("market_cap", 0))
    if market_cap > 0:
        if market_cap < 10000:  # Very small market cap
            score -= 10
            warnings.append("⚠️ Very low market cap (<$10K)")
        elif market_cap > 1000000:  # Over $1M market cap
            score += 10
            green_flags.append("✅ Substantial market cap")

    # Holder distribution analysis
    holder_count = safe_int(token_data.get("holder_count", 0))
    top_10_percent = safe_float(token_data.get("top_10_percent", 100))

    if holder_count < 50:
        score -= 15
        warnings.append("⚠️ Few holders (<50)")
    elif holder_count > 500:
        score += 10
        green_flags.append("✅ Good holder base (>500)")

    if top_10_percent > 80:
        score -= 20
        warnings.append("🚨 HIGH CONCENTRATION: Top 10 hold >80%")
    elif top_10_percent > 60:
        score -= 10
        warnings.append("⚠️ Top 10 hold >60%")
    elif top_10_percent < 40:
        score += 15
        green_flags.append("✅ Well distributed (<40% top 10)")

    # Authority checks
    mint_revoked = token_data.get("mint_revoked", False)
    freeze_revoked = token_data.get("freeze_revoked", False)

    if not mint_revoked:
        score -= 30
        warnings.append("🚨 CRITICAL: Mint authority NOT revoked")
    else:
        score += 10
        green_flags.append("✅ Mint authority revoked")

    if not freeze_revoked:
        score -= 20
        warnings.append("🚨 CRITICAL: Freeze authority NOT revoked")
    else:
        score += 10
        green_flags.append("✅ Freeze authority revoked")

    # Social presence
    social_count = safe_int(token_data.get("social_count", 0))
    if social_count >= 2:
        score += 10
        green_flags.append("✅ Multiple social channels")
    elif social_count == 1:
        score += 5
        green_flags.append("✅ Has social presence")
    else:
        score -= 5
        warnings.append("⚠️ No social media presence")

    # Contract similarity check
    if token_data.get("is_copied_contract", False):
        score -= 25
        warnings.append("🚨 SUSPICIOUS: Contract appears to be copied")

    # Trading pattern analysis integration
    trading_patterns = token_data.get("trading_patterns", {})
    if isinstance(trading_patterns, dict) and trading_patterns:
        # Adjust score based on trading pattern findings
        pattern_score_adjustment = 0
        
        if trading_patterns.get("suspicious_volume", False):
            pattern_score_adjustment -= 15
            warnings.append("🚨 TRADING: Suspicious volume patterns")
            
        if trading_patterns.get("wash_trading_likely", False):
            pattern_score_adjustment -= 25
            warnings.append("🚨 TRADING: Potential wash trading")
            
        if trading_patterns.get("pump_dump_pattern", False):
            pattern_score_adjustment -= 20
            warnings.append("🚨 TRADING: Pump & dump pattern")
            
        if trading_patterns.get("bot_activity_high", False):
            pattern_score_adjustment -= 10
            warnings.append("⚠️ TRADING: High bot activity")
            
        if trading_patterns.get("sandwich_attacks", False):
            pattern_score_adjustment -= 15
            warnings.append("🚨 TRADING: Sandwich attack patterns")
            
        # Add green flags for clean trading patterns
        total_trades = safe_int(trading_patterns.get("total_trades_analyzed", 0))
        if total_trades > 100:
            risk_score = safe_int(trading_patterns.get("risk_score", 100))
            if risk_score < 20:
                pattern_score_adjustment += 10
                green_flags.append("✅ Clean trading patterns")
            elif risk_score < 40:
                pattern_score_adjustment += 5
                green_flags.append("✅ Moderate trading activity")
        
        score += pattern_score_adjustment

    # Ensure score stays within bounds
    score = max(0, min(100, score))

    return score, warnings, green_flags


def check_contract_similarity(
    token_address: str, known_contracts: List[str] = None
) -> bool:
    """
    Check if contract appears to be copied from known projects.
    This is a simplified version - in production you'd want more sophisticated analysis.
    """
    if not token_address:
        return False

    if not known_contracts:
        # Some known legitimate contract patterns (simplified)
        known_contracts = [
            "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA",  # SPL Token Program
            "11111111111111111111111111111111",  # System Program
        ]

    try:
        # This is a placeholder for contract analysis
        # In a real implementation, you'd analyze the bytecode/source
        return False
    except Exception as e:
        logger.error(f"Contract similarity check failed: {e}")
        return False


def analyze_trading_patterns_basic(token_address: str) -> Dict:
    """
    Basic trading pattern analysis fallback when advanced analyzer is not available.
    """
    patterns = {
        "suspicious_volume": False,
        "wash_trading_likely": False,
        "pump_dump_pattern": False,
        "bot_activity_high": False,
        "sandwich_attacks": False,
        "risk_score": 0,
        "overall_risk_level": "UNKNOWN",
        "total_trades_analyzed": 0,
        "analysis_timestamp": datetime.now().isoformat(),
        "error": "Advanced trading pattern analyzer not available"
    }

    logger.warning(f"Using basic trading pattern analysis for {token_address}")
    return patterns


def get_detailed_token_info(token_address: str) -> Dict:
    """
    Fetch comprehensive token information including security metrics.
    """
    # Initialize with default values to prevent None errors
    token_data = {
        "address": token_address or "",
        "age_hours": 0,
        "volume_24h": 0,
        "liquidity": 0,
        "market_cap": 0,
        "holder_count": 0,
        "top_10_percent": 100,
        "mint_revoked": False,
        "freeze_revoked": False,
        "social_count": 0,
        "is_copied_contract": False,
        "trading_patterns": {},
    }

    if not token_address:
        logger.warning("No token address provided")
        return token_data

    try:
        # Fetch from GeckoTerminal API
        url = f"https://api.geckoterminal.com/api/v2/networks/solana/tokens/{token_address}/info"
        response = requests.get(url, timeout=10)

        if response.status_code == 200:
            data = response.json()

            # Safely extract data with null checks
            if data and isinstance(data, dict):
                data_section = safe_get(data, "data", {})
                if data_section and isinstance(data_section, dict):
                    attributes = safe_get(data_section, "attributes", {})

                    if attributes and isinstance(attributes, dict):
                        # Extract holder information
                        holders_data = safe_get(attributes, "holders", {})
                        if holders_data and isinstance(holders_data, dict):
                            token_data["holder_count"] = safe_int(
                                holders_data.get("count", 0)
                            )

                            distribution = safe_get(
                                holders_data, "distribution_percentage", {}
                            )
                            if distribution and isinstance(distribution, dict):
                                top_10 = safe_get(distribution, "top_10")
                                if top_10 is not None:
                                    token_data["top_10_percent"] = safe_float(
                                        top_10, 100
                                    )

                        # Extract authority information with safe string handling
                        mint_authority = safe_get(attributes, "mint_authority", "")
                        freeze_authority = safe_get(attributes, "freeze_authority", "")

                        # Handle None values for authority checks
                        if mint_authority is not None:
                            token_data["mint_revoked"] = str(
                                mint_authority
                            ).lower() in ["no", "null", "none", ""]
                        if freeze_authority is not None:
                            token_data["freeze_revoked"] = str(
                                freeze_authority
                            ).lower() in ["no", "null", "none", ""]

                        # Count social media presence with null checks
                        social_fields = [
                            safe_get(attributes, "twitter_handle"),
                            safe_get(attributes, "telegram_handle"),
                            safe_get(attributes, "discord_url"),
                            safe_get(attributes, "websites"),
                        ]
                        token_data["social_count"] = sum(
                            1 for field in social_fields if field and str(field).strip()
                        )
        else:
            logger.warning(
                f"API request failed with status {response.status_code} for {token_address}"
            )

        # Check for contract similarity
        token_data["is_copied_contract"] = check_contract_similarity(token_address)

        # Analyze trading patterns using the appropriate function
        if TRADING_ANALYSIS_AVAILABLE:
            try:
                logger.info(f"Running advanced trading pattern analysis for {token_address}")
                trading_patterns = analyze_trading_patterns_advanced(token_address, "solana")
                token_data["trading_patterns"] = trading_patterns
                
                # Log the analysis results
                if trading_patterns:
                    risk_level = trading_patterns.get("overall_risk_level", "UNKNOWN")
                    risk_score = trading_patterns.get("risk_score", 0)
                    total_trades = trading_patterns.get("total_trades_analyzed", 0)
                    logger.info(f"Trading analysis complete - Risk: {risk_level} ({risk_score}/100), Trades: {total_trades}")
                
            except Exception as e:
                logger.error(f"Advanced trading pattern analysis failed for {token_address}: {e}")
                token_data["trading_patterns"] = analyze_trading_patterns_basic(token_address)
        else:
            logger.info(f"Using basic trading pattern analysis for {token_address}")
            token_data["trading_patterns"] = analyze_trading_patterns_basic(token_address)

        # Random delay between 5-10 seconds to prevent rate limiting
        sleep_duration = random.uniform(5, 10)
        logger.info(f"Sleeping for {sleep_duration:.1f} seconds to avoid rate limiting")
        time.sleep(sleep_duration)

    except requests.exceptions.RequestException as e:
        logger.error(f"Network error fetching token info for {token_address}: {e}")
    except Exception as e:
        logger.error(f"Error fetching detailed token info for {token_address}: {e}")

    return token_data


def extract_token_info(pool):
    """Enhanced token info extraction with security analysis."""
    try:
        if not pool or not isinstance(pool, dict):
            logger.debug("Invalid pool data provided")
            return None

        attributes = safe_get(pool, "attributes", {})
        if not attributes:
            logger.debug("No attributes found in pool data")
            return None

        # Extract basic info with safe gets
        name = (
            safe_get(attributes, "name", "").strip()
            if safe_get(attributes, "name")
            else ""
        )
        base_token_price_usd = safe_get(attributes, "base_token_price_usd")
        quote_token_price_usd = safe_get(attributes, "quote_token_price_usd")
        address = (
            safe_get(attributes, "address", "").strip()
            if safe_get(attributes, "address")
            else ""
        )
        image_url = (
            safe_get(attributes, "image_url", "").strip()
            if safe_get(attributes, "image_url")
            else ""
        )
        pool_created_at = (
            safe_get(attributes, "pool_created_at", "").strip()
            if safe_get(attributes, "pool_created_at")
            else ""
        )

        # Extract transaction data with safe handling
        transactions = safe_get(attributes, "transactions", {})
        h24_data = safe_get(transactions, "h24", {}) if transactions else {}
        holders = safe_get(h24_data, "buyers", "N/A") if h24_data else "N/A"

        # Extract financial data with safe handling
        market_cap = (
            safe_get(attributes, "market_cap_usd")
            or safe_get(attributes, "fdv_usd")
            or "N/A"
        )
        liquidity = safe_get(attributes, "reserve_in_usd", "N/A")

        volume_usd = safe_get(attributes, "volume_usd", {})
        volume_24h = safe_get(volume_usd, "h24", "N/A") if volume_usd else "N/A"

        # Validate required fields
        if not name or not address or base_token_price_usd is None:
            logger.debug(
                f"Missing required fields for pool: {pool.get('id', 'unknown')}"
            )
            return None

        # Get token addresses from relationships with safe handling
        relationships = safe_get(pool, "relationships", {})
        base_token = safe_get(relationships, "base_token", {}) if relationships else {}
        base_token_data = safe_get(base_token, "data", {}) if base_token else {}
        base_token_id = safe_get(base_token_data, "id", "") if base_token_data else ""

        # Clean token address (remove network prefix if present)
        if base_token_id and base_token_id.startswith("solana_"):
            base_token_address = base_token_id.replace("solana_", "")
        else:
            base_token_address = base_token_id if base_token_id else address

        # Calculate age in hours with safe handling
        age_hours = 0
        if pool_created_at:
            try:
                dt = datetime.fromisoformat(pool_created_at.replace("Z", "+00:00"))
                now = datetime.now(timezone.utc)
                age_hours = (now - dt).total_seconds() / 3600
            except Exception as e:
                logger.debug(f"Error calculating age for {name}: {e}")

        token_info = {
            "name": name,
            "price": base_token_price_usd,
            "sol": quote_token_price_usd or "N/A",
            "address": base_token_address,
            "pool_address": address,
            "image_url": image_url,
            "pool_created_at": pool_created_at,
            "holders": holders,
            "market_cap": market_cap,
            "liquidity": liquidity,
            "volume": volume_24h,
            "age_hours": age_hours,
            "link": f"https://www.geckoterminal.com/solana/pools/{address}",
        }

        return token_info
    except Exception as e:
        logging.error(f"Error extracting token info: {e}")
        return None


def passes_advanced_security_filter(
    token_address: str, strict_mode: bool = False
) -> Tuple[bool, int, List[str], List[str]]:
    """
    Advanced security filtering with scoring system.
    Returns: (passes_filter, security_score, warnings, green_flags)
    """
    try:
        if not token_address:
            logger.warning("No token address provided for security filter")
            return False, 0, ["🚨 CRITICAL: No token address"], []

        # Get detailed token information
        detailed_info = get_detailed_token_info(token_address)

        if not detailed_info:
            logger.warning(f"No detailed info available for {token_address}")
            return False, 0, ["🚨 CRITICAL: Unable to fetch token data"], []

        # Calculate security score
        score, warnings, green_flags = calculate_security_score(detailed_info)

        # Determine if token passes filter
        min_score = 70 if strict_mode else 50
        passes = score >= min_score

        # Additional critical checks with safe value handling
        mint_revoked = detailed_info.get("mint_revoked", False)
        freeze_revoked = detailed_info.get("freeze_revoked", False)
        holder_count = safe_int(detailed_info.get("holder_count", 0))
        top_10_percent = safe_float(detailed_info.get("top_10_percent", 100))

        if not mint_revoked:
            passes = False
        if not freeze_revoked:
            passes = False
        if holder_count < 10:
            passes = False
        if top_10_percent > 90:
            passes = False

        # Additional trading pattern checks
        trading_patterns = detailed_info.get("trading_patterns", {})
        if isinstance(trading_patterns, dict) and trading_patterns:
            trading_risk_score = safe_int(trading_patterns.get("risk_score", 0))
            overall_risk_level = trading_patterns.get("overall_risk_level", "UNKNOWN")
            
            # Reject tokens with high trading risk
            if trading_risk_score >= 80 or overall_risk_level in ["CRITICAL", "HIGH"]:
                passes = False
                warnings.append(f"🚨 HIGH TRADING RISK: {overall_risk_level} ({trading_risk_score}/100)")

        logger.info(
            f"Token {token_address}: Score={score}, Passes={'✅' if passes else '❌'}"
        )

        return passes, score, warnings, green_flags

    except Exception as e:
        logger.error(f"Advanced security filter error for {token_address}: {e}")
        return False, 0, ["⚠️ Analysis failed - rejecting token"], []


def passes_info_filter(token_address, thresholds=None):
    """
    Original filter function with enhanced security checks.
    """
    try:
        if not token_address:
            return False

        passes, score, warnings, green_flags = passes_advanced_security_filter(
            token_address, strict_mode=False
        )
        return passes
    except Exception as e:
        logger.error(f"Filter error for {token_address}: {e}")
        return False  # Reject token if filter fails


def get_trading_analysis_summary(token_address: str) -> str:
    """
    Get a formatted summary of trading pattern analysis for a token.
    """
    try:
        if not TRADING_ANALYSIS_AVAILABLE:
            return "⚠️ Advanced trading pattern analysis not available"
            
        # Run the analysis
        patterns = analyze_trading_patterns_advanced(token_address, "solana")
        
        if not patterns:
            return "❌ Unable to analyze trading patterns"
            
        # Use the summary function from the trading pattern analyzer
        summary = get_trading_pattern_summary(patterns)
        
        return summary
        
    except Exception as e:
        logger.error(f"Error generating trading analysis summary: {e}")
        return f"⚠️ Trading analysis failed: {str(e)}"
