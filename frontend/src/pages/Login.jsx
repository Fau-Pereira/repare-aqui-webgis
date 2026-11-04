import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';

export default function Login() {
  const [email, setEmail] = useState('');
  const [codigo, setCodigo] = useState('');
  const [etapa, setEtapa] = useState(1);
  const [mensagem, setMensagem] = useState('');
  const [mostrarCanais, setMostrarCanais] = useState(false);
  const navigate = useNavigate();

  const fonteModerna = "'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif";

  const pedirToken = async (e) => {
    e.preventDefault();
    setMensagem('Solicitando...');
    try {
      await axios.post('/api/auth/solicitar-token', { email });
      setEtapa(2);
      setMensagem('Código gerado! Verifique a aba do terminal do backend.');
    } catch (error) {
      setMensagem('Erro ao solicitar acesso. Verifique se o Flask está rodando.');
    }
  };

  const confirmarAcesso = async (e) => {
    e.preventDefault();
    setMensagem('Validando...');
    try {
      const res = await axios.post('/api/auth/validar-token', { email, codigo });
      localStorage.setItem('usuario', JSON.stringify(res.data.usuario));
      navigate('/mapa');
    } catch (error) {
      setMensagem('Código inválido ou expirado.');
    }
  };

  return (
    <div
      style={{
        minHeight: '100vh',
        width: '100vw',
        background: 'linear-gradient(135deg, #003b8e 0%, #004aad 55%, #002861 100%)',
        color: 'white',
        fontFamily: fonteModerna,
        display: 'flex',
        flexDirection: 'column',
        justifyContent: 'space-between',
        boxSizing: 'border-box',
        position: 'relative',
        overflow: 'hidden'
      }}
    >
      {/* Barra Superior estilo ruas.salvador.ba.gov.br */}
      <header
        style={{
          padding: '1.4rem 2.5rem',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          borderBottom: '1px solid rgba(255, 255, 255, 0.14)',
          zIndex: 10
        }}
      >
        {/* Canto Superior Esquerdo: Logo RepareAqui */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.85rem' }}>
          <div
            style={{
              width: '40px',
              height: '40px',
              borderRadius: '10px',
              background: 'white',
              color: '#004aad',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              fontWeight: '900',
              fontSize: '1.25rem',
              boxShadow: '0 4px 12px rgba(0, 0, 0, 0.15)'
            }}
          >
            R
          </div>
          <div>
            <div style={{ fontWeight: '800', fontSize: '1.2rem', color: 'white', letterSpacing: '-0.3px' }}>
              RepareAqui
            </div>
            <span style={{ display: 'block', fontSize: '0.78rem', color: 'rgba(255, 255, 255, 0.8)', fontWeight: '500' }}>
              Ouvindo Nosso Bairro • Salvador
            </span>
          </div>
        </div>

        {/* Canto Superior Direito: Acesso Corporativo e Canais de Atendimento */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.85rem' }}>
          <button
            type="button"
            onClick={() => setMostrarCanais(true)}
            style={{
              background: 'rgba(255, 255, 255, 0.12)',
              color: 'white',
              border: '1px solid rgba(255, 255, 255, 0.35)',
              borderRadius: '999px',
              padding: '0.55rem 1.15rem',
              fontSize: '0.88rem',
              fontWeight: '600',
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: '0.45rem',
              transition: 'all 0.2s ease'
            }}
          >
            <span>📞</span> Canais de Atendimento
          </button>

          <button
            type="button"
            onClick={() => navigate('/login-corporativo')}
            style={{
              background: 'white',
              color: '#004aad',
              border: 'none',
              borderRadius: '999px',
              padding: '0.55rem 1.2rem',
              fontSize: '0.88rem',
              fontWeight: '700',
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: '0.45rem',
              boxShadow: '0 4px 12px rgba(0, 0, 0, 0.15)'
            }}
          >
            <span>🔒</span> Acesso Corporativo
          </button>
        </div>
      </header>

      {/* Centro da Tela: Pop-up de Login do Cidadão */}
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
            color: '#0f172a',
            borderRadius: '16px',
            boxShadow: '0 20px 50px rgba(0, 0, 0, 0.3)',
            boxSizing: 'border-box'
          }}
        >
          <h2 style={{ color: '#004aad', marginTop: 0, marginBottom: '0.35rem', fontSize: '1.45rem', fontWeight: '800' }}>
            Acesso Cidadão
          </h2>
          <p style={{ color: '#64748b', fontSize: '0.88rem', marginTop: 0, marginBottom: '1.4rem' }}>
            Identifique-se para registrar e acompanhar solicitações no seu bairro
          </p>

          {/* Botão Oficial de Redirecionamento para o Portal gov.br */}
          <button
            type="button"
            onClick={() => navigate('/portal-govbr')}
            style={{
              width: '100%',
              padding: '0.85rem 1.2rem',
              backgroundColor: '#1351B4',
              color: 'white',
              border: 'none',
              borderRadius: '999px',
              fontSize: '0.98rem',
              fontWeight: '700',
              cursor: 'pointer',
              display: 'flex',
              justifyContent: 'center',
              alignItems: 'center',
              gap: '0.4rem',
              boxShadow: '0 4px 12px rgba(19, 81, 180, 0.3)',
              marginBottom: '1.2rem'
            }}
          >
            <span>Entrar com</span>
            <span style={{ fontWeight: '900', fontSize: '1.15rem', letterSpacing: '-0.5px' }}>gov.br</span>
          </button>

          <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem', color: '#94a3b8', fontSize: '0.82rem', marginBottom: '0.8rem' }}>
            <hr style={{ flex: 1, border: 'none', borderTop: '1px solid #e2e8f0' }} />
            <span>ou acesse via código por e-mail</span>
            <hr style={{ flex: 1, border: 'none', borderTop: '1px solid #e2e8f0' }} />
          </div>

          {mensagem && (
            <p style={{ color: '#d9534f', minHeight: '20px', margin: '0.5rem 0', fontSize: '0.88rem', fontWeight: '600' }}>
              {mensagem}
            </p>
          )}

          {etapa === 1 && (
            <form onSubmit={pedirToken} style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
              <div style={{ textAlign: 'left' }}>
                <label style={{ display: 'block', fontWeight: '600', fontSize: '0.88rem', color: '#334155', marginBottom: '0.4rem' }}>
                  Seu E-mail:
                </label>
                <input
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  required
                  placeholder="cidadao@salvador.ba.gov.br"
                  style={{ width: '100%', padding: '0.8rem 0.9rem', borderRadius: '8px', border: '1px solid #cbd5e1', fontSize: '0.95rem', boxSizing: 'border-box' }}
                />
              </div>
              <button
                type="submit"
                style={{ padding: '0.85rem', background: '#004aad', color: 'white', border: 'none', borderRadius: '8px', cursor: 'pointer', fontWeight: '700', fontSize: '0.95rem' }}
              >
                Receber Código de Acesso
              </button>
            </form>
          )}

          {etapa === 2 && (
            <form onSubmit={confirmarAcesso} style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
              <div style={{ background: '#f1f5fb', padding: '0.6rem 0.8rem', borderRadius: '8px', fontSize: '0.85rem', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span style={{ overflow: 'hidden', textOverflow: 'ellipsis', color: '#334155' }}>📧 <strong>{email}</strong></span>
                <button
                  type="button"
                  onClick={() => {
                    setEtapa(1);
                    setCodigo('');
                    setMensagem('');
                  }}
                  style={{ background: 'none', border: 'none', color: '#004aad', cursor: 'pointer', fontWeight: '700', fontSize: '0.8rem' }}
                >
                  Alterar e-mail
                </button>
              </div>

              <label style={{ textAlign: 'left', fontWeight: '600', fontSize: '0.88rem', color: '#334155' }}>
                Código de 6 dígitos:
              </label>
              <input
                type="text"
                maxLength="6"
                value={codigo}
                onChange={(e) => setCodigo(e.target.value.replace(/\D/g, ''))}
                required
                placeholder="000000"
                style={{ padding: '0.8rem', fontSize: '1.5rem', letterSpacing: '0.5rem', textAlign: 'center', borderRadius: '8px', border: '1px solid #cbd5e1' }}
              />
              <button
                type="submit"
                style={{ padding: '0.85rem', background: '#28a745', color: 'white', border: 'none', borderRadius: '8px', cursor: 'pointer', fontWeight: '700', fontSize: '0.95rem' }}
              >
                Confirmar Acesso
              </button>
            </form>
          )}
        </div>
      </main>

      {/* Rodapé Discreto */}
      <footer style={{ textAlign: 'center', padding: '1rem', fontSize: '0.8rem', color: 'rgba(255,255,255,0.7)', zIndex: 10 }}>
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
              Precisa de suporte ou deseja acompanhar solicitações por outros meios oficiais da Prefeitura de Salvador?
            </p>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.8rem', margin: '1.2rem 0', fontSize: '0.9rem' }}>
              <div style={{ background: '#f8fafc', padding: '0.85rem 1rem', borderRadius: '8px', borderLeft: '4px solid #004aad' }}>
                <strong>Fala Salvador (Central 156)</strong>
                <div style={{ color: '#64748b', fontSize: '0.85rem', marginTop: '2px' }}>Atendimento 24h • Disque 156</div>
              </div>
              <div style={{ background: '#f8fafc', padding: '0.85rem 1rem', borderRadius: '8px', borderLeft: '4px solid #004aad' }}>
                <strong>Ouvidoria Geral do Município</strong>
                <div style={{ color: '#64748b', fontSize: '0.85rem', marginTop: '2px' }}>ouvidoria@salvador.ba.gov.br</div>
              </div>
              <div style={{ background: '#f8fafc', padding: '0.85rem 1rem', borderRadius: '8px', borderLeft: '4px solid #004aad' }}>
                <strong>Prefeitura-Bairro</strong>
                <div style={{ color: '#64748b', fontSize: '0.85rem', marginTop: '2px' }}>Atendimento presencial nas unidades regionais</div>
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
