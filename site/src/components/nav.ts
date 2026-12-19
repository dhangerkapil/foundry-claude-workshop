// The ZT-style workshop navigation, shared by the desktop top bar (TopNav) and
// the mobile menu on pages without a sidebar (Header). Paths are base-relative.
export type NavLink = { label: string; path: string };
export type NavItem = NavLink | { label: string; items: NavLink[] };

export const NAV: NavItem[] = [
  { label: 'Plan', path: 'guide/' },
  {
    label: 'Learn',
    items: [
      { label: 'Pillars', path: 'pillars/' },
      { label: 'Hands-on labs', path: 'labs/' },
      { label: 'Delivery guide', path: 'guide/delivery-guide/' },
    ],
  },
  { label: 'Board', path: 'board/' },
  { label: 'Assess', path: 'assess/' },
  {
    label: 'FAQs',
    items: [
      { label: 'General', path: 'faq/general/' },
      { label: 'Facilitator', path: 'faq/facilitator/' },
    ],
  },
];

export const href = (path: string) => `${import.meta.env.BASE_URL.replace(/\/$/, '')}/${path}`;
