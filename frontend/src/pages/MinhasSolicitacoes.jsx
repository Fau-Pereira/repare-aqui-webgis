import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { cidadaoApi } from '../services/api';
import { useAuth } from '../context/useAuth';
import { StatusBadge } from '../components/StatusBadge';

export default function MinhasSolicitacoes() {
  const { usuarioCidadao, logoutCidadao } = useAuth();
  const [solicitacoes, setSolicitacoes] = useState([]);
  const [carregando, setCarregando] = useState(true);
  const navigate = useNavigate();

  useEffect(() => {
    const carregarHistorico = async () => {
      try {
        const res = await cidadaoApi.get('/cidadao/meu-historico');
        setSolicitacoes(res.data);
      } catch (error) {
        if (error.response?.status === 401) {
          logoutCidadao();
          navigate('/login');
          return;
        }
        console.error('Erro ao buscar histórico de solicitações:', error);
      } finally {
        setCarregando(false);
      }
    };
    carregarHistorico();
  }, [logoutCidadao, navigate]);

  const usuario = usuarioCidadao;

  return (
    <div style={{ minHeight: '100vh', backgroundColor: '#f4f7f6', fontFamily: 'sans-serif' }}>
      {/* Barra Superior */}
      <div style={{ background: '#004aad', color: 'white', padding: '1rem 2rem', display: 'flex', justifyContent: 'space-between', alignItems: 'center', boxShadow: '0 2px 4px rgba(0,0,0,0.2)' }}>
        <h3 style={{ margin: 0 }}>RepareAqui - Minhas Solicitações</h3>
        <button
          onClick={() => navigate('/mapa')}
          style={{ background: 'white', color: '#004aad', border: 'none', borderRadius: '4px', padding: '0.5rem 1rem', cursor: 'pointer', fontWeight: 'bold' }}
        >
          ← Voltar ao Mapa
        </button>
      </div>

      {/* Conteúdo */}
      <div style={{ maxWidth: '960px', margin: '2rem auto', padding: '0 1rem' }}>
        {usuario && (
          <div style={{ background: 'white', padding: '1.2rem 1.5rem', borderRadius: '8px', boxShadow: '0 2px 4px rgba(0,0,0,0.05)', marginBottom: '1.5rem', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <div>
              <strong style={{ color: '#004aad', fontSize: '1.1rem' }}>Olá, {usuario.nome}</strong>
              <p style={{ margin: '0.3rem 0 0 0', color: '#6c757d', fontSize: '0.9rem' }}>
                Acompanhe abaixo o andamento de todos os chamados registrados por você.
              </p>
            </div>
            <span style={{ background: '#e9ecef', color: '#495057', padding: '0.5rem 1rem', borderRadius: '20px', fontWeight: 'bold', fontSize: '0.9rem' }}>
              Total: {solicitacoes.length}
            </span>
          </div>
        )}

        {carregando ? (
          <div style={{ textAlign: 'center', padding: '3rem', color: '#6c757d' }}>
            Carregando suas solicitações...
          </div>
        ) : solicitacoes.length === 0 ? (
          <div style={{ background: 'white', padding: '3rem', borderRadius: '8px', textAlign: 'center', boxShadow: '0 2px 6px rgba(0,0,0,0.06)' }}>
            <p style={{ fontSize: '1.1rem', color: '#495057', marginBottom: '1rem' }}>
              Você ainda não registrou nenhuma solicitação.
            </p>
            <button
              onClick={() => navigate('/mapa')}
              style={{ background: '#004aad', color: 'white', border: 'none', borderRadius: '4px', padding: '0.7rem 1.4rem', cursor: 'pointer', fontWeight: 'bold' }}
            >
              Registrar Problema no Mapa
            </button>
          </div>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
            {solicitacoes.map((item) => (
              <div
                key={item.protocolo}
                style={{
                  background: 'white',
                  borderRadius: '8px',
                  padding: '1.2rem 1.5rem',
                  boxShadow: '0 2px 6px rgba(0,0,0,0.06)',
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center',
                  flexWrap: 'wrap',
                  gap: '1rem',
                  borderLeft: item.status === 'Resolvido' ? '5px solid #28a745' : item.status === 'Em Andamento' ? '5px solid #17a2b8' : '5px solid #ffc107'
                }}
              >
                <div style={{ flex: 1, minWidth: '240px' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '0.8rem', marginBottom: '0.4rem' }}>
                    <span style={{ fontWeight: 'bold', color: '#004aad', fontSize: '1.05rem' }}>
                      {item.tipo}
                    </span>
                    <span style={{ fontSize: '0.8rem', background: '#f1f3f5', color: '#495057', padding: '2px 8px', borderRadius: '4px', fontFamily: 'monospace' }}>
                      Protocolo: <strong>{item.protocolo}</strong>
                    </span>
                  </div>

                  {item.descricao && (
                    <p style={{ margin: '0.4rem 0', color: '#343a40', fontSize: '0.95rem' }}>
                      {item.descricao}
                    </p>
                  )}

                  <div style={{ fontSize: '0.85rem', color: '#6c757d', marginTop: '0.5rem', display: 'flex', gap: '1.2rem', flexWrap: 'wrap' }}>
                    <span>📅 <strong>Data:</strong> {item.data_solicitacao}</span>
                    <span>🏛️ <strong>Órgão:</strong> {item.secretaria_responsavel}</span>
                  </div>
                </div>

                <div>
                  <StatusBadge status={item.status} />
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
