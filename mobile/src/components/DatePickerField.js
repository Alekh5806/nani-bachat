/**
 * Date Picker Field
 *
 * A calendar popover built from plain React Native primitives so it behaves
 * the same on iOS, Android and the web build (the community date picker has
 * no web implementation). Reads and writes 'YYYY-MM-DD' strings, which is
 * exactly what the Django serializers expect.
 */
import React, { useMemo, useState } from 'react';
import { View, Pressable } from 'react-native';
import { DialogCard } from './DialogCard';
import { Icon } from './Icon';
import { AppIcon } from './Icon';
import { COLORS, RADIUS, SPACING, themedStyles, TYPE } from '../theme/colors';
import { AppText } from './AppText';

const MONTH_NAMES = [
  'January', 'February', 'March', 'April', 'May', 'June',
  'July', 'August', 'September', 'October', 'November', 'December',
];
const WEEKDAYS = ['S', 'M', 'T', 'W', 'T', 'F', 'S'];

const pad = (n) => String(n).padStart(2, '0');

export const toDateString = (date) =>
  `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;

export const todayString = () => toDateString(new Date());

/** Parses 'YYYY-MM-DD' as a local date; returns null for anything else. */
export const parseDateString = (value) => {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(String(value || ''))) return null;
  const [year, month, day] = value.split('-').map(Number);
  const parsed = new Date(year, month - 1, day);
  if (
    parsed.getFullYear() !== year
    || parsed.getMonth() !== month - 1
    || parsed.getDate() !== day
  ) return null;
  return parsed;
};

/** '2026-04-07' -> '07 Apr 2026'. Falls back to the raw value. */
export const formatDateDisplay = (value) => {
  const parsed = parseDateString(value);
  if (!parsed) return value || '';
  return `${pad(parsed.getDate())} ${MONTH_NAMES[parsed.getMonth()].substring(0, 3)} ${parsed.getFullYear()}`;
};

export const DatePickerField = ({
  label,
  value,
  onChange,
  placeholder = 'Select date',
  minDate,
  maxDate,
  today = todayString(),
  error,
  clearable = false,
  style,
  icon = '📅',
}) => {
  const [open, setOpen] = useState(false);
  const selected = parseDateString(value);
  const todayDate = parseDateString(today);
  const [cursor, setCursor] = useState(() => selected || todayDate);

  const min = parseDateString(minDate);
  const max = parseDateString(maxDate);

  const openPicker = () => {
    setCursor(selected || todayDate);
    setOpen(true);
  };

  const isDisabled = (date) => {
    if (min && date < min) return true;
    if (max && date > max) return true;
    return false;
  };

  const days = useMemo(() => {
    const year = cursor.getFullYear();
    const month = cursor.getMonth();
    const firstWeekday = new Date(year, month, 1).getDay();
    const daysInMonth = new Date(year, month + 1, 0).getDate();
    const cells = [];
    for (let i = 0; i < firstWeekday; i += 1) cells.push(null);
    for (let day = 1; day <= daysInMonth; day += 1) cells.push(new Date(year, month, day));
    return cells;
  }, [cursor]);

  const shiftMonth = (delta) => {
    setCursor((prev) => new Date(prev.getFullYear(), prev.getMonth() + delta, 1));
  };

  const shiftYear = (delta) => {
    setCursor((prev) => new Date(prev.getFullYear() + delta, prev.getMonth(), 1));
  };

  const pick = (date) => {
    if (isDisabled(date)) return;
    onChange(toDateString(date));
    setOpen(false);
  };

  return (
    <View style={[styles.container, style]}>
      {label && <AppText style={styles.label}>{label}</AppText>}

      <Pressable
        accessibilityRole="button"
        accessibilityLabel={`${label || 'Date'}, ${value ? formatDateDisplay(value) : placeholder}`}
        accessibilityState={{ expanded: open }}
        onPress={openPicker}
        style={({ pressed }) => [
          styles.field,
          error && styles.fieldError,
          pressed && styles.fieldPressed,
        ]}
      >
        <Icon name={icon} size={18} color={COLORS.textMuted} style={styles.icon} />
        <AppText style={[styles.fieldText, !value && styles.placeholder]}>
          {value ? formatDateDisplay(value) : placeholder}
        </AppText>
        {clearable && !!value ? (
          <Pressable accessibilityRole="button" accessibilityLabel="Clear date" onPress={() => onChange('')} hitSlop={10} style={styles.clearBtn}>
            <AppIcon name="close-circle" size={18} color={COLORS.textMuted} />
          </Pressable>
        ) : (
          <AppIcon name="calendar-outline" size={18} color={COLORS.textMuted} />
        )}
      </Pressable>

      {!!error && <AppText style={styles.errorText} accessibilityLiveRegion="polite">{error}</AppText>}

      <DialogCard
        visible={open}
        title="Select date"
        onDismiss={() => setOpen(false)}
        buttons={[
          { text: 'Cancel', onPress: () => setOpen(false) },
          { text: 'Today', onPress: () => pick(todayDate) },
        ]}
      >
        <View style={styles.calendar}>
        {/* Month / year navigation */}
        <View style={styles.navRow}>
          <Pressable accessibilityRole="button" accessibilityLabel="Previous year"
            onPress={() => shiftYear(-1)} style={styles.navBtn} hitSlop={6}>
            <AppIcon name="play-back" size={14} color={COLORS.textSecondary} />
          </Pressable>
          <Pressable accessibilityRole="button" accessibilityLabel="Previous month"
            onPress={() => shiftMonth(-1)} style={styles.navBtn} hitSlop={6}>
            <AppIcon name="chevron-back" size={18} color={COLORS.textPrimary} />
          </Pressable>
          <AppText style={styles.navTitle}>
            {MONTH_NAMES[cursor.getMonth()]} {cursor.getFullYear()}
          </AppText>
          <Pressable accessibilityRole="button" accessibilityLabel="Next month"
            onPress={() => shiftMonth(1)} style={styles.navBtn} hitSlop={6}>
            <AppIcon name="chevron-forward" size={18} color={COLORS.textPrimary} />
          </Pressable>
          <Pressable accessibilityRole="button" accessibilityLabel="Next year"
            onPress={() => shiftYear(1)} style={styles.navBtn} hitSlop={6}>
            <AppIcon name="play-forward" size={14} color={COLORS.textSecondary} />
          </Pressable>
        </View>

        <View style={styles.weekRow}>
          {WEEKDAYS.map((day, index) => (
            <AppText key={`${day}-${index}`} style={styles.weekday}>{day}</AppText>
          ))}
        </View>

        <View style={styles.grid}>
          {days.map((date, index) => {
            if (!date) return <View key={`blank-${index}`} style={styles.dayCell} />;
            const dateStr = toDateString(date);
            const isSelected = dateStr === value;
            const isToday = dateStr === today;
            const disabled = isDisabled(date);
            return (
              <Pressable
                key={dateStr}
                accessibilityRole="button"
                accessibilityLabel={formatDateDisplay(dateStr)}
                accessibilityState={{ selected: isSelected, disabled }}
                onPress={() => pick(date)}
                disabled={disabled}
                style={({ pressed }) => [
                  styles.dayCell,
                  isSelected && styles.daySelected,
                  !isSelected && isToday && styles.dayToday,
                  pressed && !disabled && (isSelected ? styles.daySelectedPressed : styles.dayPressed),
                ]}
              >
                <AppText
                  style={[
                    styles.dayText,
                    isSelected && styles.dayTextSelected,
                    !isSelected && isToday && styles.dayTextToday,
                    disabled && styles.dayTextDisabled,
                  ]}
                >
                  {date.getDate()}
                </AppText>
              </Pressable>
            );
          })}
        </View>

        </View>
      </DialogCard>
    </View>
  );
};

const styles = themedStyles(() => ({
  container: { marginBottom: SPACING.lg },
  label: {
    ...TYPE.inputLabel,
    color: COLORS.textSecondary,
    marginBottom: SPACING.sm,
  },
  field: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: COLORS.inputBg,
    borderRadius: RADIUS.md,
    borderWidth: 1.5,
    borderColor: COLORS.inputBorder,
    paddingHorizontal: SPACING.lg,
    minHeight: 54,
  },
  fieldPressed: { borderColor: COLORS.accent, opacity: 0.9 },
  fieldError: { borderColor: COLORS.loss },
  icon: { marginRight: SPACING.md },
  fieldText: {
    ...TYPE.inputText,
    flex: 1,
    minWidth: 0,
    color: COLORS.textPrimary,
  },
  placeholder: { color: COLORS.placeholder },
  clearBtn: { padding: 2 },
  errorText: {
    ...TYPE.secondary,
    color: COLORS.loss,
    marginTop: SPACING.xs,
    marginLeft: SPACING.xs,
  },

  calendar: { marginTop: SPACING.lg },
  navRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    marginBottom: SPACING.md,
  },
  navBtn: {
    width: 32,
    height: 32,
    borderRadius: 16,
    backgroundColor: COLORS.surface,
    justifyContent: 'center',
    alignItems: 'center',
  },
  navTitle: {
    ...TYPE.cardTitle,
    flex: 1,
    textAlign: 'center',
    color: COLORS.textPrimary,
  },
  weekRow: { flexDirection: 'row', marginBottom: SPACING.xs },
  weekday: {
    ...TYPE.captionMedium,
    width: `${100 / 7}%`,
    textAlign: 'center',
    color: COLORS.textMuted,
  },
  grid: { flexDirection: 'row', flexWrap: 'wrap' },
  dayCell: {
    width: `${100 / 7}%`,
    minHeight: 40,
    paddingVertical: SPACING.xs,
    justifyContent: 'center',
    alignItems: 'center',
    borderRadius: RADIUS.sm,
  },
  daySelected: { backgroundColor: COLORS.buttonPrimary },
  daySelectedPressed: { backgroundColor: COLORS.buttonPrimaryPressed },
  dayToday: { borderWidth: 1, borderColor: COLORS.accent + '66' },
  dayPressed: { backgroundColor: COLORS.surface },
  dayText: { ...TYPE.secondaryMedium, color: COLORS.textPrimary },
  dayTextSelected: { color: COLORS.onAccent, fontWeight: '600' },
  dayTextToday: { color: COLORS.accent },
  dayTextDisabled: { color: COLORS.textMuted, opacity: 0.4 },
}));
