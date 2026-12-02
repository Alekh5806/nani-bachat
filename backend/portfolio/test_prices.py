from datetime import timedelta
from decimal import Decimal
from threading import Event
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TransactionTestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from investments.models import Stock
from portfolio import services
from portfolio.services import StockPriceService


class StockPricePollingTests(TransactionTestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        self.client = APIClient()
        self.client.force_authenticate(get_user_model().objects.create_user(phone='9000000001', name='Member'))
        checked = timezone.now() - timedelta(minutes=2)
        self.stock = Stock.objects.create(
            symbol='POOL.NS', name='Pool', quantity=2, buy_price=100, current_price=110,
            buy_date=timezone.localdate(), last_price_update=checked, market_quote_at=checked,
        )
        self.holdings_url = reverse('investments:stock-summary')
        self.dashboard_url = reverse('portfolio:dashboard')

    @patch.object(StockPriceService, '_get_yahoo_chart_price')
    def test_same_poll_returns_new_quote_and_followup_reuses_it(self, fetch):
        symbol = self.stock.symbol
        fetch.side_effect = lambda symbol: StockPriceService._build_price_data(
            symbol, 125, 115, timestamp=timezone.now().timestamp(),
        )

        dashboard = self.client.get(self.dashboard_url).json()
        self.assertEqual(dashboard['portfolio']['active_stock_value'], 250)
        self.assertEqual(self.client.get(self.holdings_url).json()['total_current_value'], 250)
        fetch.assert_called_once_with(symbol)
        self.stock.refresh_from_db()
        self.assertEqual(self.stock.current_price, Decimal('125.00'))

        cache.delete_many([f'stock_price_{symbol}', f'stock_price_attempt_{symbol}'])
        fetch.side_effect = lambda symbol: StockPriceService._build_price_data(
            symbol, 130, 115, timestamp=timezone.now().timestamp(),
        )
        self.assertEqual(self.client.get(self.holdings_url).json()['total_current_value'], 260)

    @patch.object(StockPriceService, 'get_stock_price', return_value=None)
    def test_failed_quote_keeps_saved_price_and_avoids_immediate_retry(self, fetch):
        self.assertEqual(self.client.get(self.holdings_url).json()['total_current_value'], 220)
        dashboard = self.client.get(self.dashboard_url).json()
        self.assertEqual(dashboard['portfolio']['active_stock_value'], 220)
        fetch.assert_called_once_with(self.stock.symbol)

    @patch('portfolio.services.PRICE_REFRESH_WAIT', 0)
    @patch.object(StockPriceService, 'get_stock_price')
    def test_poll_returns_saved_price_while_the_same_refresh_is_in_flight(self, fetch):
        started, release = Event(), Event()

        def slow_quote(symbol):
            started.set()
            release.wait(5)

        fetch.side_effect = slow_quote
        try:
            self.assertEqual(self.client.get(self.holdings_url).json()['total_current_value'], 220)
            self.assertTrue(started.wait(2))
            self.assertEqual(self.client.get(self.holdings_url).json()['total_current_value'], 220)
            fetch.assert_called_once_with(self.stock.symbol)
        finally:
            release.set()
            self.assertTrue(services._refresh_done.wait(2))
