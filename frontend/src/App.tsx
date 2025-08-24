import React from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import Layout from './components/Layout';
import OptionsChainPage from './pages/OptionsChainPage';
import EnhancedPaperTradingPage from './pages/EnhancedPaperTradingPage';
import './App.css';

function App() {
  return (
    <Router>
      <div className="App">
        <Layout>
          <Routes>
            <Route path="/" element={<OptionsChainPage />} />
            <Route path="/options-chain" element={<OptionsChainPage />} />
            <Route path="/enhanced-paper-trading" element={<EnhancedPaperTradingPage />} />
          </Routes>
        </Layout>
      </div>
    </Router>
  );
}

export default App;
