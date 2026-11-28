import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Site estático (pasta out/) para publicar no Render. Ver docs/deploy-render.md.
  output: "export",
  trailingSlash: true,
  images: { unoptimized: true },
  reactCompiler: true,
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
