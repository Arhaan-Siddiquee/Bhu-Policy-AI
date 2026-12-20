'use client';

import React, { useState } from 'react';
import Link from 'next/link';
import { Card } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';
import { Button } from '@/components/ui/Button';
import { useAuth } from '@/hooks/useAuth';
import { ShieldAlert } from 'lucide-react';

export default function RegisterPage() {
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const { register } = useAuth();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);

    try {
      await register({ full_name: fullName, email, password });
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Registration failed.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <Card className="border-slate-300 shadow-md">
      <div className="mb-6 text-center">
        <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-lg bg-blue-700 text-white font-bold text-lg mb-3">
          BP
        </div>
        <h2 className="text-xl font-bold text-slate-900">Create Researcher Account</h2>
        <p className="mt-1 text-xs text-slate-500">
          Independent Major Project on Evidence-Driven Land Policy Intelligence
        </p>
      </div>

      <form onSubmit={handleSubmit} className="space-y-4">
        {error && (
          <div className="flex items-center gap-2 rounded bg-rose-50 p-3 text-xs text-rose-700 border border-rose-200">
            <ShieldAlert className="h-4 w-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <Input
          label="Full Name"
          type="text"
          required
          placeholder="Dr. Rajesh Sharma"
          value={fullName}
          onChange={(e) => setFullName(e.target.value)}
        />

        <Input
          label="Official Email"
          type="email"
          required
          placeholder="researcher@academic.ac.in"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
        />

        <Input
          label="Password (min 8 characters)"
          type="password"
          minLength={8}
          autoComplete="new-password"
          required
          placeholder="••••••••"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
        />

        <Button type="submit" className="w-full" loading={loading}>
          Create Account & Start Research
        </Button>
      </form>

      <div className="mt-6 border-t border-slate-100 pt-4 text-center text-xs text-slate-500">
        Already registered?{' '}
        <Link href="/login" className="font-semibold text-blue-700 hover:underline">
          Sign in
        </Link>
      </div>
    </Card>
  );
}
