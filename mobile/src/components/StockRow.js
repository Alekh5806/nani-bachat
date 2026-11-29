import React from 'react';
import { View, Pressable } from 'react-native';
import { ArrowRight2 } from 'iconsax-react-native';

import { AppText } from './AppText';
import { CompanyLogo } from './CompanyLogo';
import { stockReturnColor, stockStyles } from './StocksUI';
import { shortName } from '../utils/names';
import { money, percent, returnText, sharesLabel, tickerLabel } from '../utils/stockDisplay';
import { COLORS, SPACING, themedStyles } from '../theme/colors';

export const StockRow = ({ stock, onPress, stockTotal, allocation, separated }) => {
  const company = shortName(stock.name) || tickerLabel(stock.symbol);
  const currentValue = money(stock.current_value);
  const invested = money(stock.total_invested);
  const change = returnText(stock.profit_loss, stock.profit_loss_percentage);
  const metadata = allocation
    ? `${percent(stockTotal > 0 ? Number(stock.current_value) / stockTotal * 100 : null, 1)} of stock holdings`
    : `${tickerLabel(stock.symbol)} · ${sharesLabel(stock.total_quantity)}`;

  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={`${company}, ${metadata}, ${currentValue} current value, ${change} unrealized return, ${invested} invested${stock.price_is_estimate ? ', estimated price' : ''}`}
      accessibilityHint="Opens holding details"
      onPress={onPress}
      style={({ pressed, focused }) => [
        styles.row, separated && styles.separated,
        pressed && styles.pressed, focused && styles.focused,
      ]}
    >
      <CompanyLogo symbol={stock.symbol} name={stock.name} size={36} style={styles.logo} />
      <View style={styles.body}>
        <View style={styles.valueLine}>
          <AppText variant="rowTitle" style={styles.name}>{company}</AppText>
          <AppText variant="listAmount" style={[styles.amount, styles.figure]}>{currentValue}</AppText>
        </View>
        <View style={styles.valueLine}>
          <AppText variant="caption" style={styles.meta}>{metadata}</AppText>
          <AppText variant="smallValue" style={[styles.figure, { color: stockReturnColor(stock.profit_loss) }]}>{change}</AppText>
        </View>
        <View style={stockStyles.line}>
          <AppText variant="caption" style={styles.meta}>Invested {invested}</AppText>
          {stock.price_is_estimate && <AppText variant="caption" style={[styles.meta, stockStyles.trailing]}>Estimated</AppText>}
        </View>
      </View>
      <ArrowRight2 size={15} color={COLORS.textSecondary} />
    </Pressable>
  );
};

const styles = themedStyles(() => ({
  row: {
    flexDirection: 'row', alignItems: 'center', minHeight: 72,
    paddingHorizontal: SPACING.md, paddingVertical: SPACING.md, gap: SPACING.sm,
  },
  separated: { borderTopWidth: 1, borderTopColor: COLORS.divider },
  body: { flex: 1, minWidth: 0, gap: 2 },
  logo: { backgroundColor: COLORS.logoBg, flexShrink: 0 },
  // A full figure keeps its width. If both pieces do not fit, put the figure on the next line.
  valueLine: { flexDirection: 'row', flexWrap: 'wrap', alignItems: 'baseline', columnGap: SPACING.sm, rowGap: SPACING.xs },
  name: { color: COLORS.textPrimary, minWidth: 0, maxWidth: '100%', flexShrink: 1 },
  meta: { color: COLORS.textSecondary, minWidth: 0, maxWidth: '100%', flexShrink: 1, fontVariant: ['tabular-nums'] },
  figure: { marginLeft: 'auto', maxWidth: '100%', flexShrink: 0, textAlign: 'right' },
  amount: { color: COLORS.textPrimary },
  pressed: { backgroundColor: COLORS.surface },
  focused: { borderColor: COLORS.accent, borderWidth: 1 },
}));
