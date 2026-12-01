from datetime import date
from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.test import APITestCase

from contributions.models import Contribution
from dividends.models import Dividend
from investments.models import Stock
from portfolio.models import PortfolioSnapshot

from .data import daily_activity
from .daily import portfolio_sections

TODAY = date(2026, 12, 1)
PAST = date(2026, 11, 29)
PDF = 'application/pdf'


class PoolReportTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        members = get_user_model().objects
        cls.member = members.create_user(phone='0000000001', name='Test member')
        cls.admin = members.create_user(phone='0000000002', name='Test admin', role='admin')
        Contribution.objects.create(member=cls.member, month='2026-11', status='paid', paid_date=PAST)
        Contribution.objects.create(member=cls.admin, month='2026-11', status='paid', paid_date=PAST)
        Contribution.objects.create(member=cls.admin, month='2026-12', status='unpaid')
        PortfolioSnapshot.objects.create(date=date(2026, 11, 28), total_current_value=Decimal('2750'))
        PortfolioSnapshot.objects.create(date=TODAY, total_current_value=Decimal('9999'))
        purchase = Stock.objects.create(
            symbol='TEST.NS', name='Test & Co', quantity=2, buy_price=Decimal('100'),
            current_price=Decimal('115'), buy_date=PAST,
            original_purchase={
                'symbol': 'TEST.NS', 'date': PAST.isoformat(), 'quantity': 3, 'amount': '300.00',
            },
        )
        Stock.objects.create(
            symbol=purchase.symbol, name=purchase.name, quantity=1, buy_price=purchase.buy_price,
            buy_date=PAST, purchase_lot=purchase, is_sold=True, sell_date=PAST,
            sell_price=Decimal('130'), sell_brokerage=Decimal('5'),
        )
        Dividend.objects.create(
            stock=purchase, dividend_per_share=Decimal('10'), ex_date=PAST, payment_date=TODAY,
        )

    def setUp(self):
        self.client.force_authenticate(self.member)
        self.enterContext(patch('reports.views.timezone.localdate', return_value=TODAY))

    def test_pdf_accept_header_works_for_both_report_endpoints(self):
        for route, params in [
            ('monthly-report', {'month': '2026-11'}),
            ('daily-report', {}),
            ('daily-report', {'date': PAST.isoformat()}),
            ('daily-report', {'date': '0001-01-01'}),
        ]:
            with self.subTest(route=route, params=params):
                response = self.client.get(reverse(f'reports:{route}'), params, HTTP_ACCEPT=PDF)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response['Content-Type'], PDF)
                self.assertIn('.pdf', response['Content-Disposition'])
                self.assertEqual(response['Cache-Control'], 'private, no-store')
                body = b''.join(response.streaming_content)
                self.assertTrue(body.startswith(b'%PDF-'))
                self.assertTrue(body.rstrip().endswith(b'%%EOF'))

    def test_invalid_periods_return_json_to_pdf_clients(self):
        for route, params in [
            ('monthly-report', {'month': '2026-13'}),
            ('daily-report', {'date': '2026-11-31'}),
            ('daily-report', {'date': '20261129'}),
            ('daily-report', {'date': '2026-12-02'}),
        ]:
            with self.subTest(route=route, params=params):
                response = self.client.get(reverse(f'reports:{route}'), params, HTTP_ACCEPT=PDF)
                self.assertEqual(response.status_code, 400)
                self.assertTrue(response.json())

    def test_reports_require_authentication_even_with_pdf_accept_header(self):
        self.client.force_authenticate(None)
        for route in ['daily-report', 'monthly-report']:
            with self.subTest(route=route):
                response = self.client.get(reverse(f'reports:{route}'), HTTP_ACCEPT=PDF)
                self.assertEqual(response.status_code, 401)
                self.assertIn('detail', response.json())

    def test_activity_counts_buy_once_after_a_partial_sale_and_respects_payment_visibility(self):
        totals, payments, purchases, sales, dividends = daily_activity(PAST, self.member)
        self.assertEqual(totals, {'count': 2, 'amount': Decimal('2000.00')})
        self.assertEqual([row.member for row in payments], [self.member])
        self.assertEqual(len(daily_activity(PAST, self.admin)[1]), 2)
        self.assertEqual([(row['quantity'], row['amount']) for row in purchases], [(3, '300.00')])
        self.assertEqual([row.net_sale_proceeds for row in sales], [Decimal('125.00')])
        self.assertEqual(dividends, [])
        self.assertEqual([row.total_dividend for row in daily_activity(TODAY, self.admin)[4]], [Decimal('20.00')])

    def test_historical_report_uses_only_snapshots_on_or_before_requested_date(self):
        with patch('reports.daily.value_chart') as chart:
            _, live_portfolio = portfolio_sections(PAST, TODAY)
        self.assertIsNone(live_portfolio)
        chart.assert_called_once_with({date(2026, 11, 28): Decimal('2750.00')})
        self.assertEqual(PortfolioSnapshot.objects.count(), 2)
