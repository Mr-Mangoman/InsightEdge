import React from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import { Provider } from 'react-redux';
import { store } from './store/store';
import Dashboard from './components/Dashboard';
import EntityDetail from './components/EntityDetail';
import './App.css';

function App() {
  return (
    <Provider store={store}>
      <Router>
        <div className="App bg-gray-900 min-h-screen">
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/entity/:entityId" element={<EntityDetail />} />
          </Routes>
        </div>
      </Router>
    </Provider>
  );
}

export default App;
