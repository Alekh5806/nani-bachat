/**
 * SummaryCard
 * Top card of a screen: a small label, one big value, an optional round
 * action button, a dashed line and a few label/value rows.
 *
 *   <SummaryCard label="Holdings (10)" value="₹1,12,871"
 *     action={{ icon: <Refresh2 />, onPress, loading, label: 'Refresh' }}
 *     rows={[{ label: 'Invested', value: '₹1,10,892.39', color }]} note="Optional footnote" />
 */
import React from 'react';
import { View, Pressable, ActivityIndicator } from 'react-native';
import Svg, { Line } from 'react-native-svg';
import { AmountText } from './AmountText';
import { GlassCard } from './GlassCard';
import { COLORS, SPACING, themedStyles, TYPE } from '../theme/colors';
import { AppText } from './AppText';

export const SummaryCard = ({ label, value, valueColor, action, rows = [], note, style }) => (
  <GlassCard style={[styles.card, style]}>
    <AppText style={styles.label}>{label}</AppText>
    <View style={styles.top}>
      <AmountText style={[styles.big, valueColor && { color: valueColor }]}>{value}</AmountText>
      {action && (
        <Pressable
          onPress={action.onPress}
          disabled={action.loading}
          accessibilityLabel={action.label}
          style={({ pressed }) => [styles.round, pressed && styles.pressed]}
        >
          {action.loading ? <ActivityIndicator size="small" color={COLORS.textSecondary} /> : action.icon}
        </Pressable>
      )}
    </View>
    {rows.length > 0 && (
      <>
        <View style={styles.divider} pointerEvents="none" accessible={false}>
          <Svg width="100%" height={1}>
            <Line x1={0} x2="100%" y1={0.5} y2={0.5} stroke={COLORS.textPrimary} strokeOpacity={0.2} strokeDasharray="2 2" />
          </Svg>
        </View>
        {rows.map((row) => (
          <View key={row.label} style={styles.row}>
            <AppText style={styles.rowLabel}>{row.label}</AppText>
            <AppText style={[styles.rowValue, row.color && { color: row.color }]}>{row.value}</AppText>
          </View>
        ))}
      </>
    )}
    {!!note && <AppText style={styles.note}>{note}</AppText>}
  </GlassCard>
);

const styles = themedStyles(() => ({
  card: { marginBottom: SPACING.md },
  label: { ...TYPE.secondary, color: COLORS.textSecondary },
  top: { flexDirection: 'row', flexWrap: 'wrap', alignItems: 'center', justifyContent: 'space-between', gap: SPACING.sm, marginTop: SPACING.xs },
  big: { ...TYPE.portfolioValue, color: COLORS.textPrimary, maxWidth: '100%' },
  round: {
    width: 40,
    height: 40,
    borderRadius: 20,
    borderWidth: 1,
    borderColor: COLORS.border,
    alignItems: 'center',
    justifyContent: 'center',
  },
  pressed: { opacity: 0.7 },
  divider: { height: 1, marginVertical: SPACING.lg },
  row: { flexDirection: 'row', flexWrap: 'wrap', alignItems: 'baseline', columnGap: SPACING.sm, rowGap: SPACING.xs, paddingVertical: 6 },
  note: { ...TYPE.caption, color: COLORS.textMuted, marginTop: SPACING.sm },
  rowLabel: { ...TYPE.secondary, color: COLORS.textSecondary, flexBasis: 100, flexGrow: 1, flexShrink: 1 },
  rowValue: { ...TYPE.smallValue, color: COLORS.textPrimary, marginLeft: 'auto', maxWidth: '100%', textAlign: 'right' },
}));
