import api from '../config/api';
import { todayInClub } from '../utils/portfolioHistory';

const REPORT_TIME_ZONE = 'Asia/Kolkata';
const monthName = new Intl.DateTimeFormat('en-IN', {
  timeZone: REPORT_TIME_ZONE, year: 'numeric', month: 'long',
});

export const PDF_MIME_TYPE = 'application/pdf';

export const getReportMonth = (date = new Date()) => ({
  key: todayInClub(date).slice(0, 7), label: monthName.format(date),
});

export const fetchPoolReport = async ({ day, month, signal }) => {
  const period = month ? 'monthly' : 'daily';
  const { data } = await api.get(`/reports/${period}/`, {
    params: month ? { month } : { date: day },
    responseType: 'arraybuffer',
    headers: { Accept: `${PDF_MIME_TYPE}, application/json` },
    signal,
  });
  const bytes = new Uint8Array(data);
  if (String.fromCharCode(...bytes.subarray(0, 5)) !== '%PDF-') {
    throw new Error('Invalid PDF response');
  }
  return {
    bytes,
    name: month ? `Nani-Bachat-Pool-Report-${month}.pdf` : `Nani-Bachat-Daily-Report-${day}.pdf`,
  };
};
