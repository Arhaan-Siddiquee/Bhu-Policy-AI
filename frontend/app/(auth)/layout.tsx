import { Brand } from '@/components/layout/Brand';

export default function AuthLayout({ children }: { children: React.ReactNode }) {
  return (
    <main className="portal access flex min-h-screen flex-col items-center justify-center gap-8 px-4 py-10">
      <Brand />
      <div className="w-full max-w-md">{children}</div>
    </main>
  );
}
