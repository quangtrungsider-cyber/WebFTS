import React, { createContext, useContext, useState, useEffect, ReactNode } from 'react';

type Theme = 'light' | 'dark';
/** Cỡ chữ phần nền tảng, tính theo % của 13 px; ánh xạ sang html[data-font-scale]. */
export type FontScale = '100' | '110' | '125' | '140';
export const FONT_SCALES: FontScale[] = ['100', '110', '125', '140'];

interface ThemeContextType {
  theme: Theme;
  setTheme: (theme: Theme) => void;
  toggleTheme: () => void;
  fontScale: FontScale;
  setFontScale: (scale: FontScale) => void;
}

const ThemeContext = createContext<ThemeContextType | undefined>(undefined);

const THEME_KEY = 'webfts.theme';
const FONT_KEY = 'webfts.fontScale';

const applyTheme = (theme: Theme) => document.documentElement.setAttribute('data-theme', theme);
const applyFontScale = (scale: FontScale) => {
  if (scale === '100') document.documentElement.removeAttribute('data-font-scale');
  else document.documentElement.setAttribute('data-font-scale', scale);
};

export const ThemeProvider: React.FC<{ children: ReactNode }> = ({ children }) => {
  const [theme, setThemeState] = useState<Theme>('dark'); // Default dark
  const [fontScale, setFontScaleState] = useState<FontScale>('100');

  useEffect(() => {
    const savedTheme = localStorage.getItem(THEME_KEY) as Theme;
    const initialTheme: Theme = savedTheme === 'light' || savedTheme === 'dark' ? savedTheme : 'dark';
    setThemeState(initialTheme);
    applyTheme(initialTheme);

    const savedScale = localStorage.getItem(FONT_KEY) as FontScale;
    const initialScale: FontScale = FONT_SCALES.includes(savedScale) ? savedScale : '100';
    setFontScaleState(initialScale);
    applyFontScale(initialScale);
  }, []);

  const setTheme = (newTheme: Theme) => {
    setThemeState(newTheme);
    localStorage.setItem(THEME_KEY, newTheme);
    applyTheme(newTheme);
  };

  const toggleTheme = () => {
    setTheme(theme === 'dark' ? 'light' : 'dark');
  };

  const setFontScale = (scale: FontScale) => {
    setFontScaleState(scale);
    localStorage.setItem(FONT_KEY, scale);
    applyFontScale(scale);
  };

  return (
    <ThemeContext.Provider value={{ theme, setTheme, toggleTheme, fontScale, setFontScale }}>
      {children}
    </ThemeContext.Provider>
  );
};

export const useTheme = (): ThemeContextType => {
  const context = useContext(ThemeContext);
  if (!context) {
    throw new Error('useTheme must be used within a ThemeProvider');
  }
  return context;
};
