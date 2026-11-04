import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';

export default function PortalGovBr() {
  const [etapa, setEtapa] = useState(1); // 1: CPF, 2: Senha
  const [cpf, setCpf] = useState('');
  const [nome, setNome] = useState('');
  const [senha, setSenha] = useState('');
  const [erro, setErro] = useState('');
  const [redirecionando, setRedirecionando] = useState(false);
  const navigate = useNavigate();

  const formatarCPF = (valor) => {
    const digitos = valor.replace(/\D/g, '').slice(0, 11);
    return digitos
      .replace(/(\d{3})(\d)/, '$1.$2')
      .replace(/(\d{3})(\d)/, '$1.$2')
      .replace(/(\d{3})(\d{1,2})$/, '$1-$2');
  };

  const avancarParaSenha = (e) => {
    e.preventDefault();
    const apenasDigitos = cpf.replace(/\D/g, '');
    if (apenasDigitos.length !== 11) {
      setErro('Digite um CPF válido com 11 números.');
      return;
    }
    setErro('');
    setEtapa(2);
  };

  const autenticarNoGovBr = async (e) => {
    e.preventDefault();
    setErro('');
    setRedirecionando(true);

    try {
      const res = await axios.post('/api/auth/login-govbr', {
        cpf,
        nome,
        senha
      });

      localStorage.setItem('usuario', JSON.stringify(res.data.usuario));

      // Simula o tempo do redirecionamento OAuth de volta para a aplicação RepareAqui
      setTimeout(() => {
        navigate('/mapa');
      }, 800);
    } catch (error) {
      setRedirecionando(false);
      setErro(
        error.response?.data?.erro ||
        'Não foi possível autenticar no gov.br. Verifique se o backend está ativo.'
      );
    }
  };

  return (
    <div style={{ minHeight: '100vh', backgroundColor: '#f8f9fa', fontFamily: "'Rawline', 'Segoe UI', sans-serif" }}>
      {/* Barra Superior Oficial estilo gov.br */}
      <header style={{ backgroundColor: '#ffffff', borderBottom: '1px solid #e0e0e0', padding: '0.8rem 2rem', display: 'flex', justifyContent: 'space-between', alignItems: 'center', boxShadow: '0 1px 3px rgba(0,0,0,0.05)' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '4px', fontSize: '2rem', fontWeight: '900', letterSpacing: '-1px', userSelect: 'none' }}>
          <span style={{ color: '#1351B4' }}>g</span>
          <span style={{ color: '#F5C400' }}>o</span>
          <span style={{ color: '#168821' }}>v</span>
          <span style={{ color: '#1351B4' }}>.br</span>
        </div>
        <span style={{ fontSize: '0.85rem', color: '#555' }}>Ambiente de Autenticação Unificada (SSO)</span>
      </header>

      {/* Corpo Principal */}
      <main style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', padding: '3rem 1rem' }}>
        <div style={{ background: 'white', width: '100%', maxWidth: '420px', borderRadius: '8px', boxShadow: '0 4px 16px rgba(0,0,0,0.1)', padding: '2.2rem', boxSizing: 'border-box' }}>
          
          <h3 style={{ marginTop: 0, color: '#333', fontSize: '1.25rem', marginBottom: '0.5rem' }}>
            Identifique-se no gov.br com:
          </h3>
          <p style={{ marginTop: 0, fontSize: '0.85rem', color: '#666', marginBottom: '1.5rem' }}>
            Serviço solicitante: <strong>RepareAqui - Prefeitura de Salvador</strong>
          </p>

          {erro && (
            <div style={{ background: '#f8d7da', color: '#842029', padding: '0.75rem', borderRadius: '4px', marginBottom: '1rem', fontSize: '0.9rem' }}>
              {erro}
            </div>
          )}

          {redirecionando ? (
            <div style={{ textAlign: 'center', padding: '2rem 0' }}>
              <div style={{ fontSize: '2rem', marginBottom: '1rem' }}>🔄</div>
              <strong style={{ color: '#1351B4', display: 'block', marginBottom: '0.5rem' }}>
                Autenticação concluída no gov.br!
              </strong>
              <span style={{ fontSize: '0.9rem', color: '#666' }}>
                Redirecionando de volta para o mapa do RepareAqui...
              </span>
            </div>
          ) : etapa === 1 ? (
            <form onSubmit={avancarParaSenha} style={{ display: 'flex', flexDirection: 'column', gap: '1.2rem' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', color: '#1351B4', fontWeight: 'bold', fontSize: '0.95rem' }}>
                <span>🪪</span> Número do CPF
              </div>

              <div>
                <label style={{ display: 'block', fontSize: '0.85rem', fontWeight: 'bold', color: '#333', marginBottom: '0.4rem' }}>
                  Digite seu CPF para criar ou acessar sua conta gov.br
                </label>
                <input
                  type="text"
                  value={cpf}
                  onChange={(e) => setCpf(formatarCPF(e.target.value))}
                  placeholder="Digite seu CPF"
                  required
                  style={{ width: '100%', padding: '0.75rem', fontSize: '1rem', borderRadius: '4px', border: '1px solid #888', boxSizing: 'border-box' }}
                />
              </div>

              <div style={{ display: 'flex', gap: '0.8rem', marginTop: '0.5rem' }}>
                <button
                  type="button"
                  onClick={() => navigate('/login')}
                  style={{ flex: 1, padding: '0.75rem', borderRadius: '24px', border: '1px solid #1351B4', background: 'white', color: '#1351B4', fontWeight: 'bold', cursor: 'pointer' }}
                >
                  Cancelar
                </button>
                <button
                  type="submit"
                  style={{ flex: 1, padding: '0.75rem', borderRadius: '24px', border: 'none', background: '#1351B4', color: 'white', fontWeight: 'bold', cursor: 'pointer' }}
                >
                  Continuar
                </button>
              </div>
            </form>
          ) : (
            <form onSubmit={autenticarNoGovBr} style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
              <div style={{ background: '#f1f5fb', padding: '0.7rem 1rem', borderRadius: '4px', fontSize: '0.9rem', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span><strong>CPF:</strong> {cpf}</span>
                <button
                  type="button"
                  onClick={() => setEtapa(1)}
                  style={{ background: 'none', border: 'none', color: '#1351B4', cursor: 'pointer', fontWeight: 'bold', fontSize: '0.85rem' }}
                >
                  Alterar
                </button>
              </div>

              <div>
                <label style={{ display: 'block', fontSize: '0.85rem', fontWeight: 'bold', color: '#333', marginBottom: '0.4rem' }}>
                  Seu Nome Completo (opcional):
                </label>
                <input
                  type="text"
                  value={nome}
                  onChange={(e) => setNome(e.target.value)}
                  placeholder="Ex: Maria da Silva"
                  style={{ width: '100%', padding: '0.75rem', fontSize: '0.95rem', borderRadius: '4px', border: '1px solid #888', boxSizing: 'border-box' }}
                />
              </div>

              <div>
                <label style={{ display: 'block', fontSize: '0.85rem', fontWeight: 'bold', color: '#333', marginBottom: '0.4rem' }}>
                  Digite sua senha do gov.br:
                </label>
                <input
                  type="password"
                  value={senha}
                  onChange={(e) => setSenha(e.target.value)}
                  placeholder="Digite sua senha atual"
                  required
                  style={{ width: '100%', padding: '0.75rem', fontSize: '1rem', borderRadius: '4px', border: '1px solid #888', boxSizing: 'border-box' }}
                />
              </div>

              <button
                type="submit"
                style={{ width: '100%', padding: '0.8rem', borderRadius: '24px', border: 'none', background: '#1351B4', color: 'white', fontWeight: 'bold', fontSize: '1rem', cursor: 'pointer', marginTop: '0.5rem' }}
              >
                Entrar
              </button>
            </form>
          )}
        </div>
      </main>
    </div>
  );
}
