import AsyncStorage from '@react-native-async-storage/async-storage';
import { Platform } from 'react-native';
import { create } from 'zustand';

const KEY = 'text_size_preference';

export const useTextSizeStore = create((set) => ({
  preference: 'system',

  load: async () => {
    if (Platform.OS !== 'android') return;
    const saved = await AsyncStorage.getItem(KEY).catch(() => null);
    set({ preference: saved === 'compact' ? 'compact' : 'system' });
  },

  setPreference: (preference) => {
    set({ preference });
    AsyncStorage.setItem(KEY, preference).catch(() => {});
  },
}));
