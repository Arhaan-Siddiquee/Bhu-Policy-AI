'use client';

import React, { useEffect, useState } from 'react';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Badge } from '@/components/ui/Badge';
import { Input } from '@/components/ui/Input';
import { Select } from '@/components/ui/Select';

import { ResultChart } from '@/components/charts/ResultChart';
import { api } from '@/lib/api';
import type { Region, GeoIndicator, PolicyScenario } from '@/types';
import { Sliders, AlertTriangle } from 'lucide-react';

export default function PolicySimulatorPage() {
  const [regions, setRegions] = useState<Region[]>([]);
  const [indicators, setIndicators] = useState<GeoIndicator[]>([]);
  const [savedScenarios, setSavedScenarios] = useState<PolicyScenario[]>([]);
  const [loading, setLoading] = useState(true);

  // Form State
  const [scenarioName, setScenarioName] = useState('SVAMITVA coverage target');
  const [selectedRegionId, setSelectedRegionId] = useState('');
  const [selectedIndicatorId, setSelectedIndicatorId] = useState('');
  const [baselineValue, setBaselineValue] = useState<number>(0);
  const [baselinePeriod, setBaselinePeriod] = useState('2026');
  const [formulaType, setFormulaType] = useState<
    'absolute_increase' | 'percentage_increase' | 'compound_growth'
  >('absolute_increase');
  const [annualIncrement, setAnnualIncrement] = useState<number>(5.0);
  const [numPeriods, setNumPeriods] = useState<number>(5);
  const [upperBound, setUpperBound] = useState<number>(100.0);

  const [activeScenario, setActiveScenario] = useState<PolicyScenario | null>(null);
  const [calculating, setCalculating] = useState(false);

  useEffect(() => {
    async function loadData() {
      try {
        const [regList, indList, scenList] = await Promise.all([
          api.geo.getRegions(),
          api.geo.getIndicators(),
          api.scenarios.list(),
        ]);
        setRegions(regList);
        setIndicators(indList);
        setSavedScenarios(scenList);

        if (regList.length > 0) setSelectedRegionId(regList[0].id);
        if (indList.length > 0) setSelectedIndicatorId(indList[0].id);
      } catch (err) {
        console.error(err);
      } finally {
        setLoading(false);
      }
    }
    loadData();
  }, []);

  const [comparison, setComparison] = useState<PolicyScenario | null>(null);
  const [observed, setObserved] = useState<number | null>(null);
  useEffect(() => {
    if (!selectedIndicatorId || !selectedRegionId) return;
    let cancelled = false;
    setObserved(null);
    api.geo
      .getObservations({
        indicator_id: selectedIndicatorId,
        area_id: selectedRegionId,
        period: baselinePeriod,
      })
      .then((rows) => {
        if (!cancelled && rows.length) {
          setObserved(rows[0].value);
          setBaselineValue(rows[0].value);
        }
      })
      .catch(() => {
        if (!cancelled) alert('Could not load observation');
      });
    return () => {
      cancelled = true;
    };
  }, [selectedIndicatorId, selectedRegionId, baselinePeriod]);

  const handleSimulate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedRegionId || !selectedIndicatorId) return;

    setCalculating(true);

    try {
      const res = await api.scenarios.create({
        name: scenarioName,
        indicator_id: selectedIndicatorId,
        area_id: selectedRegionId,
        baseline_value: Number(baselineValue),
        baseline_period: baselinePeriod,
        formula_type: formulaType,
        annual_increment: Number(annualIncrement),
        num_periods: Number(numPeriods),
        upper_bound: upperBound ? Number(upperBound) : undefined,
      });

      setActiveScenario(res);
      setComparison(null);
      setSavedScenarios((prev) => [res, ...prev]);
    } catch (err) {
      alert(err instanceof Error ? err.message : 'Failed to compute scenario simulation.');
    } finally {
      setCalculating(false);
    }
  };

  const chartData = activeScenario?.results
    ? [
        { name: `Base (${activeScenario.baseline_period})`, value: activeScenario.baseline_value },
        ...activeScenario.results.map((r) => ({
          name: `Year ${r.period} (${r.year})`,
          value: r.value,
        })),
      ]
    : [];

  if (loading) return <p>Loading observations…</p>;
  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="border-b border-slate-200 pb-5">
        <h2 className="text-xl font-bold text-slate-900 tracking-tight">Policy Scenario Simulator</h2>
        <p className="mt-1 text-xs text-slate-500">
          Hypothetical projection model for evaluating land modernization targets and intervention
          timelines.
        </p>
      </div>

      {/* Mandatory Regulatory Policy Disclaimer */}
      <div className="flex items-center gap-2 rounded border border-amber-300 bg-amber-50 p-3 text-xs text-amber-900">
        <AlertTriangle className="h-4 w-4 shrink-0 text-amber-700" />
        <span className="font-semibold">
          Disclaimer: Illustrative hypothetical scenario — not a validated prediction or official policy
          forecast.
        </span>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        {/* Scenario Parameters Form */}
        <Card title="Scenario Configuration" className="lg:col-span-1">
          <form onSubmit={handleSimulate} className="space-y-4">
            <Input
              label="Scenario Name"
              required
              value={scenarioName}
              onChange={(e) => setScenarioName(e.target.value)}
            />

            <Select
              label="Target Administrative Region"
              value={selectedRegionId}
              onChange={(e) => setSelectedRegionId(e.target.value)}
              options={regions.map((r) => ({ label: `${r.name} (${r.level})`, value: r.id }))}
            />

            <Select
              label="Indicator"
              value={selectedIndicatorId}
              onChange={(e) => setSelectedIndicatorId(e.target.value)}
              options={indicators.map((i) => ({ label: `${i.name} (${i.unit || '%'})`, value: i.id }))}
            />

            <div className="grid grid-cols-2 gap-3">
              <Input
                label="Baseline (%)"
                min="0"
                max="100"
                type="number"
                step="0.01"
                required
                value={baselineValue}
                onChange={(e) => setBaselineValue(Number(e.target.value))}
              />
              <Input
                label="Baseline Period"
                readOnly
                required
                value={baselinePeriod}
                onChange={(e) => setBaselinePeriod(e.target.value)}
              />
            </div>

            <Select
              label="Growth Formula Model"
              value={formulaType}
              onChange={(e) => setFormulaType(e.target.value as PolicyScenario['formula_type'])}
              options={[
                { label: 'Linear Absolute Increase (+N per year)', value: 'absolute_increase' },
                { label: 'Percentage Increase (+N% of base)', value: 'percentage_increase' },
                { label: 'Compound Growth Rate (CAGR)', value: 'compound_growth' },
              ]}
            />

            <div className="grid grid-cols-2 gap-3">
              <Input
                label="Annual Increment (N)"
                type="number"
                step="0.01"
                required
                value={annualIncrement}
                onChange={(e) => setAnnualIncrement(Number(e.target.value))}
              />
              <Input
                label="Periods (Years)"
                type="number"
                min="1"
                max="20"
                required
                value={numPeriods}
                onChange={(e) => setNumPeriods(Number(e.target.value))}
              />
            </div>

            <Input
              label="Upper bound (%)"
              min="0.01"
              max="100"
              required
              type="number"
              step="0.01"
              placeholder="e.g. 100 for percentage completion"
              value={upperBound}
              onChange={(e) => setUpperBound(Number(e.target.value))}
            />

            <p className="text-xs text-slate-600">
              PIB observation · {observed ?? 'Loading'}% of notified villages on 4 August 2026. Editing
              the baseline creates a hypothetical starting point.
            </p>
            <Button type="submit" disabled={observed === null} loading={calculating} className="w-full">
              Run Policy Simulation
            </Button>
          </form>
        </Card>

        {/* Results & Trajectory Charts */}
        <div className="space-y-6 lg:col-span-2">
          {activeScenario ? (
            <>
              <Card
                title={`Simulation Trajectory: ${activeScenario.name}`}
                subtitle={`Formula: ${activeScenario.formula_type.replace('_', ' ')} | Baseline: ${activeScenario.baseline_value} (${activeScenario.baseline_period})`}
              >
                <p className="text-sm font-semibold">
                  {activeScenario.area_name} · {activeScenario.indicator_name}
                </p>
                <div className="p-3 my-3 text-xs bg-blue-50 rounded">
                  <b>{activeScenario.formula}</b> · B = {activeScenario.baseline_value}% (observed{' '}
                  {activeScenario.observed}%), N = {activeScenario.annual_increment}, t = years. Values
                  stay between 0 and {activeScenario.upper_bound}%.
                </div>
                <Select
                  label="Compare with a saved scenario"
                  value={comparison?.id || ''}
                  options={[
                    { value: '', label: 'Choose another run' },
                    ...savedScenarios
                      .filter(
                        (x) =>
                          x.id !== activeScenario.id && x.indicator_id === activeScenario.indicator_id,
                      )
                      .map((x) => ({
                        value: x.id,
                        label:
                          x.area_name +
                          ' · ' +
                          x.name +
                          ' · ' +
                          x.annual_increment +
                          ' / ' +
                          x.formula_type,
                      })),
                  ]}
                  onChange={(e) =>
                    setComparison(savedScenarios.find((x) => x.id === e.target.value) || null)
                  }
                />
                {comparison && (
                  <div className="mt-4 space-y-2 text-xs">
                    <b>
                      {comparison.area_name} · {comparison.name}
                    </b>
                    <p>
                      {comparison.formula} · B = {comparison.baseline_value}%, N ={' '}
                      {comparison.annual_increment}, cap = {comparison.upper_bound}%
                    </p>
                    <table className="w-full text-left">
                      <thead>
                        <tr>
                          <th>Year</th>
                          <th>Active (%)</th>
                          <th>Comparison (%)</th>
                          <th>Gap (points)</th>
                        </tr>
                      </thead>
                      <tbody>
                        {activeScenario.results.slice(0, comparison.results.length).map((row, i) => (
                          <tr key={row.year} className="border-t">
                            <td>{row.year}</td>
                            <td>{row.value}</td>
                            <td>{comparison.results[i].value}</td>
                            <td>{(row.value - comparison.results[i].value).toFixed(2)}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
                {/* Comparison Chart */}
                <ResultChart
                  data={chartData}
                  type="line"
                  title="Projected share of notified villages (%)"
                />

                {/* Period-by-Period Table */}
                <div className="mt-4 overflow-x-auto rounded border border-slate-200">
                  <table className="w-full text-left text-xs">
                    <thead className="bg-slate-100 text-slate-700 font-semibold border-b">
                      <tr>
                        <th className="p-2.5">Period</th>
                        <th className="p-2.5">Projected Year</th>
                        <th className="p-2.5">Projected Value</th>
                        <th className="p-2.5">Absolute Gain</th>
                        <th className="p-2.5">% Growth</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100 font-mono text-[11px]">
                      {activeScenario.results?.map((res) => (
                        <tr key={res.period} className="hover:bg-slate-50">
                          <td className="p-2.5 font-bold">Year {res.period}</td>
                          <td className="p-2.5 text-slate-600">{res.year}</td>
                          <td className="p-2.5 font-extrabold text-blue-700">{res.value}</td>
                          <td className="p-2.5 text-emerald-700 font-semibold">
                            {res.absolute_change ?? 0}
                          </td>
                          <td className="p-2.5 text-slate-600">
                            {res.percentage_change === null ? 'n/a' : res.percentage_change + '%'}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </Card>
            </>
          ) : (
            <Card>
              <div className="py-16 text-center text-slate-400">
                <Sliders className="mx-auto h-10 w-10 text-slate-300 mb-2" />
                <p className="text-xs">
                  Configure baseline parameters on the left and click &ldquo;Run Policy
                  Simulation&rdquo;.
                </p>
              </div>
            </Card>
          )}

          {/* Saved Scenarios List */}
          {savedScenarios.length > 0 && (
            <Card title={`Saved Scenarios History (${savedScenarios.length})`}>
              <div className="space-y-2">
                {savedScenarios.map((scen) => (
                  <div
                    key={scen.id}
                    onClick={() => {
                      setActiveScenario(scen);
                      setComparison(null);
                    }}
                    className="flex cursor-pointer items-center justify-between rounded border border-slate-200 p-2.5 text-xs hover:bg-slate-50 transition-colors"
                  >
                    <div>
                      <p className="font-semibold text-slate-900">
                        {scen.area_name} · {scen.name}
                      </p>
                      <p className="text-[11px] text-slate-500">
                        Baseline: {scen.baseline_value} ({scen.baseline_period}) •{' '}
                        {scen.annual_increment}/yr
                      </p>
                    </div>
                    <Badge variant="default" className="text-[10px]">
                      {scen.formula_type}
                    </Badge>
                  </div>
                ))}
              </div>
            </Card>
          )}
        </div>
      </div>
    </div>
  );
}
