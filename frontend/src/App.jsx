import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import Login from './pages/Login';
import LoginCorporativo from './pages/LoginCorporativo';
import PortalGovBr from './pages/PortalGovBr';
import Mapa from './pages/Mapa';
import MinhasSolicitacoes from './pages/MinhasSolicitacoes';
import Dashboard from './pages/Dashboard';

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Navigate to="/login" replace />} />
        <Route path="/login" element={<Login />} />
        <Route path="/portal-govbr" element={<PortalGovBr />} />
        <Route path="/login-corporativo" element={<LoginCorporativo />} />
        <Route path="/mapa" element={<Mapa />} />
        <Route path="/minhas-solicitacoes" element={<MinhasSolicitacoes />} />
        <Route path="/painel" element={<Dashboard />} />
      </Routes>
    </BrowserRouter>
  );
}

export default App;