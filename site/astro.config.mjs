// @ts-check
import { defineConfig } from 'astro/config';
import starlight from '@astrojs/starlight';

// SITE_AUDIENCE=customer (default) builds the public edition for GitHub Pages.
// SITE_AUDIENCE=facilitator builds the facilitator edition (dist-facilitator/). It is
// never deployed to Pages; CI uploads it as a workflow artifact (see .github/workflows/site.yml). Its
// source is public, so it holds nothing confidential.
const audience = process.env.SITE_AUDIENCE === 'facilitator' ? 'facilitator' : 'customer';

const sidebar = [
  {
    label: 'Plan',
    items: [
      { label: 'Workshop guide', slug: 'guide' },
      { label: 'Delivery guide', slug: 'guide/delivery-guide' },
      { label: 'Workshop diagrams', slug: 'diagrams' },
      { label: 'Optional: payment release exercise', slug: 'challenge' },
    ],
  },
  {
    label: 'Learn',
    items: [
      { label: 'Pillars', items: [{ autogenerate: { directory: 'pillars' } }] },
      { label: 'Hands-on labs', slug: 'labs' },
      { label: 'Task catalog', slug: 'tasks' },
    ],
  },
  { label: 'Board', items: [{ label: 'Workshop board', slug: 'board' }, { label: 'Roadmap report', slug: 'report' }] },
  { label: 'Assess', slug: 'assess' },
  { label: "What's new", slug: 'whats-new' },
  {
    label: 'FAQs',
    items: [
      { label: 'General', slug: 'faq/general' },
      { label: 'Facilitator', slug: 'faq/facilitator' },
    ],
  },
];
if (audience === 'facilitator') {
  sidebar.push({ label: 'Facilitator edition', items: [{ autogenerate: { directory: 'facilitator' } }] });
}

export default defineConfig({
  site: process.env.SITE_URL ?? 'https://dhangerkapil.github.io',
  base: process.env.SITE_BASE ?? '/foundry-claude-workshop',
  trailingSlash: 'always',
  integrations: [
    starlight({
      title: 'Claude on Microsoft Foundry Workshop',
      description:
        'Hands-on labs for financial services teams building with Anthropic Claude on Microsoft Foundry, on synthetic data.',
      // The mark is decorative: the visible site title next to it names the home link.
      logo: { src: './src/assets/logo.svg', alt: '' },
      favicon: '/favicon.svg',
      customCss: ['./src/styles/theme.css'],
      components: {
        Header: './src/components/Header.astro',
        SocialIcons: './src/components/TopNav.astro',
        MarkdownContent: './src/components/MarkdownContent.astro',
      },
      sidebar,
      pagination: true,
      // No telemetry and no third-party scripts: Pagefind search runs locally.
    }),
  ],
});
