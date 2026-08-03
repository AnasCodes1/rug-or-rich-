# trading_pattern_analyzer.py
"""
Advanced trading pattern analysis module for detecting suspicious trading activity.
Integrates with GeckoTerminal API to analyze token trading patterns.
"""

import requests
import numpy as np
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
from collections import defaultdict, Counter
import logging

logger = logging.getLogger(__name__)


class TradingPatternAnalyzer:
    """Advanced trading pattern analyzer for cryptocurrency tokens."""

    def __init__(self, api_base_url: str = "https://api.geckoterminal.com/api/v2"):
        self.api_base_url = api_base_url

    def get_pool_trades(
        self, network: str, pool_address: str, min_volume_usd: float = 0
    ) -> List[Dict]:
        """Get recent trades from a liquidity pool."""
        try:
            url = f"{self.api_base_url}/networks/{network}/pools/{pool_address}/trades"
            params = {"trade_volume_in_usd_greater_than": min_volume_usd}

            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()

            data = response.json()
            return data.get("data", [])

        except Exception as e:
            logger.error(f"Failed to fetch trades: {e}")
            return []

    def get_token_pools(self, network: str, token_address: str) -> List[Dict]:
        """Get pools associated with a token."""
        try:
            url = f"{self.api_base_url}/networks/{network}/tokens/{token_address}"
            params = {"include": "top_pools"}

            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()

            data = response.json()
            pools = []

            # Extract pool information from relationships
            if (
                "relationships" in data.get("data", {})
                and "top_pools" in data["data"]["relationships"]
            ):
                pool_refs = data["data"]["relationships"]["top_pools"].get("data", [])
                pools = [pool["id"] for pool in pool_refs]

            return pools

        except Exception as e:
            logger.error(f"Failed to fetch token pools: {e}")
            return []

    def analyze_volume_patterns(self, trades: List[Dict]) -> Dict:
        """Analyze volume patterns for anomalies."""
        if not trades:
            return {"suspicious_volume": False, "volume_metrics": {}}

        volumes = []
        timestamps = []

        for trade in trades:
            attrs = trade.get("attributes", {})
            volume_usd = float(attrs.get("volume_in_usd", 0))
            timestamp = attrs.get("block_timestamp")

            if volume_usd > 0 and timestamp:
                volumes.append(volume_usd)
                timestamps.append(timestamp)

        if not volumes:
            return {"suspicious_volume": False, "volume_metrics": {}}

        volume_array = np.array(volumes)
        mean_volume = np.mean(volume_array)
        std_volume = np.std(volume_array)

        # Detect outliers (trades > 3 standard deviations from mean)
        outliers = volume_array[volume_array > mean_volume + 3 * std_volume]
        outlier_ratio = len(outliers) / len(volumes)

        # Check for volume clustering (high concentration of trades in short periods)
        volume_clustering_score = self._calculate_volume_clustering(volumes, timestamps)

        suspicious_volume = (
            outlier_ratio > 0.1  # More than 10% outliers
            or volume_clustering_score > 0.7  # High clustering score
        )

        return {
            "suspicious_volume": suspicious_volume,
            "volume_metrics": {
                "mean_volume": mean_volume,
                "std_volume": std_volume,
                "outlier_ratio": outlier_ratio,
                "clustering_score": volume_clustering_score,
                "total_trades": len(volumes),
            },
        }

    def detect_wash_trading(self, trades: List[Dict]) -> Dict:
        """Detect potential wash trading patterns."""
        if not trades:
            return {"wash_trading_likely": False, "wash_metrics": {}}

        # Group trades by transaction hash to identify related trades
        tx_groups = defaultdict(list)
        wallet_pairs = defaultdict(int)

        for trade in trades:
            attrs = trade.get("attributes", {})
            tx_hash = attrs.get("tx_hash")
            from_address = attrs.get("from_address", "").lower()
            to_address = attrs.get("to_address", "").lower()

            if tx_hash:
                tx_groups[tx_hash].append(trade)

            if from_address and to_address:
                # Create a sorted tuple to represent the wallet pair
                pair = tuple(sorted([from_address, to_address]))
                wallet_pairs[pair] += 1

        # Analyze patterns
        multi_trade_txs = len(
            [tx for tx, trades_list in tx_groups.items() if len(trades_list) > 1]
        )
        total_txs = len(tx_groups)
        multi_trade_ratio = multi_trade_txs / max(total_txs, 1)

        # Check for repeated wallet interactions
        repeated_pairs = len(
            [pair for pair, count in wallet_pairs.items() if count > 3]
        )
        unique_pairs = len(wallet_pairs)
        repeated_pair_ratio = repeated_pairs / max(unique_pairs, 1)

        wash_trading_likely = (
            multi_trade_ratio > 0.3  # 30%+ of transactions have multiple trades
            or repeated_pair_ratio > 0.2  # 20%+ of wallet pairs interact repeatedly
        )

        return {
            "wash_trading_likely": wash_trading_likely,
            "wash_metrics": {
                "multi_trade_ratio": multi_trade_ratio,
                "repeated_pair_ratio": repeated_pair_ratio,
                "unique_wallet_pairs": unique_pairs,
                "repeated_pairs": repeated_pairs,
            },
        }

    def detect_pump_dump(self, trades: List[Dict]) -> Dict:
        """Detect pump and dump patterns."""
        if not trades:
            return {"pump_dump_pattern": False, "pump_dump_metrics": {}}

        # Sort trades by timestamp
        sorted_trades = sorted(
            trades, key=lambda x: x.get("attributes", {}).get("block_timestamp", "")
        )

        prices = []
        volumes = []
        timestamps = []

        for trade in sorted_trades:
            attrs = trade.get("attributes", {})
            price = float(attrs.get("price_from_in_currency_token", 0))
            volume = float(attrs.get("volume_in_usd", 0))
            timestamp = attrs.get("block_timestamp")

            if price > 0 and volume > 0 and timestamp:
                prices.append(price)
                volumes.append(volume)
                timestamps.append(timestamp)

        if len(prices) < 10:  # Need sufficient data points
            return {"pump_dump_pattern": False, "pump_dump_metrics": {}}

        price_array = np.array(prices)
        volume_array = np.array(volumes)

        # Calculate price volatility
        price_changes = np.diff(price_array) / price_array[:-1]
        volatility = np.std(price_changes)

        # Look for rapid price increases followed by decreases
        max_price_idx = np.argmax(price_array)
        price_run_up = (
            (price_array[max_price_idx] - price_array[0]) / price_array[0]
            if price_array[0] > 0
            else 0
        )

        # Check volume concentration around price peak
        peak_window = max(1, len(volumes) // 10)  # 10% window around peak
        start_idx = max(0, max_price_idx - peak_window)
        end_idx = min(len(volumes), max_price_idx + peak_window)

        peak_volume = sum(volume_array[start_idx:end_idx])
        total_volume = sum(volume_array)
        peak_volume_ratio = peak_volume / total_volume if total_volume > 0 else 0

        pump_dump_pattern = (
            price_run_up > 0.5  # 50%+ price increase
            and volatility > 0.3  # High volatility
            and peak_volume_ratio > 0.4  # 40%+ volume concentrated around peak
        )

        return {
            "pump_dump_pattern": pump_dump_pattern,
            "pump_dump_metrics": {
                "price_run_up": price_run_up,
                "volatility": volatility,
                "peak_volume_ratio": peak_volume_ratio,
                "max_price_increase": (
                    np.max(price_changes) if len(price_changes) > 0 else 0
                ),
            },
        }

    def detect_bot_activity(self, trades: List[Dict]) -> Dict:
        """Detect high frequency bot trading activity."""
        if not trades:
            return {"bot_activity_high": False, "bot_metrics": {}}

        # Analyze timing patterns
        timestamps = []
        wallet_frequency = defaultdict(int)

        for trade in trades:
            attrs = trade.get("attributes", {})
            timestamp = attrs.get("block_timestamp")
            from_address = attrs.get("from_address", "").lower()

            if timestamp:
                try:
                    timestamps.append(
                        datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
                    )
                except:
                    continue
            if from_address:
                wallet_frequency[from_address] += 1

        if len(timestamps) < 5:
            return {"bot_activity_high": False, "bot_metrics": {}}

        timestamps.sort()

        # Calculate time intervals between trades
        intervals = [
            (timestamps[i + 1] - timestamps[i]).total_seconds()
            for i in range(len(timestamps) - 1)
        ]

        # Look for very regular intervals (potential bot behavior)
        interval_array = np.array(intervals)
        mean_interval = np.mean(interval_array)
        std_interval = np.std(interval_array)
        coefficient_of_variation = (
            std_interval / mean_interval if mean_interval > 0 else 0
        )

        # Check for wallets with high frequency trading
        high_freq_wallets = len(
            [addr for addr, count in wallet_frequency.items() if count > 10]
        )
        total_unique_wallets = len(wallet_frequency)
        high_freq_ratio = high_freq_wallets / max(total_unique_wallets, 1)

        # Very regular intervals suggest bot activity
        regular_intervals = (
            coefficient_of_variation < 0.3 and mean_interval < 300
        )  # < 5 minutes

        bot_activity_high = (
            regular_intervals
            or high_freq_ratio > 0.3  # 30%+ wallets are high frequency
            or mean_interval < 60  # Average interval < 1 minute
        )

        return {
            "bot_activity_high": bot_activity_high,
            "bot_metrics": {
                "mean_interval_seconds": mean_interval,
                "interval_cv": coefficient_of_variation,
                "high_freq_wallet_ratio": high_freq_ratio,
                "total_unique_wallets": total_unique_wallets,
                "high_freq_wallets": high_freq_wallets,
            },
        }

    def detect_sandwich_attacks(self, trades: List[Dict]) -> Dict:
        """Detect potential sandwich attack patterns."""
        if not trades:
            return {"sandwich_attacks": False, "sandwich_metrics": {}}

        # Group trades by block/timestamp to find potential sandwich patterns
        block_groups = defaultdict(list)

        for trade in trades:
            attrs = trade.get("attributes", {})
            block_number = attrs.get("block_number")
            timestamp = attrs.get("block_timestamp")

            # Group by block number or by minute if block number not available
            group_key = block_number
            if not group_key and timestamp:
                try:
                    dt = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
                    group_key = dt.strftime("%Y-%m-%d %H:%M")  # Group by minute
                except:
                    continue

            if group_key:
                block_groups[group_key].append(trade)

        sandwich_count = 0
        total_blocks = len(block_groups)

        for block_trades in block_groups.values():
            if len(block_trades) >= 3:  # Need at least 3 trades for sandwich
                # Look for pattern: large trade, victim trade, large trade (same direction as first)
                volumes = [
                    float(t.get("attributes", {}).get("volume_in_usd", 0))
                    for t in block_trades
                ]
                if len(volumes) >= 3:
                    # Check if first and last trades are significantly larger than middle ones
                    sorted_volumes = sorted(volumes)
                    large_threshold = sorted_volumes[-1] * 0.5  # 50% of largest trade

                    large_trades = [v for v in volumes if v > large_threshold]
                    if len(large_trades) >= 2:
                        sandwich_count += 1

        sandwich_ratio = sandwich_count / max(total_blocks, 1)
        sandwich_attacks = sandwich_ratio > 0.1  # 10% of blocks show sandwich patterns

        return {
            "sandwich_attacks": sandwich_attacks,
            "sandwich_metrics": {
                "sandwich_ratio": sandwich_ratio,
                "sandwich_blocks": sandwich_count,
                "total_blocks": total_blocks,
            },
        }

    def _calculate_volume_clustering(
        self, volumes: List[float], timestamps: List[str]
    ) -> float:
        """Calculate volume clustering score (0-1, higher = more clustered)."""
        if len(volumes) < 10:
            return 0.0

        try:
            # Convert timestamps to datetime objects
            dt_timestamps = []
            for ts in timestamps:
                try:
                    dt_timestamps.append(
                        datetime.fromisoformat(ts.replace("Z", "+00:00"))
                    )
                except:
                    continue

            if not dt_timestamps or len(dt_timestamps) != len(volumes):
                return 0.0

            start_time = min(dt_timestamps)
            end_time = max(dt_timestamps)
            total_duration = (end_time - start_time).total_seconds()

            if total_duration == 0:
                return 1.0  # All trades at same time = maximum clustering

            # Divide into windows and calculate volume distribution
            window_size = 3600  # 1 hour in seconds
            num_windows = max(1, int(total_duration / window_size))

            window_volumes = [0] * num_windows

            for vol, ts in zip(volumes, dt_timestamps):
                window_idx = min(
                    num_windows - 1,
                    int((ts - start_time).total_seconds() / window_size),
                )
                window_volumes[window_idx] += vol

            # Calculate clustering using coefficient of variation
            total_volume = sum(window_volumes)
            if total_volume == 0:
                return 0.0

            window_ratios = [vol / total_volume for vol in window_volumes]
            mean_ratio = 1.0 / num_windows

            # Higher variance in window ratios = more clustering
            variance = (
                sum((ratio - mean_ratio) ** 2 for ratio in window_ratios) / num_windows
            )
            clustering_score = min(1.0, variance * num_windows)  # Normalize

            return clustering_score

        except Exception as e:
            logger.error(f"Volume clustering calculation failed: {e}")
            return 0.0


def analyze_trading_patterns(token_address: str, network: str = "solana") -> Dict:
    """
    Analyze trading patterns for suspicious activity.

    Args:
        token_address: The token contract address to analyze
        network: The blockchain network (default: "solana")

    Returns:
        Dictionary containing analysis results and metrics
    """
    analyzer = TradingPatternAnalyzer()

    patterns = {
        "suspicious_volume": False,
        "wash_trading_likely": False,
        "pump_dump_pattern": False,
        "bot_activity_high": False,
        "sandwich_attacks": False,
        "analysis_timestamp": datetime.now().isoformat(),
        "token_address": token_address,
        "network": network,
        "overall_risk_level": "LOW",
    }

    try:
        if not token_address:
            logger.warning("No token address provided")
            return patterns

        # Get token's top pools
        pools = analyzer.get_token_pools(network, token_address)
        if not pools:
            logger.warning(f"No pools found for token {token_address}")
            return patterns

        # Analyze trades from the main pool (first/largest pool)
        main_pool = pools[0].split("_")[-1] if pools else None
        if not main_pool:
            logger.warning("Could not extract pool address")
            return patterns

        # Fetch trades with minimum volume threshold
        trades = analyzer.get_pool_trades(network, main_pool, min_volume_usd=10)

        if not trades:
            logger.warning(f"No trades found for pool {main_pool}")
            return patterns

        logger.info(f"Analyzing {len(trades)} trades for token {token_address}")

        # Run all analyses
        volume_analysis = analyzer.analyze_volume_patterns(trades)
        wash_analysis = analyzer.detect_wash_trading(trades)
        pump_dump_analysis = analyzer.detect_pump_dump(trades)
        bot_analysis = analyzer.detect_bot_activity(trades)
        sandwich_analysis = analyzer.detect_sandwich_attacks(trades)

        # Update patterns with results
        patterns.update(
            {
                "suspicious_volume": volume_analysis["suspicious_volume"],
                "wash_trading_likely": wash_analysis["wash_trading_likely"],
                "pump_dump_pattern": pump_dump_analysis["pump_dump_pattern"],
                "bot_activity_high": bot_analysis["bot_activity_high"],
                "sandwich_attacks": sandwich_analysis["sandwich_attacks"],
                "volume_metrics": volume_analysis.get("volume_metrics", {}),
                "wash_metrics": wash_analysis.get("wash_metrics", {}),
                "pump_dump_metrics": pump_dump_analysis.get("pump_dump_metrics", {}),
                "bot_metrics": bot_analysis.get("bot_metrics", {}),
                "sandwich_metrics": sandwich_analysis.get("sandwich_metrics", {}),
                "total_trades_analyzed": len(trades),
                "main_pool_address": main_pool,
            }
        )

        # Calculate overall risk score (0-100)
        risk_factors = [
            patterns["suspicious_volume"],
            patterns["wash_trading_likely"],
            patterns["pump_dump_pattern"],
            patterns["bot_activity_high"],
            patterns["sandwich_attacks"],
        ]
        risk_score = sum(risk_factors) * 20  # Each factor contributes 20 points
        patterns["risk_score"] = risk_score

        # Determine risk level
        if risk_score >= 80:
            patterns["overall_risk_level"] = "CRITICAL"
        elif risk_score >= 60:
            patterns["overall_risk_level"] = "HIGH"
        elif risk_score >= 40:
            patterns["overall_risk_level"] = "MEDIUM"
        elif risk_score >= 20:
            patterns["overall_risk_level"] = "LOW"
        else:
            patterns["overall_risk_level"] = "MINIMAL"

        logger.info(
            f"Trading analysis complete for {token_address}: Risk Score = {risk_score}/100 ({patterns['overall_risk_level']})"
        )

        return patterns

    except Exception as e:
        logger.error(f"Trading pattern analysis failed: {e}")
        patterns["error"] = str(e)
        patterns["overall_risk_level"] = "ERROR"
        return patterns


def get_trading_pattern_summary(patterns: Dict) -> str:
    """Generate a human-readable summary of trading pattern analysis."""
    if not patterns:
        return "No trading pattern data available"

    risk_score = patterns.get("risk_score", 0)
    risk_level = patterns.get("overall_risk_level", "UNKNOWN")
    total_trades = patterns.get("total_trades_analyzed", 0)

    summary = f"🔍 Trading Pattern Analysis Summary\n"
    summary += f"Risk Score: {risk_score}/100 ({risk_level})\n"
    summary += f"Trades Analyzed: {total_trades}\n\n"

    # Add specific warnings
    warnings = []
    if patterns.get("suspicious_volume"):
        warnings.append("⚠️ Suspicious volume patterns detected")
    if patterns.get("wash_trading_likely"):
        warnings.append("🚨 Potential wash trading activity")
    if patterns.get("pump_dump_pattern"):
        warnings.append("📈📉 Pump and dump pattern detected")
    if patterns.get("bot_activity_high"):
        warnings.append("🤖 High bot trading activity")
    if patterns.get("sandwich_attacks"):
        warnings.append("🥪 Sandwich attack patterns found")

    if warnings:
        summary += "Detected Issues:\n" + "\n".join(warnings)
    else:
        summary += "✅ No major suspicious patterns detected"

    return summary
