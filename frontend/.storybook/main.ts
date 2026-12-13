import type { StorybookConfig } from '@storybook/nextjs-vite';
import tailwindcss from '@tailwindcss/postcss';
import { loadEnv } from 'vite';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const storybookDirectory = path.dirname(fileURLToPath(import.meta.url));
const repositoryRoot = path.resolve(storybookDirectory, '../');
const rootEnv = loadEnv('development', repositoryRoot, '..');

const config: StorybookConfig = {
  "stories": [
    "../stories/**/*.stories.@(js|jsx|mjs|ts|tsx)"
  ],
  "addons": [
    "@chromatic-com/storybook",
    "@storybook/addon-vitest",
    "@storybook/addon-a11y",
    "@storybook/addon-docs",
    "@storybook/addon-onboarding"
  ],
  "framework": "@storybook/nextjs-vite",
  viteFinal: async (config) => {
    config.css ??= {};
    (config.css as any).postcss = {
      plugins: [tailwindcss()],
    };
    config.define = {
      ...config.define,
      'process.env.TURNSTILE_SITE_KEY': JSON.stringify(
        rootEnv.TURNSTILE_SITE_KEY ?? process.env.TURNSTILE_SITE_KEY ?? '',
      ),
    };
    return config;
  },
  "staticDirs": [
    "../public"
  ]
};
export default config;
