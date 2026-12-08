import type { NextConfig } from "next";

const trackflowApi = new URL(process.env.TRACKFLOW_API_ORIGIN ?? "http://127.0.0.1:8000").origin;

const config: NextConfig = {
  agentRules: false,
  devIndicators: false,
  skipTrailingSlashRedirect: true,
  async rewrites() {
    const backofficePages = ["/backoffice", "/backoffice/incidents", "/backoffice/suppliers"];
    const backendPaths = [
      "/auth/:path*",
      "/users/:path*",
      "/profiles/:path*",
      "/suppliers/:path*",
      "/api/incidents/:path*",
      "/backoffice/:path*",
    ];
    return [
      ...backofficePages.map((source) => ({ source, destination: `${trackflowApi}${source}/` })),
      ...backendPaths.map((source) => ({ source, destination: `${trackflowApi}${source}` })),
    ];
  },
};

export default config;
