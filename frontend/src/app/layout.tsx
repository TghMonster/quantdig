import type { Metadata } from 'next';

export const metadata: Metadata = {
  title: 'QuantDig — AI Research Assistant for Quantitative Trading',
  description:
    'Open-source AI research engine for quantitative finance papers. Search, summarize, and extract trading strategies.',
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body style={{ margin: 0, padding: 0 }}>{children}</body>
    </html>
  );
}