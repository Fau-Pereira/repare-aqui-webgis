import React from 'react';
import { Navigate } from 'react-router-dom';
import { useAuth } from '../context/useAuth';

export default function ProtectedRoute({ perfil = 'cidadao', children }) {
  const { sessaoCidadao, sessaoCorporativo } = useAuth();

  if (perfil === 'corporativo') {
    if (!sessaoCorporativo?.token) {
      return <Navigate to="/login-corporativo" replace />;
    }
    return children;
  }

  if (!sessaoCidadao?.token) {
    return <Navigate to="/login" replace />;
  }
  return children;
}
