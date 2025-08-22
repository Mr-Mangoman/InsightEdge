import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import ScoreOverview from './ScoreOverview';
import AlertPanel from './AlertPanel';
import SearchFilter from './SearchFilter';
import PortfolioMetrics from './PortfolioMetrics';

interface Entity {
  id: string;
  name: string;
  sector: string;
  score: number;
  lastUpdated: string;
}

const Dashboard: React.FC = () => {
  const [entities, setEntities] = useState<Entity[]>([]);
  const [filteredEntities, setFilteredEntities] = useState<Entity[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    // Mock data loading
    const mockEntities: Entity[] = [
      { id: 'company_1', name: 'TechCorp Inc', sector: 'Technology', score: 0.85, lastUpdated: new Date().toISOString() },
      { id: 'company_2', name: 'FinanceBank Ltd', sector: 'Finance', score: 0.72, lastUpdated: new Date().toISOString() },
      { id: 'company_3', name: 'ManufactureCo', sector: 'Manufacturing', score: 0.68, lastUpdated: new Date().toISOString() },
      { id: 'company_4', name: 'RetailChain', sector: 'Retail', score: 0.79, lastUpdated: new Date().toISOString() },
      { id: 'company_5', name: 'EnergyCorp', sector: 'Energy', score: 0.63, lastUpdated: new Date().toISOString() },
    ];
    
    setEntities(mockEntities);
    setFilteredEntities(mockEntities);
    setLoading(false);
  }, []);

  const handleSearch = (query: string, sector?: string) => {
    let filtered = entities;
    
    if (query) {
      filtered = filtered.filter(entity => 
        entity.name.toLowerCase().includes(query.toLowerCase()) ||
        entity.id.toLowerCase().includes(query.toLowerCase())
      );
    }
    
    if (sector) {
      filtered = filtered.filter(entity => 
        entity.sector.toLowerCase() === sector.toLowerCase()
      );
    }
    
    setFilteredEntities(filtered);
  };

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
          <div className="flex justify-between items-center py-6">
            <h1 className="text-3xl font-bold bg-gradient-to-r from-orange-400 to-red-500 bg-clip-text text-transparent">
              Credit Intelligence Platform
            </h1>
            <div className="flex items-center space-x-4">
              <span className="text-gray-300">Welcome, User</span>
              <button className="bg-orange-600 hover:bg-orange-700 px-4 py-2 rounded-lg transition-colors">
                Settings
              </button>
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
          {/* Left Column - Score Overview & Portfolio Metrics */}
          <div className="lg:col-span-2 space-y-8">
            <ScoreOverview entities={filteredEntities} />
            <PortfolioMetrics entities={filteredEntities} />
          </div>

          {/* Right Column - Search & Alerts */}
          <div className="space-y-8">
            <SearchFilter onSearch={handleSearch} />
            <AlertPanel />
          </div>
        </div>

        {/* Entity List */}
        <div className="mt-8">
          <div className="bg-gray-800 rounded-lg shadow-lg overflow-hidden">
            <div className="px-6 py-4 border-b border-gray-700">
              <h2 className="text-xl font-semibold text-white">Entities</h2>
            </div>
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-gray-700">
                <thead className="bg-gray-700">
                  <tr>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-300 uppercase tracking-wider">
                      Entity
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-300 uppercase tracking-wider">
                      Sector
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-300 uppercase tracking-wider">
                      Score
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-300 uppercase tracking-wider">
                      Last Updated
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-300 uppercase tracking-wider">
                      Actions
                    </th>
                  </tr>
                </thead>
                <tbody className="bg-gray-800 divide-y divide-gray-700">
                  {filteredEntities.map((entity) => (
                    <tr key={entity.id} className="hover:bg-gray-700 transition-colors">
                      <td className="px-6 py-4 whitespace-nowrap">
                        <div className="text-sm font-medium text-white">{entity.name}</div>
                        <div className="text-sm text-gray-400">{entity.id}</div>
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap">
                        <span className="inline-flex px-2 py-1 text-xs font-semibold rounded-full bg-blue-100 text-blue-800">
                          {entity.sector}
                        </span>
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap">
                        <div className="flex items-center">
                          <div className="w-16 bg-gray-700 rounded-full h-2 mr-2">
                            <div 
                              className="h-2 rounded-full transition-all duration-300"
                              style={{
                                width: `${entity.score * 100}%`,
                                backgroundColor: entity.score > 0.7 ? '#10b981' : entity.score > 0.5 ? '#f59e0b' : '#ef4444'
                              }}
                            ></div>
                          </div>
                          <span className="text-sm text-white">{entity.score.toFixed(2)}</span>
                        </div>
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-400">
                        {new Date(entity.lastUpdated).toLocaleDateString()}
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap text-sm font-medium">
                        <Link
                          to={`/entity/${entity.id}`}
                          className="text-orange-400 hover:text-orange-300 transition-colors"
                        >
                          View Details
                        </Link>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </main>
    </div>
  );
};

export default Dashboard;
