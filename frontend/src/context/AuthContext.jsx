import { useState } from 'react';
import {
  limparSessaoCidadao,
  limparSessaoCorporativo,
  obterSessaoCidadao,
  obterSessaoCorporativo,
  salvarSessaoCidadao,
  salvarSessaoCorporativo,
} from '../services/api';
import { AuthContext } from './useAuth';

export function AuthProvider({ children }) {
  const [sessaoCidadao, setSessaoCidadao] = useState(() => obterSessaoCidadao());
  const [sessaoCorporativo, setSessaoCorporativo] = useState(() => obterSessaoCorporativo());

  const loginCidadao = (token, usuario) => {
    salvarSessaoCidadao(token, usuario);
    setSessaoCidadao(obterSessaoCidadao());
  };

  const logoutCidadao = () => {
    limparSessaoCidadao();
    setSessaoCidadao(null);
  };

  const loginCorporativo = (token, usuario) => {
    salvarSessaoCorporativo(token, usuario);
    setSessaoCorporativo(obterSessaoCorporativo());
  };

  const logoutCorporativo = () => {
    limparSessaoCorporativo();
    setSessaoCorporativo(null);
  };

  return (
    <AuthContext.Provider
      value={{
        sessaoCidadao,
        usuarioCidadao: sessaoCidadao?.usuario || null,
        sessaoCorporativo,
        usuarioCorporativo: sessaoCorporativo?.usuario || null,
        loginCidadao,
        logoutCidadao,
        loginCorporativo,
        logoutCorporativo,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}
