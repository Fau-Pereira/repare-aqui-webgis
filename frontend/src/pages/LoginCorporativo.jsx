import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';

export default function LoginCorporativo() {
  const [email, setEmail] = useState('');
  const [senha, setSenha] = useState('');
  const [mensagem, setMensagem] = useState('');
  const [carregando, setCarregando] = useState(false);
  const [mostrarCanais, setMostrarCanais] = useState(false);
  const navigate = useNavigate();

  const fonteModerna = "'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif";

  const realizarLogin = async (e) => {
    e.preventDefault();
    setMensagem('Autenticando...');
    setCarregando(true);

    try {
      const res = await axios.post('/api/auth/login-corporativo', { email, senha });
      localStorage.setItem('usuario_corporativo', JSON.stringify(res.data.usuario));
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
                placeholder="admin@salvador.ba.gov.br"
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

      {/* Modal de Canais de Atendimento */}
      {mostrarCanais && (
        <div
          onClick={() => setMostrarCanais(false)}
          style={{
            position: 'fixed',
            top: 0,
            left: 0,
            width: '100%',
            height: '100%',
            background: 'rgba(15, 23, 42, 0.55)',
            backdropFilter: 'blur(4px)',
            zIndex: 3000,
            display: 'flex',
            justifyContent: 'center',
            alignItems: 'center'
          }}
        >
          <div
            onClick={(e) => e.stopPropagation()}
            style={{
              background: 'white',
              color: '#0f172a',
              borderRadius: '16px',
              padding: '2rem',
              width: '90%',
              maxWidth: '440px',
              boxShadow: '0 20px 50px rgba(0, 0, 0, 0.3)'
            }}
          >
            <h3 style={{ marginTop: 0, color: '#004aad', fontSize: '1.25rem' }}>
              📞 Canais de Atendimento
            </h3>
            <p style={{ color: '#475569', fontSize: '0.9rem', lineHeight: 1.5 }}>
              Canais oficiais de suporte e atendimento da Prefeitura Municipal de Salvador:
            </p>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.8rem', margin: '1.2rem 0', fontSize: '0.9rem' }}>
              <div style={{ background: '#f8fafc', padding: '0.85rem 1rem', borderRadius: '8px', borderLeft: '4px solid #004aad' }}>
                <strong style={{ color: '#004aad' }}>Fala Salvador (Central 156)</strong>
                <div style={{ color: '#64748b', fontSize: '0.85rem', marginTop: '2px' }}>Atendimento 24h • Disque 156</div>
              </div>
              <div style={{ background: '#f8fafc', padding: '0.85rem 1rem', borderRadius: '8px', borderLeft: '4px solid #004aad' }}>
                <strong style={{ color: '#004aad' }}>Ouvidoria Geral do Município</strong>
                <div style={{ color: '#64748b', fontSize: '0.85rem', marginTop: '2px' }}>ouvidoria@salvador.ba.gov.br</div>
              </div>
              <div style={{ background: '#f8fafc', padding: '0.85rem 1rem', borderRadius: '8px', borderLeft: '4px solid #004aad' }}>
                <strong style={{ color: '#004aad' }}>Suporte Técnico Corporativo (COGEL/NTIC)</strong>
                <div style={{ color: '#64748b', fontSize: '0.85rem', marginTop: '2px' }}>Ramal Interno • suporte.ti@salvador.ba.gov.br</div>
              </div>
            </div>
            <div style={{ textAlign: 'right' }}>
              <button
                type="button"
                onClick={() => setMostrarCanais(false)}
                style={{ background: '#004aad', color: 'white', border: 'none', borderRadius: '8px', padding: '0.65rem 1.3rem', fontWeight: '700', cursor: 'pointer' }}
              >
                Fechar
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
