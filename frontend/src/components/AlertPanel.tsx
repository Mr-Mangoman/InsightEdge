import React from 'react';

const AlertPanel: React.FC = () => {
  const mockAlerts = [
    { id: '1', level: 'high', message: 'Score change detected for TechCorp Inc', timestamp: '2 hours ago' },
    { id: '2', level: 'critical', message: 'Threshold breach for EnergyCorp', timestamp: '1 hour ago' },
  ];

  return (
    <div className="bg-gray-800 rounded-lg shadow-lg p-6">
      <h2 className="text-xl font-semibold text-white mb-4">Active Alerts</h2>
      <div className="space-y-3">
        {mockAlerts.map(alert => (
          <div key={alert.id} className={`p-3 rounded-lg border-l-4 ${
            alert.level === 'critical' ? 'border-red-500 bg-red-900/20' :
            alert.level === 'high' ? 'border-orange-500 bg-orange-900/20' :
            'border-yellow-500 bg-yellow-900/20'
          }`}>
            <div className="text-sm text-white">{alert.message}</div>
            <div className="text-xs text-gray-400 mt-1">{alert.timestamp}</div>
          </div>
        ))}
      </div>
    </div>
  );
};

export default AlertPanel;
