import { useWindowDimensions } from 'react-native';
import { useTextSizeStore } from '../store/textSizeStore';

// Layout breakpoints and text use the same scaling preference.
export function useAppWindowDimensions() {
  const dimensions = useWindowDimensions();
  const compact = useTextSizeStore((state) => state.preference === 'compact');
  return compact ? { ...dimensions, fontScale: 1 } : dimensions;
}
