/**
 * Type-Safe 5-Language i18n + Arabic RTL Architecture Pattern (Anonymized Sample)
 * -------------------------------------------------------------------------------
 * Extracted from a production cross-border B2B storefront targeting 5 high-growth
 * international markets: English (EN), Chinese (ZH), Arabic (AR with automatic RTL),
 * Spanish (ES), and Russian (RU).
 *
 * Key Engineering Patterns Demonstrated:
 *   1. Compile-time exhaustiveness via TypeScript `Record<Language, LocaleBundle>`
 *      so missing keys in any language fail CI builds immediately (`tsc -b`).
 *   2. Marketing deep-link routing (`?lang=ar|es|ru|zh|en`) enabling outbound cold
 *      emails to land each overseas buyer directly on their native-language portal.
 *   3. Automatic bi-directional layout switching (`document.documentElement.dir = 'rtl'`)
 *      for Arabic markets paired with safe localStorage persistence.
 */

import { useEffect, useState } from 'react';

export type SupportedLanguage = 'en' | 'zh' | 'ar' | 'es' | 'ru';

export const SUPPORTED_LANGUAGES: readonly SupportedLanguage[] = [
  'en',
  'zh',
  'ar',
  'es',
  'ru',
] as const;

export interface LocaleBundle {
  pageTitle: string;
  ctaLabel: string;
  rtl?: boolean;
}

export const DEMO_LOCALES: Record<SupportedLanguage, LocaleBundle> = {
  en: { pageTitle: 'Global Sourcing Portal', ctaLabel: 'Start Inquiry' },
  zh: { pageTitle: '跨境供应链合作门户', ctaLabel: '开启合作' },
  ar: { pageTitle: 'بوابة التوريد المباشر', ctaLabel: 'ابدأ التعاون', rtl: true },
  es: { pageTitle: 'Portal de Compras Globales', ctaLabel: 'Iniciar Consulta' },
  ru: { pageTitle: 'Портал прямых закупок', ctaLabel: 'Начать диалог' },
};

const STORAGE_KEY = 'demo-portal-lang';

function isSupported(val: string | null): val is SupportedLanguage {
  return val !== null && (SUPPORTED_LANGUAGES as readonly string[]).includes(val);
}

export function resolveInitialLocale(): SupportedLanguage {
  if (typeof window === 'undefined') return 'en';

  // 1. Highest priority: explicit marketing deep-link parameter (?lang=ar)
  const queryLang = new URLSearchParams(window.location.search).get('lang')?.toLowerCase() ?? null;
  if (isSupported(queryLang)) return queryLang;

  // 2. Returning visitor preference
  try {
    const saved = window.localStorage.getItem(STORAGE_KEY);
    if (isSupported(saved)) return saved;
  } catch {
    // Ignore restricted private-mode storage
  }

  // 3. Browser language heuristic fallback
  const nav = navigator.language?.toLowerCase() ?? '';
  if (nav.startsWith('zh')) return 'zh';
  if (nav.startsWith('ar')) return 'ar';
  if (nav.startsWith('es')) return 'es';
  if (nav.startsWith('ru')) return 'ru';
  return 'en';
}

export function useGlobalLocale() {
  const [lang, setLang] = useState<SupportedLanguage>(resolveInitialLocale);
  const bundle = DEMO_LOCALES[lang];

  useEffect(() => {
    document.documentElement.lang = lang === 'zh' ? 'zh-CN' : lang;
    document.documentElement.dir = lang === 'ar' ? 'rtl' : 'ltr';
    document.title = bundle.pageTitle;
    try {
      window.localStorage.setItem(STORAGE_KEY, lang);
    } catch {
      // Ignore restricted private-mode storage
    }
  }, [lang, bundle.pageTitle]);

  return { lang, setLang, bundle };
}
