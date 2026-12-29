import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { publicApi } from '../services/api';
import { useAuth } from '../context/useAuth';
import CanaisModal from '../components/CanaisModal';

export default function LoginCorporativo() {
  const [email, setEmail] = useState('');
  const [senha, setSenha] = useState('');
  const [mensagem, setMensagem] = useState('');
  const [carregando, setCarregando] = useState(false);
  const [mostrarCanais, setMostrarCanais] = useState(false);
  const { loginCorporativo } = useAuth();
  const navigate = useNavigate();

  const fonteModerna = "'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif";

  const realizarLogin = async (e) => {
    e.preventDefault();
    setMensagem('Autenticando...');
    setCarregando(true);

    try {
      const res = await publicApi.post('/auth/login-corporativo', { email, senha });
      loginCorporativo(res.data.access_token, res.data.usuario);
      navigate('/painel');
    } catch (error) {
      const msgErro =
        error.response?.data?.erro ||
        'Erro ao realizar login. Verifique suas credenciais ou se o servidor está rodando.';
      setMensagem(msgErro);
    } finally {
      setCarregando(false);
    }
  };

  return (
    <div
      style={{
        minHeight: '100vh',
        width: '100vw',
        background: '#ffffff',
        color: '#004aad',
        fontFamily: fonteModerna,
        display: 'flex',
        flexDirection: 'column',
        justifyContent: 'space-between',
        boxSizing: 'border-box',
        position: 'relative',
        overflow: 'hidden'
      }}
    >
      {/* Barra Superior Invertida (Fundo Branco, Letras em Azul) */}
      <header
        style={{
          padding: '1.4rem 2.5rem',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          borderBottom: '1px solid #e2e8f0',
          zIndex: 10
        }}
      >
        {/* Canto Superior Esquerdo: Logo RepareAqui em Azul */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.85rem' }}>
          <div
            style={{
              width: '40px',
              height: '40px',
              borderRadius: '10px',
              background: 'linear-gradient(135deg, #004aad 0%, #002d6b 100%)',
              color: 'white',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              fontWeight: '900',
              fontSize: '1.25rem',
              boxShadow: '0 4px 12px rgba(0, 74, 173, 0.25)'
            }}
          >
            R
          </div>
          <div>
            <div style={{ fontWeight: '800', fontSize: '1.2rem', color: '#004aad', letterSpacing: '-0.3px' }}>
              RepareAqui
            </div>
            <span style={{ display: 'block', fontSize: '0.78rem', color: '#1e40af', fontWeight: '500' }}>
              Ouvindo Nosso Bairro • Salvador
            </span>
          </div>
        </div>

        {/* Canto Superior Direito: Canais de Atendimento e Acesso Geral */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.85rem' }}>
          <button
            type="button"
            onClick={() => setMostrarCanais(true)}
            style={{
              background: '#f1f5f9',
              color: '#004aad',
              border: '1px solid #cbd5e1',
              borderRadius: '999px',
              padding: '0.55rem 1.15rem',
              fontSize: '0.88rem',
              fontWeight: '600',
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: '0.45rem'
            }}
          >
            <span>📞</span> Canais de Atendimento
          </button>

          <button
            type="button"
            onClick={() => navigate('/login')}
            style={{
              background: '#004aad',
              color: 'white',
              border: 'none',
              borderRadius: '999px',
              padding: '0.55rem 1.2rem',
              fontSize: '0.88rem',
              fontWeight: '700',
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: '0.45rem',
              boxShadow: '0 4px 12px rgba(0, 74, 173, 0.25)'
            }}
          >
            <span>👤</span> Acesso Geral
          </button>
        </div>
      </header>

      {/* Centro da Tela: Pop-up de Login Corporativo */}
      <main
        style={{
          flex: 1,
          display: 'flex',
          justifyContent: 'center',
          alignItems: 'center',
          padding: '2rem 1rem',
          zIndex: 10
        }}
      >
        <div
          style={{
            padding: '2.2rem',
            width: '100%',
            maxWidth: '410px',
            textAlign: 'center',
            background: 'white',
            borderRadius: '16px',
            border: '1px solid #e2e8f0',
            boxShadow: '0 20px 50px rgba(0, 74, 173, 0.12)',
            boxSizing: 'border-box'
          }}
        >
          <h2 style={{ color: '#004aad', marginTop: 0, marginBottom: '0.35rem', fontSize: '1.45rem', fontWeight: '800' }}>
            Acesso Corporativo
          </h2>
          <p style={{ color: '#1e40af', fontSize: '0.88rem', marginTop: 0, marginBottom: '1.4rem' }}>
            Painel de Gestão Municipal • Prefeitura de Salvador
          </p>

          {mensagem && (
            <p style={{ color: '#d9534f', minHeight: '20px', fontSize: '0.88rem', fontWeight: '700', marginBottom: '1rem' }}>
              {mensagem}
            </p>
          )}

          <form onSubmit={realizarLogin} style={{ display: 'flex', flexDirection: 'column', gap: '1.1rem' }}>
            <div style={{ textAlign: 'left' }}>
              <label style={{ display: 'block', fontWeight: '700', fontSize: '0.88rem', color: '#004aad', marginBottom: '0.4rem' }}>
                E-mail Institucional:
              </label>
              <input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
                placeholder="gestor@salvador.ba.gov.br"
                style={{ width: '100%', padding: '0.8rem 0.9rem', borderRadius: '8px', border: '1px solid #cbd5e1', fontSize: '0.95rem', boxSizing: 'border-box' }}
              />
            </div>

            <div style={{ textAlign: 'left' }}>
              <label style={{ display: 'block', fontWeight: '700', fontSize: '0.88rem', color: '#004aad', marginBottom: '0.4rem' }}>
                Senha:
              </label>
              <input
                type="password"
                value={senha}
                onChange={(e) => setSenha(e.target.value)}
                required
                placeholder="••••••••"
                style={{ width: '100%', padding: '0.8rem 0.9rem', borderRadius: '8px', border: '1px solid #cbd5e1', fontSize: '0.95rem', boxSizing: 'border-box' }}
              />
            </div>

            <button
              type="submit"
              disabled={carregando}
              style={{
                padding: '0.85rem',
                background: '#004aad',
                color: 'white',
                border: 'none',
                borderRadius: '8px',
                cursor: 'pointer',
                fontWeight: '700',
                fontSize: '0.95rem',
                marginTop: '0.4rem',
                boxShadow: '0 4px 12px rgba(0, 74, 173, 0.25)'
              }}
            >
              {carregando ? 'Entrando...' : 'Entrar no Painel'}
            </button>
          </form>
        </div>
      </main>

      {/* Rodapé Discreto em Azul */}
      <footer style={{ textAlign: 'center', padding: '1rem', fontSize: '0.8rem', color: '#004aad', opacity: 0.75, zIndex: 10 }}>
        RepareAqui • Ouvindo Nosso Bairro — Prefeitura Municipal de Salvador
      </footer>

      <CanaisModal aberto={mostrarCanais} aoFechar={() => setMostrarCanais(false)} modo="corporativo" />
    </div>
  );
}
