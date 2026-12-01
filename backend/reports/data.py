"""Ledger data shared by the pool reports."""
from django.db.models import Count, Q, Sum

from contributions.models import Contribution
from dividends.models import Dividend
from investments.models import Stock
from investments.transactions import purchase_events


def visible_contributions(queryset, user):
    if user.is_staff or user.role == 'admin':
        return queryset
    return queryset.filter(member=user)


def daily_activity(day, user):
    """Read the selected day's entries using their recorded transaction dates."""
    paid = Contribution.objects.filter(status='paid', paid_date=day)
    totals = paid.aggregate(count=Count('pk'), amount=Sum('amount'))
    contributions = visible_contributions(paid, user).select_related('member').order_by('member__name', 'pk')
    lots = list(Stock.objects.filter(
        Q(buy_date=day) | Q(is_sold=True, sell_date=day),
    ).select_related('buyer', 'purchase_lot').order_by('symbol', 'pk'))
    purchases = [
        event for event in purchase_events(lot for lot in lots if lot.buy_date == day)
        if event['date'] == day.isoformat()
    ]
    sales = [lot for lot in lots if lot.is_sold and lot.sell_date == day]
    dividends = Dividend.objects.filter(payment_date=day).select_related('stock').order_by('stock__symbol', 'pk')
    return totals, list(contributions), purchases, sales, list(dividends)
