"""Purchase history shared by the transactions API and reports."""


def purchase_events(lots):
    lots = list(lots)
    purchases = {lot.pk: lot for lot in lots if lot.purchase_lot_id is None}
    for lot in lots:
        if lot.purchase_lot_id and lot.purchase_lot.original_purchase:
            purchases.setdefault(lot.purchase_lot_id, lot.purchase_lot)

    for lot in purchases.values():
        purchase = lot.original_purchase or {
            'symbol': lot.symbol,
            'name': lot.name,
            'date': lot.buy_date.isoformat(),
            'quantity': lot.quantity,
            'price': lot.buy_price,
            'brokerage': lot.brokerage,
            'amount': lot.total_invested,
            'buyer_name': lot.buyer.name if lot.buyer else None,
            'notes': '' if lot.is_sold else lot.notes,
        }
        yield {
            **purchase,
            'id': lot.pk,
            'type': 'buy',
            'has_remaining_lot': not lot.is_sold and lot.deleted_at is None,
            'legacy': lot.is_sold and not lot.original_purchase,
        }
