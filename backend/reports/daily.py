"""Printable daily portfolio and transaction summary."""
import io
import re
from datetime import timedelta
from decimal import Decimal
from xml.sax.saxutils import escape

from django.utils import timezone
from reportlab.graphics.shapes import Circle, Drawing, Line, PolyLine, Rect, String
from reportlab.lib.colors import HexColor, white
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import LongTable, Paragraph, SimpleDocTemplate, Spacer, Table

from portfolio.models import PortfolioSnapshot
from portfolio.services import PortfolioService

from .data import daily_activity

EDGE = 42
WIDTH = A4[0] - 2 * EDGE
INK = HexColor('#152137')
MUTED = HexColor('#4F5F76')
BLUE = HexColor('#1E41DB')
PALE = HexColor('#F2F5FA')
BORDER = HexColor('#DCE4F0')
GREEN = HexColor('#137535')
RED = HexColor('#B91C1C')

BODY = ParagraphStyle('Body', fontName='Helvetica', fontSize=9.5, leading=13, textColor=INK)
NOTE = ParagraphStyle('Note', parent=BODY, fontSize=9, leading=12, textColor=MUTED)
CAPTION = ParagraphStyle('Caption', parent=NOTE, keepWithNext=True, spaceAfter=7)
SECTION = ParagraphStyle(
    'Section', parent=BODY, fontName='Helvetica-Bold', fontSize=14,
    leading=18, spaceBefore=16, spaceAfter=7, keepWithNext=True,
)
TITLE = ParagraphStyle(
    'Title', parent=BODY, fontName='Helvetica-Bold', fontSize=27, leading=30, spaceAfter=5,
)
RIGHT = ParagraphStyle('Right', parent=BODY, alignment=TA_RIGHT)
TABLE_HEADER = ParagraphStyle('Table header', parent=NOTE, fontName='Helvetica-Bold')
TABLE_HEADER_RIGHT = ParagraphStyle('Right table header', parent=TABLE_HEADER, alignment=TA_RIGHT)
VALUE = ParagraphStyle('Value', parent=BODY, fontName='Helvetica-Bold', fontSize=14, leading=18)
HERO_VALUE = ParagraphStyle(
    'Hero value', parent=VALUE, fontSize=30, leading=34, textColor=white, spaceBefore=3,
)
HERO_LABEL = ParagraphStyle('Hero label', parent=NOTE, fontName='Helvetica-Bold', textColor=white)
HERO_SOURCE = ParagraphStyle('Hero source', parent=NOTE, textColor=HexColor('#DCE4F0'))


def money(value, *, signed=False):
    amount = Decimal(str(value or 0))
    whole, fraction = f'{abs(amount):.2f}'.split('.')
    whole = re.sub(r'(?<=\d)(?=(?:\d{2})*\d{3}$)', ',', whole)
    sign = '-' if amount < 0 else '+' if signed and amount > 0 else ''
    return f'{sign}{whole}.{fraction}'


def count_label(count, unit):
    return f'{count} {unit}' + ('s' if count != 1 else '')


def table(headers, rows, widths):
    heading = [
        Paragraph(escape(label), TABLE_HEADER_RIGHT if label.endswith('(INR)') else TABLE_HEADER)
        for label in headers
    ]
    data = [
        [Paragraph(escape(str(value)), RIGHT if header.endswith('(INR)') else BODY)
         for header, value in zip(headers, row)]
        for row in rows
    ]
    return LongTable([heading, *data], colWidths=widths, repeatRows=1, style=[
        ('BACKGROUND', (0, 0), (-1, 0), PALE),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [white, PALE]),
        ('LINEBELOW', (0, 0), (-1, 0), 0.6, BORDER),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 10),
        ('RIGHTPADDING', (0, 0), (-1, -1), 10),
        ('TOPPADDING', (0, 0), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
    ])


def cards(items):
    cells = []
    for label, value, detail, color in items:
        cells.append([
            Paragraph(label, NOTE),
            Paragraph(f'<font color="{color.hexval()}">{escape(value)}</font>', VALUE),
            Paragraph(detail, NOTE),
        ])
    return Table([cells], colWidths=[WIDTH / len(cells)] * len(cells), style=[
        ('BACKGROUND', (0, 0), (-1, -1), PALE),
        ('LINEAFTER', (0, 0), (-2, 0), 1, white),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 10),
        ('RIGHTPADDING', (0, 0), (-1, -1), 10),
        ('TOPPADDING', (0, 0), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
    ])


