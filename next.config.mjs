// The browser talks to the hosted API through this rewrite.  Localhost is
// intentionally only a development default; a production build must be
// configured with NEXT_PUBLIC_API_BASE_URL (or TAOFORGE_API_ORIGIN).
const apiOrigin = process.env.NEXT_PUBLIC_API_BASE_URL ?? process.env.TAOFORGE_API_ORIGIN ??
  (process.env.NODE_ENV === 'production' ? 'https://taoforge-api-not-configured.invalid' : 'http://127.0.0.1:8010')

export default {
  devIndicators: false,
  async rewrites() {
    return [{ source: '/api/:path*', destination: apiOrigin + '/api/:path*' }]
  },
}
