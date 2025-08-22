import React from 'react';

interface Entity {
  id: string;
  name: string;
  sector: string;
  score: number;
  lastUpdated: string;
}

interface ScoreOverviewProps {
  entities: Entity[];
}

const ScoreOverview: React.FC<ScoreOverviewProps> = ({ entities }) => {
  const averageScore = entities.reduce((sum, entity) => sum + entity.score, 0) / entities.length;
  const highRiskCount = entities.filter(entity => entity.score < 0.5).length;
  const lowRiskCount = entities.filter(entity => entity.score > 0.7).length;

  return (
    <div className="bg-gray-800 rounded-lg shadow-lg p-6">
      <h2 className="text-xl font-semibold text-white mb-4">Portfolio Overview</h2>
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <div className="text-center">
          <div className="text-3xl font-bold text-orange-400">{averageScore.toFixed(2)}</div>
          <div className="text-sm text-gray-400">Average Score</div>
        </div>
        <div className="text-center">
          <div className="text-3xl font-bold text-red-400">{highRiskCount}</div>
          <div className="text-sm text-gray-400">High Risk</div>
        </div>
        <div className="text-center">
          <div className="text-3xl font-bold text-green-400">{lowRiskCount}</div>
          <div className="text-sm text-gray-400">Low Risk</div>
        </div>
      </div>
    </div>
  );
};

export default ScoreOverview;
