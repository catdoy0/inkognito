import type { NextConfig } from "next";
import { loadEnvConfig } from "@next/env";
import { statSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const frontendDirectory = path.dirname(fileURLToPath(import.meta.url));

function findNearestEnvFile(startDirectory: string): string | null {
  let directory = startDirectory;

  while (true) {
    const envPath = path.join(directory, ".env");

    try {
      if (statSync(envPath).isFile()) return envPath;
    } catch {
      // No .env here; keep walking up.
    }

    const parentDirectory = path.dirname(directory);
    if (parentDirectory === directory) return null;
    directory = parentDirectory;
  }
}

// Next initializes @next/env for `frontend/` before loading this config, so force
// a reload to read the nearest `.env` found walking up from `frontend/`.
const envPath = findNearestEnvFile(frontendDirectory);
if (envPath) {
  loadEnvConfig(
    path.dirname(envPath),
    process.env.NODE_ENV === "development",
    console,
    true,
  );
}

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
