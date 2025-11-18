import { ApiProvider } from '@/api/provider';
import { AuthProvider } from '@/auth/AuthContext';
import { Navigation } from '@/components/Navigation';
import './globals.css';

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body>
        <ApiProvider>
          <AuthProvider>
            <Navigation />
            {children}
          </AuthProvider>
        </ApiProvider>
      </body>
    </html>
  );
}

