import './globals.css'
import type { ReactNode } from 'react'

export const metadata = {
  title: 'Clinical Summary System',
  description: 'Upload and summarize clinical documents with AI',
}

export default function RootLayout({
  children,
}: {
  children: ReactNode
}) {
  return (
    <html lang="en">
      <body className="bg-slate-50">{children}</body>
    </html>
  )
}
