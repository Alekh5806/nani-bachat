import React, { useEffect, useRef, useState } from 'react';
import { ActivityIndicator, Platform, Pressable, View } from 'react-native';
import { ArrowRight2, DocumentDownload, ExportSquare, Share } from 'iconsax-react-native';
import Toast from 'react-native-toast-message';
import { WebView } from 'react-native-webview';

import { DatePickerField } from './DatePickerField';
import { ProfileSheet } from './ProfileSheet';
import { fetchPoolReport } from '../services/poolReport';
import {
  canShareReport, createReportFile, openReport, releaseReportFile, saveReport, shareReport,
} from '../services/reportFile';
import { useAuthStore } from '../store/authStore';
import { COLORS, RADIUS, SPACING, TYPE, themedStyles } from '../theme/colors';
import { todayInClub } from '../utils/portfolioHistory';
import { AppText as Text } from './AppText';

const INLINE_PREVIEW = Platform.OS === 'ios';

export const PoolReportSheet = ({ month, onDismiss }) => {
  const [today] = useState(todayInClub);
  const [day, setDay] = useState(today);
  const [report, setReport] = useState(null);
  const [canShare, setCanShare] = useState(false);
  const [downloadError, setDownloadError] = useState('');
  const [previewFailed, setPreviewFailed] = useState(false);
  const [attempt, setAttempt] = useState(0);
  const [actionError, setActionError] = useState('');
  const [busy, setBusy] = useState(false);
  const actionInProgress = useRef(false);
  const monthKey = month?.key;
  const title = month ? 'Monthly Pool Report' : 'Daily Pool Report';

  useEffect(() => {
    const controller = new AbortController();
    const token = useAuthStore.getState().token;
    let localFile;

    const download = async () => {
      try {
        const pdf = await fetchPoolReport({ day, month: monthKey, signal: controller.signal });
        if (controller.signal.aborted || token !== useAuthStore.getState().token) return;
        localFile = createReportFile(pdf);
        setReport(localFile);
        const available = await canShareReport(localFile);
        if (!controller.signal.aborted) setCanShare(available);
      } catch (error) {
        if (controller.signal.aborted || localFile) return;
        const status = error.response?.status;
        setDownloadError(status === 401 ? 'Sign in again to download your report.'
          : status === 400 ? 'Choose today or a past date.'
          : 'Couldn’t download the PDF.');
      }
    };
    download();

    return () => {
      controller.abort();
      if (localFile) releaseReportFile(localFile);
    };
  }, [day, monthKey, attempt]);

  const changeDate = (value) => {
    if (value === day || actionInProgress.current) return;
    setReport(null);
    setCanShare(false);
    setDownloadError('');
    setPreviewFailed(false);
    setActionError('');
    setDay(value);
  };

  const retry = () => {
    setDownloadError('');
    setAttempt((count) => count + 1);
  };

  const runAction = async (action, errorMessage) => {
    if (actionInProgress.current) return;
    actionInProgress.current = true;
    setBusy(true);
    setActionError('');
    try {
      if (await action(report)) {
        Toast.show({ type: 'success', text1: 'PDF saved' });
      }
    } catch (error) {
      if (error.name !== 'AbortError') setActionError(errorMessage);
    } finally {
      actionInProgress.current = false;
      setBusy(false);
    }
  };

  const showPreview = INLINE_PREVIEW && !!report && !previewFailed;

  return (
    <ProfileSheet
      title={title}
      subtitle={month?.label}
      onDismiss={onDismiss}
      expanded={showPreview}
    >
      {!month && (
        <DatePickerField label="Report date" value={day} onChange={changeDate} maxDate={today} today={today} />
      )}
      {!report ? (
        <View style={styles.status}>
          {downloadError ? (
            <>
              <Text accessibilityLiveRegion="polite" style={styles.statusText}>
                {downloadError}
              </Text>
              <Pressable accessibilityRole="button" onPress={retry} style={styles.retry}>
                <Text style={styles.retryText}>Try again</Text>
              </Pressable>
            </>
          ) : (
            <>
              <ActivityIndicator color={COLORS.accent} />
              <Text accessibilityLiveRegion="polite" style={styles.statusText}>Preparing PDF…</Text>
            </>
          )}
        </View>
      ) : (
        <>
          {showPreview && (
            <View style={styles.preview}>
              <WebView
                accessibilityLabel={`${title} PDF`}
                source={{ uri: report.uri }}
                allowingReadAccessToURL={report.uri}
                originWhitelist={['file://*']}
                javaScriptEnabled={false}
                onError={() => setPreviewFailed(true)}
                startInLoadingState
              />
            </View>
          )}
          {previewFailed && (
            <Text accessibilityLiveRegion="polite" style={styles.error}>
              Couldn’t preview this PDF. You can open it from Files after saving.
            </Text>
          )}
          {!!actionError && (
            <Text accessibilityLiveRegion="polite" style={styles.error}>{actionError}</Text>
          )}
          <View style={styles.actions}>
            {!INLINE_PREVIEW && (
              <ReportAction
                label="Open PDF"
                Icon={ExportSquare}
                disabled={busy}
                onPress={() => runAction(openReport, 'Couldn’t open the PDF. Save it and try a PDF reader.')}
              />
            )}
            {(!INLINE_PREVIEW || canShare) && (
              <ReportAction
                label={INLINE_PREVIEW ? 'Save or share PDF' : Platform.OS === 'web' ? 'Download PDF' : 'Save PDF'}
                Icon={DocumentDownload}
                disabled={busy}
                onPress={() => runAction(saveReport, 'Couldn’t save the PDF. Try again.')}
              />
            )}
            {!INLINE_PREVIEW && canShare && (
              <ReportAction
                label="Share PDF"
                Icon={Share}
                disabled={busy}
                onPress={() => runAction(shareReport, 'Couldn’t share the PDF. Try again.')}
              />
            )}
          </View>
        </>
      )}
    </ProfileSheet>
  );
};

const ReportAction = ({ Icon, label, onPress, disabled }) => (
  <Pressable
    accessibilityRole="button"
    accessibilityState={{ disabled }}
    onPress={onPress}
    disabled={disabled}
    style={({ pressed }) => [styles.action, (pressed || disabled) && styles.dim]}
  >
    <Icon size={20} color={COLORS.textSecondary} />
    <Text style={styles.actionLabel}>{label}</Text>
    <ArrowRight2 size={16} color={COLORS.textSecondary} />
  </Pressable>
);

const styles = themedStyles(() => ({
  status: { minHeight: 108, justifyContent: 'center', alignItems: 'center', gap: SPACING.md },
  statusText: { ...TYPE.body, color: COLORS.textSecondary, textAlign: 'center' },
  retry: {
    minHeight: 44, paddingHorizontal: SPACING.lg, justifyContent: 'center',
    borderRadius: RADIUS.full, backgroundColor: COLORS.surface,
  },
  retryText: { ...TYPE.button, color: COLORS.textPrimary },
  preview: { flex: 1, borderRadius: RADIUS.md, overflow: 'hidden', marginBottom: SPACING.md },
  actions: { gap: SPACING.xs },
  action: {
    flexDirection: 'row', alignItems: 'center', gap: SPACING.md, minHeight: 48,
    paddingHorizontal: SPACING.md, paddingVertical: SPACING.sm,
    borderRadius: RADIUS.lg, backgroundColor: COLORS.surface,
  },
  actionLabel: { ...TYPE.button, color: COLORS.textPrimary, flex: 1 },
  error: { ...TYPE.secondary, color: COLORS.loss, marginBottom: SPACING.md },
  dim: { opacity: 0.65 },
}));
