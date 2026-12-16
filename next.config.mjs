const apiOrigin = process.env.TAOFORGE_API_ORIGIN ?? 'http://127.0.0.1:8010'

export default {
  devIndicators: false,
  async rewrites() {
    return [{ source: '/api/:path*', destination: apiOrigin + '/api/:path*' }]
  },
}
