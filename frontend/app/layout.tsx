import type { Metadata } from 'next'
import './globals.css'

export const metadata: Metadata = {
  title: 'AI Browser Agent',
  description: 'MVP web app for browser automation with Playwright and FastAPI.',
}

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  )
}