def value_chart(points):
    chart = Drawing(WIDTH, 114)
    chart.add(Rect(0, 0, WIDTH, 114, rx=8, ry=8, fillColor=PALE, strokeColor=None))
    left, right, bottom, top = 105, WIDTH - 17, 28, 96
    low, high = min(points.values()), max(points.values())
    first, last = min(points), max(points)
    for value, y in ((low, bottom), (high, top)) if low != high else ((low, (bottom + top) / 2),):
        chart.add(Line(left, y, right, y, strokeColor=BORDER, strokeWidth=0.7))
        chart.add(String(left - 9, y - 3, money(value), fontName='Helvetica',
                         fontSize=8.5, fillColor=MUTED, textAnchor='end'))

    coordinates = []
    for day, value in sorted(points.items()):
        x = left + (right - left) * (day - first).days / (last - first).days if first != last else (left + right) / 2
        y = bottom + (top - bottom) * float((value - low) / (high - low)) if low != high else (bottom + top) / 2
        coordinates.append((x, y))
    if len(coordinates) > 1:
        chart.add(PolyLine(coordinates, strokeColor=BLUE, strokeWidth=1.8))
    for x, y in coordinates:
        chart.add(Circle(x, y, 2.3, fillColor=BLUE, strokeColor=white, strokeWidth=0.5))
    chart.add(String(coordinates[0][0], 11, first.strftime('%d %b'), fontName='Helvetica', fontSize=8.5,
                     fillColor=MUTED, textAnchor='start' if first != last else 'middle'))
    if first != last:
        chart.add(String(right, 11, last.strftime('%d %b'), fontName='Helvetica',
                         fontSize=8.5, fillColor=MUTED, textAnchor='end'))
    return chart


def portfolio_sections(day, today):
    snapshots = PortfolioSnapshot.objects.filter(date__lte=day)
    start = day - timedelta(days=min(29, day.toordinal() - 1))
    points = dict(snapshots.filter(date__gte=start)
                  .values_list('date', 'total_current_value'))
    current = day == today
    portfolio = None
    if current:
        portfolio = PortfolioService.get_portfolio_summary(include_holdings=True)
        points[day] = Decimal(str(portfolio['current_value']))
        source = 'Latest quotes stored or cached by the app'
    else:
        snapshot = snapshots.first()
        if snapshot:
            portfolio = {
                'current_value': snapshot.total_current_value,
                'total_invested': snapshot.total_invested,
                'profit_loss': snapshot.total_profit_loss,
                'growth_percentage': snapshot.profit_loss_percentage,
                'total_dividends': snapshot.total_dividends,
            }
            source = f'Portfolio snapshot from {snapshot.date:%d %B %Y}'
            if snapshot.date != day:
                source += ' (latest available before this date)'

    sections = []
    if portfolio is None:
        sections.append(Paragraph('No portfolio snapshot is available on or before this date.', NOTE))
    else:
        hero = Table([[[Paragraph('POOL VALUE  /  INR', HERO_LABEL),
                        Paragraph(money(portfolio['current_value']), HERO_VALUE),
                        Paragraph(source, HERO_SOURCE)]]], colWidths=[WIDTH], style=[
            ('BACKGROUND', (0, 0), (-1, -1), INK),
            ('LEFTPADDING', (0, 0), (-1, -1), 16),
            ('TOPPADDING', (0, 0), (-1, -1), 12),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
        ])
        pnl = portfolio['profit_loss']
        sections.extend([hero, Spacer(1, 6), cards([
            ('Capital invested', money(portfolio['total_invested']), 'INR', INK),
            ('Total profit / loss', money(pnl, signed=True), f'{portfolio["growth_percentage"]:+.2f}%',
             GREEN if pnl > 0 else RED if pnl < 0 else INK),
            ('Total dividends', money(portfolio['total_dividends']), 'INR', INK),
        ])])

    if points:
        sections.extend([
            Paragraph('Recent Portfolio Value', SECTION),
            Paragraph('Recorded valuations over the last 30 days (INR).', CAPTION),
            value_chart(points),
        ])
    return sections, portfolio if current else None


