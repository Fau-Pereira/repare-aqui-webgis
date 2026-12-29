import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import ProtectedRoute from './components/ProtectedRoute';
import Login from './pages/Login';
import LoginCorporativo from './pages/LoginCorporativo';
import PortalGovBr from './pages/PortalGovBr';
import Mapa from './pages/Mapa';
import MinhasSolicitacoes from './pages/MinhasSolicitacoes';
import Dashboard from './pages/Dashboard';
import Transparencia from './pages/Transparencia';

function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<Navigate to="/login" replace />} />
          <Route path="/login" element={<Login />} />
          <Route path="/portal-govbr" element={<PortalGovBr />} />
          <Route path="/login-corporativo" element={<LoginCorporativo />} />
          <Route path="/mapa" element={<Mapa />} />
          <Route path="/transparencia" element={<Transparencia />} />
          <Route
            path="/minhas-solicitacoes"
            element={
              <ProtectedRoute perfil="cidadao">
                <MinhasSolicitacoes />
              </ProtectedRoute>
            }
          />
          <Route
            path="/painel"
            element={
              <ProtectedRoute perfil="corporativo">
                <Dashboard />
              </ProtectedRoute>
            }
          />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}

export default App;
