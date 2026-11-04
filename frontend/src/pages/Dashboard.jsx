import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { useNavigate } from 'react-router-dom';
import { MapContainer, TileLayer, useMap } from 'react-leaflet';
import L from 'leaflet';
import 'leaflet.heat';
import 'leaflet/dist/leaflet.css';

// Sub-componente que aplica a camada de calor no mapa
function HeatmapLayer({ dados }) {
  const map = useMap();

  useEffect(() => {
    if (!map || dados.length === 0) return;

    // Converte nossas ocorrências no formato exigido pelo plugin: [lat, lng, intensidade]
    const pontosDeCalor = dados.map(occ => [occ.latitude, occ.longitude, 1]);

    const camada = L.heatLayer(pontosDeCalor, {
      radius: 25, // Tamanho do raio de cada ponto
      blur: 15,   // Nível de desfoque para misturar as cores
      maxZoom: 13,
      gradient: { 0.4: '#004aad', 0.6: '#ffc107', 1.0: '#d9534f' } // Azul -> Amarelo -> Vermelho
    }).addTo(map);

    return () => {
      map.removeLayer(camada); // Limpa a camada ao atualizar
    };
  }, [map, dados]);

  return null;
}

export default function Dashboard() {
  const [ocorrencias, setOcorrencias] = useState([]);
  const [carregando, setCarregando] = useState(true);
  const [filtroStatus, setFiltroStatus] = useState('Todos');
  const [busca, setBusca] = useState('');
  const [notificacao, setNotificacao] = useState(null);
  const navigate = useNavigate();

  const exibirNotificacao = (texto, tipo = 'sucesso') => {
    setNotificacao({ texto, tipo });
    setTimeout(() => setNotificacao(null), 3500);
  };

  const buscarOcorrencias = async () => {
    try {
      const res = await axios.get('/api/corporativo/ocorrencias');
      setOcorrencias(res.data);
    } catch (error) {
      console.error("Erro ao buscar dados corporativos:", error);
      exibirNotificacao("Erro ao carregar os chamados do servidor.", "erro");
    } finally {
      setCarregando(false);
    }
  };

  useEffect(() => {
    const gestorSalvo = localStorage.getItem('usuario_corporativo');
    if (!gestorSalvo) {
      navigate('/login-corporativo');
      return;
    }
    buscarOcorrencias();
  }, [navigate]);

  const sairDoPainel = () => {
    localStorage.removeItem('usuario_corporativo');
    navigate('/login-corporativo');
  };

  const atualizarStatus = async (id, novoStatus) => {
    try {
      await axios.put(`/api/corporativo/ocorrencias/${id}/status`, { status: novoStatus });
      exibirNotificacao(`Status atualizado para "${novoStatus}"!`);
      buscarOcorrencias();
    } catch (error) {
      exibirNotificacao("Erro ao atualizar o status.", "erro");
    }
  };

  const total = ocorrencias.length;
  const abertos = ocorrencias.filter(o => o.status === 'Aberto').length;
  const emAndamento = ocorrencias.filter(o => o.status === 'Em Andamento').length;
  const resolvidos = ocorrencias.filter(o => o.status === 'Resolvido').length;

  const ocorrenciasFiltradas = ocorrencias.filter((occ) => {
    const bateStatus = filtroStatus === 'Todos' || occ.status === filtroStatus;
    const termo = busca.toLowerCase();
    const bateBusca =
      !termo ||
      (occ.protocolo || '').toLowerCase().includes(termo) ||
      (occ.tipo || '').toLowerCase().includes(termo) ||
      (occ.descricao || '').toLowerCase().includes(termo) ||
      (occ.secretaria_sugerida || '').toLowerCase().includes(termo);
    return bateStatus && bateBusca;
  });

  const corUrgencia = (urgencia) => {
    if (urgencia === 'Alta') return { background: '#f8d7da', color: '#842029' };
    if (urgencia === 'Média') return { background: '#fff3cd', color: '#856404' };
    if (urgencia === 'Baixa') return { background: '#d1e7dd', color: '#0f5132' };
    return { background: '#e9ecef', color: '#495057' };
  };

  const fonteCabecalho = "'Neutra Text', sans-serif";
  const fonteCorpo = "'Kelson Sans', sans-serif";
  const centroSalvador = [-12.9777, -38.5016];

  return (
    <div style={{ padding: '2rem', fontFamily: fonteCorpo, maxWidth: '1200px', margin: '0 auto', backgroundColor: '#f4f7f6', minHeight: '100vh' }}>
      
      {/* Cabeçalho */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '2rem' }}>
        <h2 style={{ color: '#004aad', margin: 0, fontFamily: fonteCabecalho, letterSpacing: '1px' }}>
          Painel de Gestão - Salvador
        </h2>
        <div style={{ display: 'flex', gap: '0.8rem' }}>
          <button
            onClick={() => navigate('/mapa')}
            style={{ padding: '0.8rem 1.2rem', background: '#6c757d', color: 'white', border: 'none', borderRadius: '4px', cursor: 'pointer', fontWeight: 'bold', fontFamily: fonteCorpo }}
          >
            Voltar ao Mapa (Cidadão)
          </button>
          <button
            onClick={sairDoPainel}
            style={{ padding: '0.8rem 1.2rem', background: '#d9534f', color: 'white', border: 'none', borderRadius: '4px', cursor: 'pointer', fontWeight: 'bold', fontFamily: fonteCorpo }}
          >
            Sair
          </button>
        </div>
      </div>

      {/* Grid de 12 colunas para as Métricas */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(12, 1fr)', gap: '1.5rem', marginBottom: '2rem' }}>
        <div style={{ gridColumn: 'span 3', background: 'white', padding: '1.5rem', borderRadius: '8px', boxShadow: '0 2px 4px rgba(0,0,0,0.05)', borderLeft: '5px solid #6c757d' }}>
          <h4 style={{ margin: 0, color: '#6c757d', fontSize: '0.9rem', textTransform: 'uppercase' }}>Total</h4>
          <p style={{ margin: '0.5rem 0 0 0', fontSize: '2rem', fontWeight: 'bold', color: '#343a40' }}>{total}</p>
        </div>
        <div style={{ gridColumn: 'span 3', background: 'white', padding: '1.5rem', borderRadius: '8px', boxShadow: '0 2px 4px rgba(0,0,0,0.05)', borderLeft: '5px solid #ffc107' }}>
          <h4 style={{ margin: 0, color: '#6c757d', fontSize: '0.9rem', textTransform: 'uppercase' }}>Abertos</h4>
          <p style={{ margin: '0.5rem 0 0 0', fontSize: '2rem', fontWeight: 'bold', color: '#343a40' }}>{abertos}</p>
        </div>
        <div style={{ gridColumn: 'span 3', background: 'white', padding: '1.5rem', borderRadius: '8px', boxShadow: '0 2px 4px rgba(0,0,0,0.05)', borderLeft: '5px solid #17a2b8' }}>
          <h4 style={{ margin: 0, color: '#6c757d', fontSize: '0.9rem', textTransform: 'uppercase' }}>Em Andamento</h4>
          <p style={{ margin: '0.5rem 0 0 0', fontSize: '2rem', fontWeight: 'bold', color: '#343a40' }}>{emAndamento}</p>
        </div>
        <div style={{ gridColumn: 'span 3', background: 'white', padding: '1.5rem', borderRadius: '8px', boxShadow: '0 2px 4px rgba(0,0,0,0.05)', borderLeft: '5px solid #28a745' }}>
          <h4 style={{ margin: 0, color: '#6c757d', fontSize: '0.9rem', textTransform: 'uppercase' }}>Resolvidos</h4>
          <p style={{ margin: '0.5rem 0 0 0', fontSize: '2rem', fontWeight: 'bold', color: '#343a40' }}>{resolvidos}</p>
        </div>
      </div>

      {/* Toast de Feedback (Heurística #1) */}
      {notificacao && (
        <div
          style={{
            position: 'fixed',
            top: '20px',
            right: '20px',
            background: notificacao.tipo === 'erro' ? '#d9534f' : '#28a745',
            color: 'white',
            padding: '12px 20px',
            borderRadius: '6px',
            boxShadow: '0 4px 12px rgba(0,0,0,0.2)',
            zIndex: 3000,
            fontWeight: 'bold'
          }}
        >
          {notificacao.texto}
        </div>
      )}

      {/* Mapa de Calor ocupando toda a largura com legenda visual (Heurística #6) */}
      <div style={{ position: 'relative', background: 'white', borderRadius: '8px', boxShadow: '0 4px 6px rgba(0,0,0,0.1)', marginBottom: '2rem', overflow: 'hidden', height: '400px' }}>
        <MapContainer center={centroSalvador} zoom={13} style={{ height: '100%', width: '100%' }}>
          <TileLayer
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
            attribution='&copy; OpenStreetMap contributors'
          />
          <HeatmapLayer dados={ocorrenciasFiltradas} />
        </MapContainer>

        {/* Legenda do Mapa de Calor */}
        <div style={{ position: 'absolute', bottom: '15px', right: '15px', zIndex: 1000, background: 'rgba(255,255,255,0.92)', padding: '8px 12px', borderRadius: '6px', boxShadow: '0 2px 6px rgba(0,0,0,0.2)', fontSize: '0.8rem' }}>
          <strong style={{ display: 'block', marginBottom: '4px', color: '#343a40' }}>Concentração de Chamados</strong>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <span>Baixa</span>
            <div style={{ width: '90px', height: '10px', borderRadius: '5px', background: 'linear-gradient(to right, #004aad, #ffc107, #d9534f)' }} />
            <span>Alta</span>
          </div>
        </div>
      </div>

      {/* Barra de Busca e Filtros (Heurística #7) */}
      <div style={{ display: 'flex', gap: '1rem', marginBottom: '1rem', flexWrap: 'wrap', alignItems: 'center', justifyContent: 'space-between' }}>
        <input
          type="text"
          value={busca}
          onChange={(e) => setBusca(e.target.value)}
          placeholder="🔍 Buscar por protocolo, tipo, descrição ou secretaria..."
          style={{ flex: 1, minWidth: '260px', padding: '0.75rem 1rem', borderRadius: '6px', border: '1px solid #ced4da', fontSize: '0.95rem' }}
        />
        <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'center' }}>
          <span style={{ fontWeight: 'bold', color: '#495057', fontSize: '0.9rem' }}>Filtrar Status:</span>
          {['Todos', 'Aberto', 'Em Andamento', 'Resolvido'].map((statusOpcao) => (
            <button
              key={statusOpcao}
              type="button"
              onClick={() => setFiltroStatus(statusOpcao)}
              style={{
                padding: '0.55rem 0.9rem',
                borderRadius: '20px',
                border: filtroStatus === statusOpcao ? 'none' : '1px solid #ced4da',
                background: filtroStatus === statusOpcao ? '#004aad' : 'white',
                color: filtroStatus === statusOpcao ? 'white' : '#495057',
                fontWeight: 'bold',
                cursor: 'pointer',
                fontSize: '0.85rem'
              }}
            >
              {statusOpcao}
            </button>
          ))}
        </div>
      </div>

      {/* Tabela de Dados */}
      <div style={{ overflowX: 'auto', background: 'white', borderRadius: '8px', boxShadow: '0 4px 6px rgba(0,0,0,0.1)' }}>
        <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left' }}>
          <thead>
            <tr style={{ background: '#343a40', color: 'white' }}>
              <th style={{ padding: '1rem' }}>Protocolo</th>
              <th style={{ padding: '1rem' }}>Data</th>
              <th style={{ padding: '1rem' }}>Tipo</th>
              <th style={{ padding: '1rem' }}>Descrição</th>
              <th style={{ padding: '1rem' }}>Urgência (IA)</th>
              <th style={{ padding: '1rem' }}>Órgão Sugerido (IA)</th>
              <th style={{ padding: '1rem' }}>Status (Ação)</th>
            </tr>
          </thead>
          <tbody>
            {carregando ? (
              <tr>
                <td colSpan="7" style={{ padding: '2rem', textAlign: 'center', color: '#6c757d' }}>
                  Carregando chamados...
                </td>
              </tr>
            ) : ocorrenciasFiltradas.length === 0 ? (
              <tr>
                <td colSpan="7" style={{ padding: '2rem', textAlign: 'center', color: '#6c757d' }}>
                  Nenhuma ocorrência encontrada para os filtros selecionados.
                </td>
              </tr>
            ) : (
              ocorrenciasFiltradas.map((occ) => (
                <tr key={occ.id} style={{ borderBottom: '1px solid #dee2e6' }}>
                  <td style={{ padding: '1rem', fontWeight: 'bold', color: '#495057', fontFamily: 'monospace' }}>{occ.protocolo}</td>
                  <td style={{ padding: '1rem', color: '#6c757d', fontSize: '0.9rem' }}>{occ.data_criacao}</td>
                  <td style={{ padding: '1rem', fontWeight: 'bold' }}>{occ.tipo}</td>
                  <td
                    title={occ.descricao || 'Sem descrição'}
                    style={{ padding: '1rem', maxWidth: '240px', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis', cursor: 'help' }}
                  >
                    {occ.descricao}
                  </td>
                  <td style={{ padding: '1rem' }}>
                    <span style={{ ...corUrgencia(occ.urgencia), padding: '4px 10px', borderRadius: '12px', fontSize: '0.8rem', fontWeight: 'bold' }}>
                      {occ.urgencia || 'Não avaliada'}
                    </span>
                  </td>
                  <td style={{ padding: '1rem', fontWeight: 'bold', color: '#004aad', fontSize: '0.9rem' }}>
                    {occ.secretaria_sugerida || 'Triagem Manual'}
                  </td>
                  <td style={{ padding: '1rem' }}>
                    <select
                      value={occ.status}
                      onChange={(e) => atualizarStatus(occ.id, e.target.value)}
                      style={{
                        padding: '0.5rem',
                        borderRadius: '4px',
                        border: '1px solid #ced4da',
                        background: occ.status === 'Aberto' ? '#fff3cd' : occ.status === 'Em Andamento' ? '#cce5ff' : '#d4edda',
                        color: '#212529',
                        fontWeight: 'bold',
                        cursor: 'pointer',
                        width: '100%',
                        fontFamily: fonteCorpo
                      }}
                    >
                      <option value="Aberto">Aberto</option>
                      <option value="Em Andamento">Em Andamento</option>
                      <option value="Resolvido">Resolvido</option>
                    </select>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

    </div>
  );
}