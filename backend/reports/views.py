"""Authenticated PDF downloads with JSON errors."""
from datetime import date

from django.http import FileResponse
from django.utils import timezone
from rest_framework.exceptions import NotAcceptable, ValidationError
from rest_framework.negotiation import DefaultContentNegotiation
from rest_framework.permissions import IsAuthenticated
from rest_framework.renderers import JSONRenderer
from rest_framework.views import APIView

from .daily import generate_daily_report
from .generators import generate_monthly_report


class ReportNegotiation(DefaultContentNegotiation):
    def select_renderer(self, request, renderers, format_suffix=None):
        # Reports return a FileResponse directly. DRF only renders errors and metadata.
        try:
            return super().select_renderer(request, renderers, format_suffix)
        except NotAcceptable:
            if not request.accepts('application/pdf'):
                raise
            renderer = renderers[0]
            return renderer, renderer.media_type


class ReportView(APIView):
    permission_classes = [IsAuthenticated]
    renderer_classes = [JSONRenderer]
    content_negotiation_class = ReportNegotiation

    @staticmethod
    def download(buffer, filename):
        response = FileResponse(
            buffer, as_attachment=True, filename=filename, content_type='application/pdf',
        )
        response['Cache-Control'] = 'private, no-store'
        return response


class MonthlyReportView(ReportView):
    def get(self, request):
        month = request.query_params.get('month', timezone.localdate().isoformat()[:7])
        try:
            date.fromisoformat(f'{month}-01')
        except ValueError:
            raise ValidationError({'month': 'Use YYYY-MM for the report month.'})
        return self.download(
            generate_monthly_report(month, request.user), f'PoolVest_Report_{month}.pdf',
        )


class DailyReportView(ReportView):
    def get(self, request):
        today = timezone.localdate()
        raw_date = request.query_params.get('date', today.isoformat())
        try:
            day = date.fromisoformat(raw_date)
        except ValueError:
            raise ValidationError({'date': 'Use YYYY-MM-DD for the report date.'})
        if day.isoformat() != raw_date:
            raise ValidationError({'date': 'Use YYYY-MM-DD for the report date.'})
        if day > today:
            raise ValidationError({'date': 'Choose today or a past date.'})
        return self.download(
            generate_daily_report(day, today, request.user),
            f'Nani-Bachat-Daily-Report-{day.isoformat()}.pdf',
        )