def activity_sections(day, user):
    totals, payments, purchases, sales, dividends = daily_activity(day, user)
    sections = [
        Paragraph('Activity on This Date', SECTION),
        cards([
            ('Contributions', money(totals['amount']), count_label(totals['count'], 'payment'), INK),
            ('Purchases', money(sum(Decimal(str(row['amount'])) for row in purchases)),
             count_label(len(purchases), 'trade'), INK),
            ('Sales proceeds', money(sum(row.net_sale_proceeds for row in sales)), count_label(len(sales), 'trade'), INK),
            ('Dividends paid', money(sum(row.total_dividend for row in dividends)), count_label(len(dividends), 'payment'), INK),
        ]),
    ]
    entries = [
        ('Contribution', row.member.name, row.month, money(row.amount))
        for row in payments
    ] + [
        ('Purchase', row['symbol'], f'{row["quantity"]} shares, incl. fees', money(row['amount']))
        for row in purchases
    ] + [
        ('Sale', row.symbol, f'{row.quantity} shares, net of fees', money(row.net_sale_proceeds))
        for row in sales
    ] + [
        ('Dividend', row.stock.symbol, f'Ex-date {row.ex_date:%d %b %Y}', money(row.total_dividend))
        for row in dividends
    ]
    sections.append(Spacer(1, 7))
    if totals['count'] > len(payments):
        sections.append(Paragraph('Contribution totals cover the pool. Payment details show only your entries.', NOTE))
        sections.append(Spacer(1, 6))
    if entries:
        sections.append(table(
            ['Type', 'Member / stock', 'Details', 'Amount (INR)'],
            entries, [86, 157, WIDTH - 353, 110],
        ))
    elif not totals['count']:
        sections.append(Paragraph('No contributions, trades or dividend payments were recorded on this date.', NOTE))
    return sections


def holding_sections(portfolio):
    sections = [
        Paragraph('Current Holdings and Cash', SECTION),
        cards([
            ('Stock value', money(portfolio['active_stock_value']), 'INR', INK),
            ('Pool cash', money(portfolio['cash_balance']), 'INR', INK),
            ('Realized P/L', money(portfolio['realized_profit_loss'], signed=True), 'INR', INK),
            ('Unrealized P/L', money(portfolio['unrealized_profit_loss'], signed=True), 'INR', INK),
        ]),
        Spacer(1, 7),
    ]
    holdings = portfolio['holdings']
    if holdings:
        sections.append(table(
            ['Stock', 'Shares', 'Market value (INR)'],
            [(row['symbol'] + ' / ' + row['name'], row['quantity'], money(row['value'])) for row in holdings],
            [WIDTH - 191, 61, 130],
        ))
    else:
        sections.append(Paragraph('There are no open stock positions.', NOTE))
    return sections


def generate_daily_report(day, today, user):
    buffer = io.BytesIO()
    document = SimpleDocTemplate(
        buffer, pagesize=A4, title=f'Nani Bachat Daily Pool Report - {day.isoformat()}',
        author='Nani Bachat', leftMargin=EDGE - 6, rightMargin=EDGE - 6,
        topMargin=65, bottomMargin=44,
    )
    generated_at = timezone.localtime()

    def page_frame(canvas, doc):
        page_top = A4[1] - 39
        canvas.setFillColor(BLUE)
        canvas.setFont('Helvetica-Bold', 11)
        canvas.drawString(EDGE, page_top, 'NANI BACHAT')
        canvas.setFillColor(MUTED)
        canvas.setFont('Helvetica', 9)
        canvas.drawRightString(A4[0] - EDGE, page_top, 'DAILY POOL REPORT  /  ' + day.strftime('%d %b %Y').upper())
        canvas.setStrokeColor(BORDER)
        canvas.line(EDGE, page_top - 10, A4[0] - EDGE, page_top - 10)
        canvas.line(EDGE, 39, A4[0] - EDGE, 39)
        canvas.drawString(EDGE, 25, f'Generated {generated_at:%d %b %Y, %I:%M %p} IST')
        canvas.drawRightString(A4[0] - EDGE, 25, f'Page {doc.page}')

    sections, portfolio = portfolio_sections(day, today)
    content = [
        Paragraph('Daily Pool Report', TITLE),
        Paragraph(f'{day:%A, %d %B %Y} &nbsp; | &nbsp; All amounts in INR', NOTE),
        Spacer(1, 13),
        *sections,
        *activity_sections(day, user),
    ]
    if portfolio is not None:
        content.extend(holding_sections(portfolio))
    document.build(content, onFirstPage=page_frame, onLaterPages=page_frame)
    buffer.seek(0)
    return buffer
