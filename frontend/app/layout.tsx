import type { Metadata } from 'next';
import 'leaflet/dist/leaflet.css';
import './globals.css';
import './portal.css';
import { AuthProvider } from '@/hooks/useAuth';

export const metadata: Metadata = {
  icons: { icon: '/bhu.svg' },
  title: 'BhuPolicy AI — Evidence-Driven Land Governance Intelligence',
  description: 'AI Research, Document Intelligence, Data Analytics and GIS Platform for Land Governance',
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="min-h-screen antialiased">
        <AuthProvider>{children}</AuthProvider>
      </body>
    </html>
  );
}
