'use client';
import { useState, useEffect } from 'react';
import { Card } from '@/components/ui/Card';
import { useAuth } from '@/hooks/useAuth';
import { api } from '@/lib/api';
export default function SettingsPage() {
  const { user } = useAuth();
  const [status, setStatus] = useState<Record<string, string | number | boolean>>({});
  const [space, setSpace] = useState('');
  const [message, setMessage] = useState('');
  useEffect(() => {
    api
      .health()
      .then(setStatus)
      .catch(() => setStatus({ status: 'Unavailable' }));
  }, []);
  return (
    <div className="space-y-5 max-w-2xl">
      <Card title={user?.full_name} subtitle={user?.email}>
        <p className="capitalize text-sm">{user?.role}</p>
      </Card>
      <Card
        title="New workspace"
        subtitle="Select a workspace during upload and filter by it in the research assistant."
      >
        <form
          className="flex gap-2 text-sm"
          onSubmit={async (e) => {
            e.preventDefault();
            try {
              await api.workspaces.create({ name: space, description: '' });
              setMessage('Workspace created.');
              setSpace('');
            } catch {
              setMessage('Unable to create workspace.');
            }
          }}
        >
          <input
            className="border p-2 rounded flex-1"
            value={space}
            onChange={(e) => setSpace(e.target.value)}
            required
            placeholder="Workspace name"
          />
          <button className="bg-blue-700 text-white rounded px-4">Create</button>
        </form>
        {message}
      </Card>
      <Card
        title="System status"
        subtitle="Uploads and conversations are stored on the server. Use public or non-sensitive research material."
      >
        {Object.entries(status).map(([name, value]) => (
          <div key={name} className="flex justify-between gap-3 border-b text-xs py-3">
            <span className="capitalize">{name.replaceAll('_', ' ')}</span>
            <b>{String(value)}</b>
          </div>
        ))}
      </Card>
    </div>
  );
}
