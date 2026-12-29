import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { publicApi } from '../services/api';
import { useAuth } from '../context/useAuth';

function validarCpfDigitos(cpf) {
  const digitos = cpf.replace(/\D/g, '');
  if (digitos.length !== 11 || /^(\d)\1{10}$/.test(digitos)) return false;

  let soma = 0;
  for (let i = 0; i < 9; i++) soma += Number(digitos[i]) * (10 - i);
  let dv1 = (soma * 10) % 11;
  if (dv1 === 10) dv1 = 0;

  soma = 0;
  for (let i = 0; i < 10; i++) soma += Number(digitos[i]) * (11 - i);
  let dv2 = (soma * 10) % 11;
  if (dv2 === 10) dv2 = 0;

  return Number(digitos[9]) === dv1 && Number(digitos[10]) === dv2;
}

export default function PortalGovBr() {
  const [etapa, setEtapa] = useState(1); // 1: CPF, 2: Senha
  const [cpf, setCpf] = useState('');
  const [nome, setNome] = useState('');
  const [senha, setSenha] = useState('');
  const [erro, setErro] = useState('');
  const [redirecionando, setRedirecionando] = useState(false);
  const { loginCidadao } = useAuth();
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
    if (!validarCpfDigitos(cpf)) {
      setErro('Digite um CPF válido (11 dígitos com dígitos verificadores válidos).');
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
      const res = await publicApi.post('/auth/login-govbr', {
        cpf,
        nome,
        senha
      });

      loginCidadao(res.data.access_token, res.data.usuario);

      setTimeout(() => {
        navigate('/mapa');
      }, 600);
    } catch (error) {
      setRedirecionando(false);
      setErro(
        error.response?.data?.erro ||
        'Não foi possível autenticar. Verifique se o backend está ativo.'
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
        <span style={{ fontSize: '0.85rem', color: '#854d0e', fontWeight: '700' }}>Simulação Local de Demonstração (Não Oficial)</span>
      </header>

      {/* Aviso Obrigatório de Simulação (Governança e LGPD) */}
      <div style={{ background: '#fef3c7', borderBottom: '2px solid #f59e0b', color: '#78350f', padding: '0.75rem 1.5rem', textAlign: 'center', fontSize: '0.88rem', fontWeight: '600' }}>
        ⚠️ AMBIENTE DE DEMONSTRAÇÃO: Esta tela simula localmente o fluxo gov.br e NÃO possui integração oficial OIDC. Não informe sua senha real do gov.br — utilize uma senha fictícia de teste (mín. 6 caracteres).
      </div>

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
                  Senha de teste (mín. 6 caracteres — não use senha real):
                </label>
                <input
                  type="password"
                  value={senha}
                  minLength={6}
                  onChange={(e) => setSenha(e.target.value)}
                  placeholder="Digite uma senha de teste"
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
