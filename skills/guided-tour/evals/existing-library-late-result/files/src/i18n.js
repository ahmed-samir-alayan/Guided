import en from './en.json' with { type: 'json' };
export const t = (key) => key.split('.').reduce((o, k) => o?.[k], en) ?? key;
