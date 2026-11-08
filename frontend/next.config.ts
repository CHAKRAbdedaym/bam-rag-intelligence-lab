import type { NextConfig } from 'next';
import path from 'node:path';
const config: NextConfig = {
  devIndicators: false,
  experimental: { proxyTimeout: 180000 },
  webpack(config) {
    config.resolve.alias = {
      ...config.resolve.alias,
      'pdfjs-dist$': path.resolve(process.cwd(), 'node_modules/pdfjs-dist/build/pdf.min.mjs'),
    };
    return config;
  },
  typescript: {
    tsconfigPath: process.env.NODE_ENV === 'development' ? 'tsconfig.json' : 'tsconfig.build.json',
  },
  distDir: process.env.NODE_ENV === 'development' ? '.next-dev' : '.next',
  async rewrites() {
    return [
      {
        source: '/api/:path*',
        destination: (process.env.API_INTERNAL_URL || 'http://127.0.0.1:8000') + '/api/:path*',
      },
    ];
  },
};
export default config;
