import React, { forwardRef } from 'react';
import { StyleSheet, Text, TextInput } from 'react-native';
import { TYPE } from '../theme/colors';
import { applyFont } from '../theme/fonts';
import { useTextSizeStore } from '../store/textSizeStore';

const roles = StyleSheet.create(applyFont(TYPE));

export const AppText = forwardRef(function AppText({ variant, style, ...props }, ref) {
  const allowFontScaling = useTextSizeStore((state) => state.preference !== 'compact');
  return <Text ref={ref} allowFontScaling={allowFontScaling} style={variant ? [roles[variant], style] : style} {...props} />;
});

export const AppTextInput = forwardRef(function AppTextInput({ variant, style, ...props }, ref) {
  const allowFontScaling = useTextSizeStore((state) => state.preference !== 'compact');
  return <TextInput ref={ref} allowFontScaling={allowFontScaling} style={variant ? [roles[variant], style] : style} {...props} />;
});
