/**
 * Zero-Loss Serverless Inquiry Pattern (Anonymized Architecture Sample)
 * ---------------------------------------------------------------------
 * Pattern extracted from a production bilingual B2B frontend (React + TypeScript).
 * Design Goal:
 *   Eliminate lead loss in cross-border network environments without paying for
 *   dedicated backend servers:
 *     1. Primary path: Submit structured JSON payload via serverless Form API.
 *     2. Automatic graceful fallback: On network timeout, firewall interference,
 *        or quota exhaustion, seamlessly present a formatted inquiry summary with
 *        1-click mailto:, WhatsApp wa.me deep-link, and clipboard copy fallback.
 */

import { useMemo, useState, type FormEvent } from 'react';

export interface InquiryPayload {
  name: string;
  contact: string;
  category: string;
  details: string;
}

const DEMO_CONFIG = {
  siteUrl: 'https://demo-trade-brand.example',
  contactEmail: 'sales@demo-trade-brand.example',
  whatsappUrl: 'https://wa.me/8613800000000',
  apiEndpoint: 'https://api.web3forms.com/submit',
  accessKey: '', // Populated via environment variable in production
} as const;

export function buildStructuredSummary(payload: InquiryPayload): string {
  return [
    'B2B Sourcing Inquiry Summary',
    '------------------------------',
    `Name: ${payload.name.trim()}`,
    `Contact: ${payload.contact.trim()}`,
    `Category: ${payload.category}`,
    'Details:',
    payload.details.trim(),
    '------------------------------',
    `Source: ${DEMO_CONFIG.siteUrl}`,
  ].join('\n');
}

export function useZeroLossInquiry(payload: InquiryPayload) {
  const [status, setStatus] = useState<'idle' | 'submitting' | 'api_sent' | 'fallback'>('idle');

  const summary = useMemo(() => buildStructuredSummary(payload), [payload]);

  const fallbackChannels = useMemo(
    () => ({
      mailtoHref: `mailto:${DEMO_CONFIG.contactEmail}?subject=${encodeURIComponent(
        `[Inquiry] ${payload.category} - ${payload.name}`
      )}&body=${encodeURIComponent(summary)}`,
      whatsappHref: `${DEMO_CONFIG.whatsappUrl}?text=${encodeURIComponent(summary)}`,
    }),
    [payload.category, payload.name, summary]
  );

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    if (!DEMO_CONFIG.accessKey) {
      setStatus('fallback');
      return;
    }

    setStatus('submitting');
    try {
      const res = await fetch(DEMO_CONFIG.apiEndpoint, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
        body: JSON.stringify({ access_key: DEMO_CONFIG.accessKey, ...payload }),
      });
      const json = (await res.json()) as { success?: boolean };
      setStatus(res.ok && json.success ? 'api_sent' : 'fallback');
    } catch {
      // Seamless degradation — zero lead loss even under cross-border network drops
      setStatus('fallback');
    }
  };

  return { status, summary, fallbackChannels, submit };
}
