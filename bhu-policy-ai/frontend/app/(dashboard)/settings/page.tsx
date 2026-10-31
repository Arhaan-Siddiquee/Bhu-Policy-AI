'use client';

import React from 'react';
import { Card } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';
import { Button } from '@/components/ui/Button';
import { useAuth } from '@/hooks/useAuth';

export default function SettingsPage() {
  const { user } = useAuth();

  return (
    <div className="max-w-2xl space-y-6">
      <div className="border-b border-slate-200 pb-5">
        <h2 className="text-xl font-bold text-slate-900 tracking-tight">Account & Platform Settings</h2>
        <p className="mt-1 text-xs text-slate-500">
          Manage researcher profile credentials and local environment configuration.
        </p>
      </div>

      <Card title="Researcher Profile">
        <div className="space-y-4">
          <Input
            label="Full Name"
            defaultValue={user?.full_name || ''}
            readOnly
            className="bg-slate-50"
          />
          <Input
            label="Official Email Address"
            defaultValue={user?.email || ''}
            readOnly
            className="bg-slate-50"
          />
          <Input
            label="Platform Role"
            defaultValue={user?.role?.toUpperCase() || 'RESEARCHER'}
            readOnly
            className="bg-slate-50"
          />
        </div>
      </Card>

      <Card title="Local Runtime Settings">
        <div className="space-y-4">
          <Input
            label="Ollama API Endpoint"
            defaultValue="http://localhost:11434"
            readOnly
            className="bg-slate-50 font-mono text-xs"
          />
          <Input
            label="Local Language Model"
            defaultValue="qwen3:4b (Optimized for NVIDIA RTX 4050 6GB VRAM)"
            readOnly
            className="bg-slate-50 font-mono text-xs"
          />
          <Input
            label="Dense Vector Model"
            defaultValue="nomic-embed-text (768 Dimensions)"
            readOnly
            className="bg-slate-50 font-mono text-xs"
          />
        </div>
      </Card>
    </div>
  );
}
