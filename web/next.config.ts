import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  experimental: {
    // Las Server Actions aceptan 1 MB por defecto; las fotos de perfil pueden pesar hasta 2 MB.
    serverActions: { bodySizeLimit: "3mb" },
  },
};

export default nextConfig;
