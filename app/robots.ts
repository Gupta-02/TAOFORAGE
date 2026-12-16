import type {MetadataRoute} from 'next'
export default function robots():MetadataRoute.Robots{return {rules:{userAgent:'*',allow:'/'},sitemap:'https://tao-forge-alpha.vercel.app/sitemap.xml'}}
