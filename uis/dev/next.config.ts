import type { NextConfig } from "next";

const config: NextConfig = {
  skipTrailingSlashRedirect: true,
  async rewrites() {
    return {
      beforeFiles: ["api", "auth", "profiles", "users", "suppliers"].map(prefix => ({
        source: "/" + prefix + "/:path*",
        destination: process.env.API_URL + "/" + prefix + "/:path*",
      })),
    };
  },
};
export default config;
