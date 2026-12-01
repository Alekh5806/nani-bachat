"""
Stock price service for PoolVest.
Fetches real-time stock prices from Yahoo Finance.
Supports NSE stocks with .NS suffix.
"""
import logging
import math
import threading
import time
from datetime import datetime, timezone as utc_timezone
from decimal import Decimal
from django.core.cache import cache
from django.utils import timezone

logger = logging.getLogger(__name__)

# Cache live quotes briefly so the app can feel current without hammering Yahoo.
PRICE_CACHE_TIMEOUT = 60

# Price refreshes run in the background so API requests never wait on Yahoo.
_refresh_lock = threading.Lock()
_last_refresh = 0.0
HISTORY_CACHE_TIMEOUT = 1800


class StockPriceService:
    """Service to fetch and cache stock prices from Yahoo Finance."""

    @staticmethod
    def _build_price_data(symbol: str, current_price, previous_close, name: str = None, timestamp=None) -> dict:
        current_price = StockPriceService._to_float(current_price)
        previous_close = StockPriceService._to_float(previous_close)

        if not math.isfinite(current_price) or current_price <= 0:
            return None
        if not math.isfinite(previous_close):
            previous_close = 0
        try:
            quote_at = datetime.fromtimestamp(float(timestamp), utc_timezone.utc) if timestamp else None
        except (ValueError, TypeError, OverflowError, OSError):
            quote_at = None

        day_change = current_price - previous_close if previous_close > 0 else 0
        day_change_pct = (day_change / previous_close * 100) if previous_close > 0 else 0

        return {
            'symbol': symbol,
            'current_price': round(current_price, 2),
            'previous_close': round(previous_close, 2),
            'day_change': round(day_change, 2),
            'day_change_pct': round(day_change_pct, 2),
            'day_change_percentage': round(day_change_pct, 2),
            'name': name or symbol,
            'quote_at': quote_at,
            'fetched_at': timezone.now(),
        }

    @staticmethod
    def _fast_info_value(fast_info, key: str, default=0):
        """Read yfinance fast_info values across object/dict implementations."""
        try:
            value = getattr(fast_info, key)
        except Exception:
            try:
                value = fast_info.get(key, default)
            except Exception:
                value = default

        return value if value is not None else default

    @staticmethod
    def _to_float(value, default=0) -> float:
        try:
            return float(value)
        except (TypeError, ValueError):
            return default

    @staticmethod
    def _get_yahoo_chart_price(symbol: str) -> dict:
        """Fetch quote data from Yahoo's chart endpoint without yfinance wrappers."""
        try:
            import requests

            response = requests.get(
                f'https://query1.finance.yahoo.com/v8/finance/chart/{symbol}',
                params={'range': '1d', 'interval': '1m'},
                headers={'User-Agent': 'Mozilla/5.0'},
                timeout=15,
            )
            response.raise_for_status()

            payload = response.json()
            result = (payload.get('chart', {}).get('result') or [None])[0]
            if not result:
                return None

            meta = result.get('meta', {})
            current_price = meta.get('regularMarketPrice')
            previous_close = meta.get('previousClose') or meta.get('chartPreviousClose')

            return StockPriceService._build_price_data(
                symbol,
                current_price,
                previous_close,
                meta.get('shortName') or meta.get('longName'),
                timestamp=meta.get('regularMarketTime'),
            )
        except Exception as e:
            logger.warning(f'Yahoo chart price fetch failed for {symbol}: {e}')
            return None

    @staticmethod
    def get_stock_price(symbol: str, allow_fallback: bool = True) -> dict:
        """
        Fetch current stock price for a given symbol.
        Results are cached briefly. allow_fallback=False skips the slow yfinance
        retries (used by search, which would rather drop a symbol than wait).
        """
        cache_key = f'stock_price_{symbol}'
        cached = cache.get(cache_key)
        if cached:
            return cached

        price_data = StockPriceService._get_yahoo_chart_price(symbol)
        if price_data:
            cache.set(cache_key, price_data, PRICE_CACHE_TIMEOUT)
            return price_data
        if not allow_fallback:
            return None

        try:
            import yfinance as yf
            ticker = yf.Ticker(symbol)

            fast_info = ticker.fast_info
            current_price = StockPriceService._to_float(
                StockPriceService._fast_info_value(fast_info, 'last_price')
            )
            previous_close = StockPriceService._to_float(
                StockPriceService._fast_info_value(fast_info, 'previous_close')
            )
            timestamp = None

            if current_price <= 0:
                hist = ticker.history(period='5d')
                if not hist.empty:
                    current_price = StockPriceService._to_float(hist['Close'].iloc[-1])
                    if len(hist) > 1:
                        previous_close = StockPriceService._to_float(hist['Close'].iloc[-2])

            if current_price <= 0:
                info = ticker.info
                current_price = StockPriceService._to_float(
                    info.get('currentPrice') or info.get('regularMarketPrice')
                )
                previous_close = StockPriceService._to_float(info.get('previousClose'))
                timestamp = info.get('regularMarketTime')

            if current_price <= 0:
                logger.warning(f'No usable price returned for {symbol}')
                return None

            price_data = StockPriceService._build_price_data(
                symbol,
                current_price,
                previous_close,
                timestamp=timestamp,
            )
            if price_data:
                cache.set(cache_key, price_data, PRICE_CACHE_TIMEOUT)
            return price_data
        except Exception as e:
            logger.error(f'Failed to fetch price for {symbol}: {e}')
            return None

    @staticmethod
    def refresh_in_background(symbols: list = None) -> None:
        """
        Start a price refresh without blocking the caller. Runs at most once per
        cache window and never two at the same time; requests keep using the
        prices already stored in the database until the refresh finishes.
        """
        global _last_refresh
        if time.time() - _last_refresh < PRICE_CACHE_TIMEOUT:
            return
        if not _refresh_lock.acquire(blocking=False):
            return
        _last_refresh = time.time()

        def run():
            from django.db import close_old_connections
            try:
                StockPriceService.refresh_active_stock_prices(symbols)
            except Exception as e:
                logger.warning(f'Background price refresh failed: {e}')
            finally:
                close_old_connections()
                _refresh_lock.release()

        threading.Thread(target=run, daemon=True).start()

    @staticmethod
    def refresh_active_stock_prices(symbols: list = None) -> int:
        """
        Refresh and persist latest prices for active holdings.
        This is safe to call from API requests, so production does not depend
        on a separate Celery Beat process for price updates.
        """
        from django.db.models import Q
        from investments.models import Stock

        active_stocks = Stock.objects.filter(is_sold=False)
        if symbols is None:
            symbols = list(active_stocks.order_by('symbol').values_list('symbol', flat=True).distinct())

        updated = 0
        for symbol in symbols:
            price_data = StockPriceService.get_stock_price(symbol)
            current_price = price_data.get('current_price') if price_data else None
            if current_price and current_price > 0:
                fetched_at = price_data.get('fetched_at') or timezone.now()
                quote_at = price_data.get('quote_at')
                target = active_stocks.filter(symbol=symbol).filter(
                    Q(last_price_update__isnull=True) | Q(last_price_update__lte=fetched_at)
                )
                if quote_at:
                    target = target.filter(Q(market_quote_at__isnull=True) | Q(market_quote_at__lte=quote_at))
                else:
                    target = target.filter(market_quote_at__isnull=True)
                count = target.update(
                    current_price=Decimal(str(round(float(current_price), 2))),
                    last_price_update=fetched_at,
                    market_quote_at=quote_at,
                    previous_close=price_data.get('previous_close') or None,
                )
                updated += count

        return updated

    @staticmethod
    def get_multiple_prices(symbols: list) -> dict:
        """Fetch prices for multiple symbols at once."""
        results = {}
        for symbol in symbols:
            results[symbol] = StockPriceService.get_stock_price(symbol)
        return results

    @staticmethod
    def get_stock_history(symbol: str, period: str = '1y') -> list:
        """Fetch historical price data for charts."""
        cache_key = f'stock_history_{symbol}_{period}'
        cached = cache.get(cache_key)
        if cached:
            return cached

        try:
            import yfinance as yf
            ticker = yf.Ticker(symbol)
            hist = ticker.history(period=period)
            data = [
                {'date': str(date.date()), 'close': round(row['Close'], 2)}
                for date, row in hist.iterrows()
            ]
            cache.set(cache_key, data, HISTORY_CACHE_TIMEOUT)
            return data
        except Exception as e:
            logger.error(f'Failed to fetch history for {symbol}: {e}')
            return []


