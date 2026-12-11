import type { NextConfig } from "next";

const speechHeaders = [
  { key: "Cross-Origin-Opener-Policy", value: "same-origin" },
  { key: "Cross-Origin-Embedder-Policy", value: "require-corp" },
  { key: "Cross-Origin-Resource-Policy", value: "same-origin" },
];

const config: NextConfig = {
  poweredByHeader: false,
  agentRules: false,
  experimental: {
    agentUpgrade: false,
    optimizePackageImports: ["lucide-react"],
  },
  async headers() {
    return ["/", "/speech/:path*"].map((source) => ({ source, headers: speechHeaders }));
  },
};

export default config;
