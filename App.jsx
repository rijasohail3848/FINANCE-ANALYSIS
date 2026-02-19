import React, { useState } from 'react';
import axios from 'axios';
import { Upload, FileText, CheckCircle, BarChart2, PieChart, Activity } from 'lucide-react';
import TrendsChart from './components/TrendsChart';
import CategoryPie from './components/CategoryPie';
import SummaryTable from './components/SummaryTable';
import InvestmentDashboard from './components/InvestmentDashboard';
import InvestmentInputs from './components/InvestmentInputs';
import MonthlyInsights from './components/MonthlyInsights';
import PeopleExplorer from './components/PeopleExplorer';
import MetricsGrid from './components/MetricsGrid';
import TopMerchantsChart from './components/TopMerchantsChart';
import AlertsPanel from './components/AlertsPanel';
import HealthScore from './components/HealthScore';
import CashFlowForecast from './components/CashFlowForecast';
import RecurringPayments from './components/RecurringPayments';
import AnomalyAlert from './components/AnomalyAlert';
import { calculatePredictions } from './utils/finance';

const App = () => {
  const [file, setFile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);

  // Configuration State
  const [baseInvestment, setBaseInvestment] = useState(200000);
  const [monthlyInvestment, setMonthlyInvestment] = useState(50000);
  const [fixedIncome, setFixedIncome] = useState(70000);

  const handleFileChange = (e) => {
    setFile(e.target.files[0]);
    setData(null); // Reset on new file
  };

  const handleUpload = async () => {
    if (!file) return;

    setLoading(true);
    setError(null);
    const formData = new FormData();
    formData.append('file', file);
    formData.append('base_investment', baseInvestment);
    formData.append('monthly_investment', monthlyInvestment);
    formData.append('fixed_income', fixedIncome);

    try {
      // Assuming backend is on port 8000
      const response = await axios.post('http://localhost:8001/analyze', formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
      });
      setData(response.data);
    } catch (err) {
      console.error(err);
      setError("Failed to analyze file. Please ensure the backend is running.");
    } finally {
      setLoading(false);
    }
  };

  // Instant Client-Side Update without Re-upload
  const handleConfigUpdate = () => {
    if (!data) return;

    const newPreds = calculatePredictions(baseInvestment, monthlyInvestment);
    setData(prev => ({
      ...prev,
      prediction: newPreds
    }));
  };

  return (
    <div className="min-h-screen font-sans">
      {/* Kawaii Navbar */}
      <nav className="bg-white/80 backdrop-blur-md border-b-2 border-pink-200 px-8 py-4 flex items-center justify-between sticky top-0 z-50">
        <div className="flex items-center gap-3">
          <div className="text-3xl animate-float">🐾</div>
          <div>
            <span className="text-xl font-extrabold text-[#8B7355]">
              my wallet pro
            </span>
            <span className="ml-2 text-pink-400">✿°.•</span>
          </div>
        </div>
        <div className="flex items-center gap-3">
          <span className="text-sm text-pink-400 font-semibold">♡ hello cutie ♡</span>
          <div className="w-10 h-10 rounded-full bg-pink-100 flex items-center justify-center text-xl">
            🧸
          </div>
        </div>
      </nav>

      <main className="p-6 max-w-7xl mx-auto space-y-6">
        {/* Kawaii Header */}
        <div className="text-center py-4">
          <h1 className="kawaii-header text-2xl">my accounts</h1>
          <p className="text-[#C4A484] text-sm mt-1">track your spending & savings ♡</p>
        </div>

        {/* Upload Control - Kawaii Style */}
        <div className="flex justify-center mb-6">
          <div className="kawaii-card p-4 flex items-center gap-4">
            <input
              type="file"
              onChange={handleFileChange}
              className="hidden"
              id="file-upload"
              accept=".pdf"
            />
            <label
              htmlFor="file-upload"
              className="flex items-center gap-2 px-4 py-2 bg-pink-50 hover:bg-pink-100 text-[#8B7355] rounded-full cursor-pointer transition-colors text-sm font-semibold border-2 border-pink-200"
            >
              <span>📄</span>
              {file ? file.name : "choose file ♡"}
            </label>
            <button
              onClick={handleUpload}
              disabled={!file || loading}
              className={`kawaii-btn flex items-center gap-2 ${!file || loading ? 'opacity-50 cursor-not-allowed' : ''}`}
            >
              {loading ? <span className="animate-spin">✿</span> : <span>✨</span>}
              analyze!
            </button>
          </div>
        </div>

        {error && (
          <div className="kawaii-card p-4 border-pink-400 bg-pink-50 text-center">
            <span className="text-pink-600">💔 {error}</span>
          </div>
        )}

        {/* Dashboard Content */}
        {data ? (
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 animate-in fade-in slide-in-from-bottom-4 duration-500">

            {/* ROW 0: Metrics Cards */}
            <div className="lg:col-span-3">
              <MetricsGrid metrics={data.metrics} />
            </div>

            {/* ROW 1: Inputs & Smart Alerts */}
            <div className="lg:col-span-1">
              <InvestmentInputs
                base={baseInvestment} setBase={setBaseInvestment}
                monthly={monthlyInvestment} setMonthly={setMonthlyInvestment}
                income={fixedIncome} setIncome={setFixedIncome}
                onUpdate={handleConfigUpdate}
              />
            </div>
            <div className="lg:col-span-2">
              <AlertsPanel alerts={data.alerts} />
            </div>

            {/* ROW 2: Monthly Timeline & Top Merchants */}
            <div className="lg:col-span-2">
              <MonthlyInsights insights={data.insights} />
            </div>
            <div className="lg:col-span-1">
              <TopMerchantsChart topMerchants={data.metrics?.top_merchants} />
            </div>

            {/* ROW 2: Charts & Summary */}
            <div className="lg:col-span-2">
              <TrendsChart data={data.daily_trends} />
            </div>
            <div className="lg:col-span-1 flex flex-col gap-6">
              <div className="bg-white p-6 rounded-xl shadow-sm border border-gray-100 flex-1">
                <p className="text-gray-500 text-sm font-medium uppercase">Total Savings (Calculated)</p>
                <h3 className="text-3xl font-bold text-green-600 mt-2">
                  Rs. {data.monthly_summary.reduce((acc, curr) => acc + (curr.Savings || 0), 0).toLocaleString()}
                </h3>
              </div>
              <CategoryPie data={data.category_spending} />
            </div>

            {/* ROW 3: Phase 6 - Health Score & Forecast */}
            <div className="lg:col-span-1">
              <HealthScore healthScore={data.health_score} />
            </div>
            <div className="lg:col-span-2">
              <CashFlowForecast forecast={data.cashflow_forecast} />
            </div>

            {/* ROW 4: Recurring & Anomalies */}
            <div className="lg:col-span-1">
              <RecurringPayments recurring={data.recurring_payments} />
            </div>
            <div className="lg:col-span-2">
              <AnomalyAlert anomalies={data.anomalies} />
            </div>

            {/* ROW 5: Investment Dashboard */}
            <div className="lg:col-span-3">
              <InvestmentDashboard prediction={data.prediction} />
            </div>

            {/* ROW 4: Transaction Explorer */}
            <div className="lg:col-span-3">
              <PeopleExplorer transactions={data.transactions} />
            </div>

            {/* Bottom Row: Table */}
            <div className="lg:col-span-3">
              <SummaryTable data={data.monthly_summary} />
            </div>
          </div>
        ) : (
          /* Empty State - Show Inputs to tease user */
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <div className="lg:col-span-1">
              <InvestmentInputs
                base={baseInvestment} setBase={setBaseInvestment}
                monthly={monthlyInvestment} setMonthly={setMonthlyInvestment}
                income={fixedIncome} setIncome={setFixedIncome}
              />
            </div>
            <div className="lg:col-span-2 flex flex-col items-center justify-center py-20 bg-white rounded-2xl border-2 border-dashed border-gray-200">
              <div className="bg-indigo-50 p-4 rounded-full mb-4">
                <BarChart2 className="w-8 h-8 text-indigo-500" />
              </div>
              <h3 className="text-xl font-bold text-gray-900">Ready to Analyze</h3>
              <p className="text-gray-500 mt-2 text-center max-w-md">
                Configure your investment parameters on the left, then upload your PDF to generate "Insane" insights.
              </p>
            </div>
          </div>
        )}
      </main>
    </div>
  );
};

export default App;