class PortfolioService:
    """Service for portfolio-level calculations."""

    @staticmethod
    def save_current_snapshot(portfolio=None):
        """Record the same valuation shown on the dashboard, using the club day.

        Also called on reads so history does not depend on a Celery worker being
        deployed. Never backdate today's prices to fill missing historical days.
        """
        from django.contrib.auth import get_user_model
        from portfolio.models import PortfolioSnapshot

        if portfolio is None:
            portfolio = PortfolioService.get_portfolio_summary()
        return PortfolioSnapshot.objects.update_or_create(
            date=timezone.localdate(),
            defaults={
                'total_invested': portfolio['total_invested'],
                'total_current_value': portfolio['current_value'],
                'total_profit_loss': portfolio['profit_loss'],
                'profit_loss_percentage': portfolio['growth_percentage'],
                'total_dividends': portfolio['total_dividends'],
                'member_count': get_user_model().objects.filter(is_active=True).count(),
            },
        )

    @staticmethod
    def _money(value) -> Decimal:
        """Convert database/numeric values to Decimal without float drift."""
        return Decimal(str(value or 0))

    @staticmethod
    def get_portfolio_summary(*, include_holdings=False) -> dict:
        """Calculate complete portfolio summary, including cash from realized sales."""
        from investments.models import Stock
        from dividends.models import Dividend
        from contributions.models import Contribution, MonthlyPool
        from django.db.models import Sum

        active_stocks = Stock.objects.filter(is_sold=False)
        sold_stocks = Stock.objects.filter(is_sold=True)

        active_stock_invested = Decimal('0.00')
        active_stock_value = Decimal('0.00')
        sold_stock_invested = Decimal('0.00')
        realized_sale_value = Decimal('0.00')
        holdings = {}

        # Get unique symbols and fetch live prices
        symbols = active_stocks.order_by('symbol').values_list('symbol', flat=True).distinct()
        live_prices = {}
        for symbol in symbols:
            # Cached quotes only: no network call inside a request.
            price_data = cache.get(f'stock_price_{symbol}')
            if price_data and price_data.get('current_price', 0) > 0:
                live_prices[symbol] = PortfolioService._money(price_data['current_price'])

        for s in active_stocks:
            invested = s.total_invested
            active_stock_invested += invested

            # Use live price if available, otherwise use stored current_price
            price = live_prices.get(s.symbol, s.current_price)
            value = price * s.quantity
            active_stock_value += value
            if include_holdings:
                holding = holdings.setdefault(s.symbol, {
                    'symbol': s.symbol, 'name': s.name, 'quantity': 0, 'value': Decimal('0.00'),
                })
                holding['quantity'] += s.quantity
                holding['value'] += value

        for s in sold_stocks:
            sold_stock_invested += s.total_invested
            realized_sale_value += s.net_sale_proceeds

        total_dividends = Dividend.objects.aggregate(
            total=Sum('total_dividend')
        )['total'] or Decimal('0.00')

        total_contributions = Contribution.objects.filter(
            status='paid'
        ).aggregate(
            total=Sum('amount')
        )['total'] or Decimal('0.00')

        stock_purchase_cost = active_stock_invested + sold_stock_invested
        # The buyer funded the exact trade. Only whole rupees earn personal credit.
        uncredited = MonthlyPool.objects.aggregate(total=Sum('uncredited_paise'))['total'] or Decimal('0.00')
        capital_basis = total_contributions + uncredited if total_contributions > 0 else stock_purchase_cost
        cash_balance = capital_basis + realized_sale_value - stock_purchase_cost
        total_current_value = active_stock_value + cash_balance + total_dividends
        realized_profit_loss = realized_sale_value - sold_stock_invested
        unrealized_profit_loss = active_stock_value - active_stock_invested
        total_profit_loss = total_current_value - capital_basis

        growth_percentage = (
            (total_profit_loss / capital_basis * 100)
            if capital_basis > 0 else 0
        )

        summary = {
            'total_invested': round(float(capital_basis), 2),
            'current_value': round(float(total_current_value), 2),
            'profit_loss': round(float(total_profit_loss), 2),
            'growth_percentage': round(float(growth_percentage), 2),
            'total_dividends': float(total_dividends),
            'total_returns': round(float(total_profit_loss), 2),
            'cash_balance': round(float(cash_balance), 2),
            'active_stock_value': round(float(active_stock_value), 2),
            'active_stock_invested': round(float(active_stock_invested), 2),
            'stock_purchase_cost': round(float(stock_purchase_cost), 2),
            'realized_sale_value': round(float(realized_sale_value), 2),
            'realized_profit_loss': round(float(realized_profit_loss), 2),
            'unrealized_profit_loss': round(float(unrealized_profit_loss), 2),
        }
        if include_holdings:
            summary['holdings'] = sorted(holdings.values(), key=lambda holding: (-holding['value'], holding['symbol']))
        return summary

    @staticmethod
    def get_member_portfolio(member) -> dict:
        """
        Calculate portfolio details for a specific member.
        Falls back to equal split if no paid contributions exist.
        """
        portfolio = PortfolioService.get_portfolio_summary()
        ownership = float(member.ownership_percentage) / 100

        # Fallback: if ownership is 0 but there are active members,
        # assume equal split among all active members
        if ownership == 0:
            from django.contrib.auth import get_user_model
            MemberModel = get_user_model()
            active_count = MemberModel.objects.filter(is_active=True).count()
            if active_count > 0:
                ownership = 1.0 / active_count

        current_value = round(portfolio['current_value'] * ownership, 2)
        invested = float(member.total_contribution)
        # If no paid contributions yet, use equal split of total invested
        if invested == 0 and ownership > 0:
            invested = round(portfolio['total_invested'] * ownership, 2)
        profit_loss = round(current_value - invested, 2)
        dividend_earned = round(portfolio['total_dividends'] * ownership, 2)

        return {
            'member_id': member.id,
            'name': member.name,
            'phone': member.phone,
            'role': member.role,
            'total_contribution': invested,
            'ownership_percentage': round(ownership * 100, 2),
            'current_value': current_value,
            'profit_loss': profit_loss,
            'dividend_earned': dividend_earned,
        }

    @staticmethod
    def get_allocation_data() -> list:
        """Get stock allocation for pie chart."""
        from investments.models import Stock

        active_stocks = Stock.objects.filter(is_sold=False)
        symbols = active_stocks.order_by('symbol').values_list('symbol', flat=True).distinct()

        allocation = []
        total_value = 0

        for symbol in symbols:
            stocks = active_stocks.filter(symbol=symbol)
            first = stocks.first()
            qty = sum(s.quantity for s in stocks)
            quote = cache.get(f'stock_price_{symbol}') or {}
            price = PortfolioService._money(quote.get('current_price'))
            value = float(sum((price if price > 0 else s.current_price) * s.quantity for s in stocks))
            total_value += value
            allocation.append({
                'symbol': symbol,
                'name': first.name,
                'value': round(value, 2),
                'quantity': qty,
            })

        cash_balance = PortfolioService.get_portfolio_summary().get('cash_balance', 0)
        if cash_balance > 0:
            total_value += cash_balance
            allocation.append({
                'symbol': 'CASH',
                'name': 'Pool Cash',
                'value': round(cash_balance, 2),
                'quantity': None,
            })

        # Calculate percentages
        for item in allocation:
            item['percentage'] = round(
                (item['value'] / total_value * 100) if total_value > 0 else 0, 2
            )

        allocation.sort(key=lambda x: x['value'], reverse=True)
        return allocation
