import type { NextConfig } from "next";
import { loadEnvConfig } from "@next/env";
import path from "node:path";
import { fileURLToPath } from "node:url";

const frontendDirectory = path.dirname(fileURLToPath(import.meta.url));
const repositoryRoot = path.resolve(frontendDirectory, "..");

// Next initializes @next/env for `frontend/` before loading this config, so force
// a reload to read the shared `.env` from the repository root.
loadEnvConfig(repositoryRoot, undefined, console, true);

const nextConfig: NextConfig = {
  /* config options here */
  // devIndicators: false,
  // Google OAuth's client ID is public and is needed by client-side auth components.
  env: {
    GOOGLE_CLIENT_ID: process.env.GOOGLE_CLIENT_ID ?? "",
    TURNSTILE_SITE_KEY: process.env.TURNSTILE_SITE_KEY ?? "",
  },
  experimental: {
    agentFeedback: true,
  },
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
