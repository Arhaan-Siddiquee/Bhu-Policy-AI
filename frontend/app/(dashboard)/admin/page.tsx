'use client';
import { useEffect, useState } from 'react';
import { useAuth } from '@/hooks/useAuth';
import { api } from '@/lib/api';
import { Card } from '@/components/ui/Card';

export default function AdminPage() {
  const { user } = useAuth();
  const [counts, setCounts] = useState<Record<string, number>>({});
  const [error, setError] = useState('');
  useEffect(() => {
    if (user?.role === 'admin')
      api
        .admin()
        .then(setCounts)
        .catch(() => setError('Unable to load counts.'));
  }, [user]);
  if (user?.role !== 'admin') return <p>Administrator access required.</p>;
  return (
    <Card title="Platform activity" subtitle="Counts across all accounts">
      {error}
      {Object.entries(counts).map(([name, n]) => (
        <p key={name} className="py-3 capitalize border-b">
          {name} · {n}
        </p>
      ))}
    </Card>
  );
}
