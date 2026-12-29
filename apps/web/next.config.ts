import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  output: "export",
  trailingSlash: true,
  basePath: "/testpro",
  poweredByHeader: false,
  reactStrictMode: true,
};

export default nextConfig;
