import React, { useState, useEffect } from 'react';
import { useParams, Link } from 'react-router-dom';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, BarChart, Bar } from 'recharts';

interface ScoreHistory {
  date: string;
  score: number;
  confidence: number;
}

interface FeatureContribution {
  feature: string;
  contribution: number;
  impact: string;
}

const EntityDetail: React.FC = () => {
  const { entityId } = useParams<{ entityId: string }>();
  const [loading, setLoading] = useState(true);
  const [entity, setEntity] = useState<any>(null);
  const [scoreHistory, setScoreHistory] = useState<ScoreHistory[]>([]);
  const [featureContributions, setFeatureContributions] = useState<FeatureContribution[]>([]);

  useEffect(() => {
    // Mock data loading
    const mockEntity = {
      id: entityId,
      name: `Company ${entityId?.split('_')[1]}`,
      sector: 'Technology',
      currentScore: 0.75,
      confidence: 0.85,
      lastUpdated: new Date().toISOString(),
    };

    const mockHistory: ScoreHistory[] = Array.from({ length: 30 }, (_, i) => ({
      date: new Date(Date.now() - (29 - i) * 24 * 60 * 60 * 1000).toISOString().split('T')[0],
      score: 0.7 + (i * 0.001) + (0.02 * (i % 7)),
      confidence: 0.8 + (0.1 * (i % 3)),
    }));

    const mockFeatures: FeatureContribution[] = [
      { feature: 'Debt-to-Equity Ratio', contribution: 0.15, impact: 'positive' },
      { feature: 'Current Ratio', contribution: 0.12, impact: 'positive' },
      { feature: 'ROE', contribution: 0.08, impact: 'positive' },
      { feature: 'RSI', contribution: -0.05, impact: 'negative' },
      { feature: 'Volatility', contribution: -0.03, impact: 'negative' },
    ];

    setEntity(mockEntity);
    setScoreHistory(mockHistory);
    setFeatureContributions(mockFeatures);
    setLoading(false);
  }, [entityId]);

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="animate-spin rounded-full h-32 w-32 border-b-2 border-orange-500"></div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-900 text-white">
      {/* Header */}
      <header className="bg-gray-800 border-b border-gray-700">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center py-6">
            <Link
              to="/"
              className="text-orange-400 hover:text-orange-300 mr-4 transition-colors"
            >
              ← Back to Dashboard
            </Link>
            <h1 className="text-3xl font-bold">{entity.name}</h1>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Score Overview Card */}
        <div className="bg-gray-800 rounded-lg shadow-lg p-6 mb-8">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <div className="text-center">
              <h3 className="text-lg font-medium text-gray-300 mb-2">Current Score</h3>
              <div className="text-4xl font-bold text-orange-400">{entity.currentScore.toFixed(2)}</div>
              <div className="text-sm text-gray-400 mt-1">Out of 1.0</div>
            </div>
            <div className="text-center">
              <h3 className="text-lg font-medium text-gray-300 mb-2">Confidence</h3>
              <div className="text-4xl font-bold text-blue-400">{entity.confidence.toFixed(2)}</div>
              <div className="text-sm text-gray-400 mt-1">Model Confidence</div>
            </div>
            <div className="text-center">
              <h3 className="text-lg font-medium text-gray-300 mb-2">Risk Level</h3>
              <div className={`text-4xl font-bold ${
                entity.currentScore > 0.7 ? 'text-green-400' : 
                entity.currentScore > 0.5 ? 'text-yellow-400' : 'text-red-400'
              }`}>
                {entity.currentScore > 0.7 ? 'LOW' : entity.currentScore > 0.5 ? 'MEDIUM' : 'HIGH'}
              </div>
              <div className="text-sm text-gray-400 mt-1">Risk Assessment</div>
            </div>
          </div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
          {/* Score History Chart */}
          <div className="bg-gray-800 rounded-lg shadow-lg p-6">
            <h3 className="text-xl font-semibold mb-4">Score History (30 Days)</h3>
            <ResponsiveContainer width="100%" height={300}>
              <LineChart data={scoreHistory}>
                <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
                <XAxis 
                  dataKey="date" 
                  stroke="#9CA3AF"
                  tickFormatter={(value) => new Date(value).toLocaleDateString()}
                />
                <YAxis stroke="#9CA3AF" domain={[0, 1]} />
                <Tooltip 
                  contentStyle={{ backgroundColor: '#1F2937', border: '1px solid #374151' }}
                  labelStyle={{ color: '#9CA3AF' }}
                />
                <Line 
                  type="monotone" 
                  dataKey="score" 
                  stroke="#F97316" 
                  strokeWidth={2}
                  dot={{ fill: '#F97316', strokeWidth: 2, r: 4 }}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>

          {/* Feature Contributions */}
          <div className="bg-gray-800 rounded-lg shadow-lg p-6">
            <h3 className="text-xl font-semibold mb-4">Feature Contributions</h3>
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={featureContributions}>
                <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
                <XAxis 
                  dataKey="feature" 
                  stroke="#9CA3AF"
                  angle={-45}
                  textAnchor="end"
                  height={80}
                />
                <YAxis stroke="#9CA3AF" />
                <Tooltip 
                  contentStyle={{ backgroundColor: '#1F2937', border: '1px solid #374151' }}
                  labelStyle={{ color: '#9CA3AF' }}
                />
                <Bar 
                  dataKey="contribution" 
                  fill={(entry) => entry.impact === 'positive' ? '#10B981' : '#EF4444'}
                />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Feature Details Table */}
        <div className="mt-8 bg-gray-800 rounded-lg shadow-lg overflow-hidden">
          <div className="px-6 py-4 border-b border-gray-700">
            <h3 className="text-xl font-semibold">Feature Analysis</h3>
          </div>
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-gray-700">
              <thead className="bg-gray-700">
                <tr>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-300 uppercase tracking-wider">
                    Feature
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-300 uppercase tracking-wider">
                    Contribution
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-300 uppercase tracking-wider">
                    Impact
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-300 uppercase tracking-wider">
                    Description
                  </th>
                </tr>
              </thead>
              <tbody className="bg-gray-800 divide-y divide-gray-700">
                {featureContributions.map((feature, index) => (
                  <tr key={index} className="hover:bg-gray-700 transition-colors">
                    <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-white">
                      {feature.feature}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap">
                      <span className={`text-sm font-semibold ${
                        feature.contribution > 0 ? 'text-green-400' : 'text-red-400'
                      }`}>
                        {feature.contribution > 0 ? '+' : ''}{feature.contribution.toFixed(3)}
                      </span>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap">
                      <span className={`inline-flex px-2 py-1 text-xs font-semibold rounded-full ${
                        feature.impact === 'positive' 
                          ? 'bg-green-100 text-green-800' 
                          : 'bg-red-100 text-red-800'
                      }`}>
                        {feature.impact}
                      </span>
                    </td>
                    <td className="px-6 py-4 text-sm text-gray-400">
                      This feature {feature.impact === 'positive' ? 'improves' : 'reduces'} the credit score
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        {/* Explanation Panel */}
        <div className="mt-8 bg-gray-800 rounded-lg shadow-lg p-6">
          <h3 className="text-xl font-semibold mb-4">Score Explanation</h3>
          <div className="prose prose-invert max-w-none">
            <p className="text-gray-300 leading-relaxed">
              The credit score for {entity.name} is {entity.currentScore.toFixed(2)}. 
              This indicates a {entity.currentScore > 0.7 ? 'strong' : entity.currentScore > 0.5 ? 'moderate' : 'weak'} credit profile.
            </p>
            <p className="text-gray-300 leading-relaxed mt-4">
              The main factors influencing this score are the company's strong financial ratios, 
              including a healthy debt-to-equity ratio and current ratio. However, some technical 
              indicators suggest moderate volatility in the stock price.
            </p>
            <p className="text-gray-300 leading-relaxed mt-4">
              Based on the current assessment, {entity.name} presents a {entity.currentScore > 0.7 ? 'low' : entity.currentScore > 0.5 ? 'moderate' : 'high'} 
              credit risk and is suitable for {entity.currentScore > 0.7 ? 'favorable' : entity.currentScore > 0.5 ? 'standard' : 'restricted'} 
              lending terms.
            </p>
          </div>
        </div>
      </main>
    </div>
  );
};

export default EntityDetail;
