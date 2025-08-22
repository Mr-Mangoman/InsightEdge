import React from 'react';

interface Entity {
  id: string;
  name: string;
  sector: string;
  score: number;
  lastUpdated: string;
}

interface PortfolioMetricsProps {
  entities: Entity[];
}

const PortfolioMetrics: React.FC<PortfolioMetricsProps> = ({ entities }) => {
  const sectorBreakdown = entities.reduce((acc, entity) => {
    acc[entity.sector] = (acc[entity.sector] || 0) + 1;
    return acc;
  }, {} as Record<string, number>);

  const riskDistribution = {
    low: entities.filter(e => e.score > 0.7).length,
    medium: entities.filter(e => e.score >= 0.5 && e.score <= 0.7).length,
    high: entities.filter(e => e.score < 0.5).length,
  };

  return (
    <div className="bg-gray-800 rounded-lg shadow-lg p-6">
      <h2 className="text-xl font-semibold text-white mb-4">Portfolio Metrics</h2>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div>
          <h3 className="text-lg font-medium text-gray-300 mb-3">Risk Distribution</h3>
          <div className="space-y-2">
            <div className="flex justify-between items-center">
              <span className="text-sm text-gray-400">Low Risk</span>
              <span className="text-sm font-medium text-green-400">{riskDistribution.low}</span>
            </div>
            <div className="flex justify-between items-center">
              <span className="text-sm text-gray-400">Medium Risk</span>
              <span className="text-sm font-medium text-yellow-400">{riskDistribution.medium}</span>
            </div>
            <div className="flex justify-between items-center">
              <span className="text-sm text-gray-400">High Risk</span>
              <span className="text-sm font-medium text-red-400">{riskDistribution.high}</span>
            </div>
          </div>
        </div>
        <div>
          <h3 className="text-lg font-medium text-gray-300 mb-3">Sector Breakdown</h3>
          <div className="space-y-2">
            {Object.entries(sectorBreakdown).map(([sector, count]) => (
              <div key={sector} className="flex justify-between items-center">
                <span className="text-sm text-gray-400">{sector}</span>
                <span className="text-sm font-medium text-white">{count}</span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};

export default PortfolioMetrics;
