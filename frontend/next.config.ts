import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  output: "export",
  trailingSlash: true,
  images: {
    unoptimized: true,
  },
  allowedDevOrigins: ["10.100.143.56", "localhost", "127.0.0.1"],
};

export default nextConfig;
