'use client';

import React from 'react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  LineChart,
  Line,
} from 'recharts';

interface ResultChartProps {
  data: Array<{ name: string; value: number }>;
  type?: 'bar' | 'line';
  title?: string;
}

export const ResultChart: React.FC<ResultChartProps> = ({ data, type = 'bar', title }) => {
  if (!data || data.length === 0) return null;

  return (
    <div className="rounded-lg border border-slate-200 bg-white p-4 my-3 shadow-xs">
      {title && (
        <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-700 mb-3">{title}</h4>
      )}
      <div className="h-60 w-full">
        <ResponsiveContainer width="100%" height="100%">
          {type === 'line' ? (
            <LineChart data={data} margin={{ top: 10, right: 20, left: -10, bottom: 25 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#34433b" />
              <XAxis
                dataKey="name"
                tick={{ fontSize: 11, fill: '#bac9bf' }}
                angle={-25}
                textAnchor="end"
              />
              <YAxis tick={{ fontSize: 11, fill: '#bac9bf' }} />
              <Tooltip
                cursor={{ fill: '#ffffff08', stroke: '#516356' }}
                contentStyle={{
                  backgroundColor: '#15211b',
                  borderColor: '#415549',
                  borderRadius: '0.375rem',
                  fontSize: '12px',
                }}
              />
              <Line
                type="monotone"
                dataKey="value"
                stroke="#b5f88d"
                strokeWidth={2}
                dot={{ r: 4, fill: '#b5f88d' }}
              />
            </LineChart>
          ) : (
            <BarChart data={data} margin={{ top: 10, right: 20, left: -10, bottom: 25 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#34433b" />
              <XAxis
                dataKey="name"
                tick={{ fontSize: 11, fill: '#bac9bf' }}
                angle={-25}
                textAnchor="end"
              />
              <YAxis tick={{ fontSize: 11, fill: '#bac9bf' }} />
              <Tooltip
                cursor={{ fill: '#ffffff08', stroke: '#516356' }}
                contentStyle={{
                  backgroundColor: '#15211b',
                  borderColor: '#415549',
                  borderRadius: '0.375rem',
                  fontSize: '12px',
                }}
              />
              <Bar dataKey="value" fill="#91df94" radius={[4, 4, 0, 0]} />
            </BarChart>
          )}
        </ResponsiveContainer>
      </div>
    </div>
  );
};
