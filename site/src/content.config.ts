import { defineCollection } from 'astro:content';
import { z } from 'astro/zod';
import { glob } from 'astro/loaders';
import { docsSchema } from '@astrojs/starlight/schema';

// The customer edition (public) excludes every page under facilitator/.
// tests/node/audience.test.mjs enforces that every page whose frontmatter says
// `audience: facilitator` lives under facilitator/ (and nothing else does), so
// the folder rule and the frontmatter rule cannot drift apart.
const facilitator = process.env.SITE_AUDIENCE === 'facilitator';
const pattern = facilitator ? ['**/[^_]*.{md,mdx}'] : ['**/[^_]*.{md,mdx}', '!facilitator/**'];

export const collections = {
  docs: defineCollection({
    loader: glob({ pattern, base: './src/content/docs' }),
    schema: docsSchema({
      extend: z.object({
        audience: z.enum(['customer', 'facilitator']).default('customer'),
      }),
    }),
  }),
};
