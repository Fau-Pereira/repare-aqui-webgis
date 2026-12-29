import React, { useCallback, useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { MapContainer, TileLayer, useMap } from 'react-leaflet';
import L from 'leaflet';
import 'leaflet.heat';
import 'leaflet/dist/leaflet.css';

import { corporativoApi } from '../services/api';
import { useAuth } from '../context/useAuth';
import { UrgenciaBadge } from '../components/StatusBadge';
import Toast from '../components/Toast';

const CENTRO_SALVADOR = [-12.9777, -38.5016];
const TILE_URL = import.meta.env.VITE_TILE_URL || 'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png';

function pesoUrgencia(urgencia) {
  if (urgencia === 'Alta') return 1.0;
  if (urgencia === 'Média') return 0.65;
  if (urgencia === 'Baixa') return 0.35;
  return 0.5;
}

function HeatmapLayer({ dados }) {
  const map = useMap();

  useEffect(() => {
    if (!map || dados.length === 0) return undefined;
    const pontosDeCalor = dados.map((occ) => [occ.latitude, occ.longitude, pesoUrgencia(occ.urgencia)]);
    const camada = L.heatLayer(pontosDeCalor, {
      radius: 25,
      blur: 15,
      maxZoom: 13,
      gradient: { 0.4: '#004aad', 0.6: '#ffc107', 1.0: '#d9534f' },
    }).addTo(map);
    return () => map.removeLayer(camada);
  }, [map, dados]);

  return null;
}

export default function Dashboard() {
  const { logoutCorporativo } = useAuth();
  const [ocorrencias, setOcorrencias] = useState([]);
  const [meta, setMeta] = useState({ page: 1, per_page: 20, total: 0, total_pages: 1 });
  const [resumo, setResumo] = useState({ total: 0, abertos: 0, em_andamento: 0, resolvidos: 0, taxa_resolucao_pct: 0, tempo_medio_resolucao_horas: null, taxa_concordancia_ia_pct: null });
  const [territoriosResumo, setTerritoriosResumo] = useState([]);
  const [carregando, setCarregando] = useState(true);
  const [atualizandoId, setAtualizandoId] = useState(null);
  const [revisandoOcc, setRevisandoOcc] = useState(null);
  const [revUrgencia, setRevUrgencia] = useState('Média');
  const [revSecretaria, setRevSecretaria] = useState('SEMAN');
  const [revObs, setRevObs] = useState('');
  const [filtroStatus, setFiltroStatus] = useState('Todos');
  const [busca, setBusca] = useState('');
  const [pagina, setPagina] = useState(1);
  const [notificacao, setNotificacao] = useState(null);
  const navigate = useNavigate();

  const exibirNotificacao = useCallback((texto, tipo = 'sucesso') => {
    setNotificacao({ texto, tipo });
  }, []);

  const carregarPagina = useCallback(async () => {
    const res = await corporativoApi.get('/corporativo/ocorrencias', {
      params: {
        page: pagina,
        per_page: 20,
        status: filtroStatus !== 'Todos' ? filtroStatus : undefined,
        q: busca.trim() || undefined,
      },
    });
    return res.data;
  }, [pagina, filtroStatus, busca]);

  const aplicarResposta = useCallback((dados) => {
    setOcorrencias(dados.items || []);
    setMeta(dados.meta || { page: 1, per_page: 20, total: 0, total_pages: 1 });
    if (dados.resumo) setResumo(dados.resumo);
  }, []);

  const tratarErroCarregamento = useCallback((error) => {
    if (error.response?.status === 401 || error.response?.status === 403) {
      logoutCorporativo();
      navigate('/login-corporativo');
      return;
    }
    exibirNotificacao('Erro ao carregar os chamados do servidor.', 'erro');
  }, [logoutCorporativo, navigate, exibirNotificacao]);

  const buscarOcorrencias = useCallback(async () => {
    try {
      const dados = await carregarPagina();
      aplicarResposta(dados);
    } catch (error) {
      tratarErroCarregamento(error);
    } finally {
      setCarregando(false);
    }
  }, [carregarPagina, aplicarResposta, tratarErroCarregamento]);

  useEffect(() => {
    let ativo = true;
    carregarPagina()
      .then((dados) => {
        if (ativo) aplicarResposta(dados);
      })
      .catch((error) => {
        if (ativo) tratarErroCarregamento(error);
      })
      .finally(() => {
        if (ativo) setCarregando(false);
      });
    corporativoApi.get('/corporativo/territorios/resumo')
      .then((res) => {
        if (ativo && Array.isArray(res.data)) setTerritoriosResumo(res.data);
      })
      .catch(() => {});
    return () => {
      ativo = false;
    };
  }, [carregarPagina, aplicarResposta, tratarErroCarregamento]);

  const atualizarStatus = async (id, novoStatus) => {
    if (atualizandoId === id) return;
    setAtualizandoId(id);
    try {
      await corporativoApi.put(`/corporativo/ocorrencias/${id}/status`, { status: novoStatus });
      exibirNotificacao(`Status atualizado para "${novoStatus}"!`);
      buscarOcorrencias();
    } catch (error) {
      if (error.response?.status === 401 || error.response?.status === 403) {
        logoutCorporativo();
        navigate('/login-corporativo');
        return;
      }
      exibirNotificacao(error.response?.data?.erro || 'Erro ao atualizar o status.', 'erro');
    } finally {
      setAtualizandoId(null);
    }
  };

  const abrirRevisaoHitl = (occ) => {
    setRevisandoOcc(occ);
    setRevUrgencia(['Baixa', 'Média', 'Alta'].includes(occ.urgencia) ? occ.urgencia : 'Média');
    setRevSecretaria(['SEMAN', 'TRANSALVADOR', 'LIMPURB', 'DESAL'].includes(occ.secretaria_atribuida) ? occ.secretaria_atribuida : 'SEMAN');
    setRevObs('');
  };

  const salvarRevisaoHitl = async (e) => {
    e.preventDefault();
    if (!revisandoOcc) return;
    try {
      await corporativoApi.put(`/corporativo/ocorrencias/${revisandoOcc.id}/triagem`, {
        urgencia: revUrgencia,
        secretaria_sigla: revSecretaria,
        observacao: revObs || undefined,
      });
      exibirNotificacao(`Triagem de ${revisandoOcc.protocolo} revisada (HITL)!`);
      setRevisandoOcc(null);
      buscarOcorrencias();
    } catch (error) {
      exibirNotificacao(error.response?.data?.erro || 'Erro ao salvar revisão de triagem.', 'erro');
    }
  };

  const baixarExportacao = async (formato) => {
    try {
      const res = await corporativoApi.get('/corporativo/exportar', {
        params: { formato, status: filtroStatus !== 'Todos' ? filtroStatus : undefined },
        responseType: 'blob',
      });
      const url = window.URL.createObjectURL(new Blob([res.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', `repareaqui_ocorrencias.${formato}`);
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
      exibirNotificacao(`Arquivo ${formato.toUpperCase()} exportado com sucesso!`);
    } catch {
      exibirNotificacao(`Erro ao exportar ${formato.toUpperCase()}.`, 'erro');
    }
  };

  const fonte = "'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif";

  return (
    <div style={{ padding: '2rem', fontFamily: fonte, maxWidth: '1220px', margin: '0 auto', backgroundColor: '#f4f7f6', minHeight: '100vh' }}>
      <Toast notificacao={notificacao} aoFechar={() => setNotificacao(null)} duracaoMs={3500} posicao="top-right" />

      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '1rem', marginBottom: '1.8rem' }}>
        <h2 style={{ color: '#004aad', margin: 0 }}>Painel de Gestão - Salvador</h2>
        <div style={{ display: 'flex', gap: '0.6rem', flexWrap: 'wrap' }}>
          <button type="button" onClick={() => baixarExportacao('csv')} style={{ padding: '0.65rem 1rem', background: '#0f766e', color: 'white', border: 'none', borderRadius: '6px', cursor: 'pointer', fontWeight: 'bold' }}>
            ⬇ CSV
          </button>
          <button type="button" onClick={() => baixarExportacao('geojson')} style={{ padding: '0.65rem 1rem', background: '#004aad', color: 'white', border: 'none', borderRadius: '6px', cursor: 'pointer', fontWeight: 'bold' }}>
            ⬇ GeoJSON (QGIS)
          </button>
          <button type="button" onClick={() => navigate('/mapa')} style={{ padding: '0.65rem 1rem', background: '#6c757d', color: 'white', border: 'none', borderRadius: '6px', cursor: 'pointer', fontWeight: 'bold' }}>
            Mapa (Cidadão)
          </button>
          <button
            type="button"
            onClick={() => {
              logoutCorporativo();
              navigate('/login-corporativo');
            }}
            style={{ padding: '0.65rem 1rem', background: '#d9534f', color: 'white', border: 'none', borderRadius: '6px', cursor: 'pointer', fontWeight: 'bold' }}
          >
            Sair
          </button>
        </div>
      </div>

      {/* KPIs agregados no backend via SQL */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))', gap: '1rem', marginBottom: '1.8rem' }}>
        {[
          { titulo: 'Total', valor: resumo.total, cor: '#6c757d' },
          { titulo: 'Abertos', valor: resumo.abertos, cor: '#ffc107' },
          { titulo: 'Em Andamento', valor: resumo.em_andamento, cor: '#17a2b8' },
          { titulo: 'Resolvidos', valor: `${resumo.resolvidos} (${resumo.taxa_resolucao_pct}%)`, cor: '#28a745' },
          {
            titulo: 'MTTR (Horas)',
            valor: resumo.tempo_medio_resolucao_horas !== null ? `${resumo.tempo_medio_resolucao_horas}h` : 'N/A',
            cor: '#004aad',
          },
          {
            titulo: 'Concordância IA',
            valor: resumo.taxa_concordancia_ia_pct !== null ? `${resumo.taxa_concordancia_ia_pct}%` : 'N/A',
            cor: '#6f42c1',
          },
        ].map((card) => (
          <div key={card.titulo} style={{ background: 'white', padding: '1.2rem', borderRadius: '8px', boxShadow: '0 2px 4px rgba(0,0,0,0.05)', borderLeft: `5px solid ${card.cor}` }}>
            <h4 style={{ margin: 0, color: '#6c757d', fontSize: '0.82rem', textTransform: 'uppercase' }}>{card.titulo}</h4>
            <p style={{ margin: '0.45rem 0 0 0', fontSize: '1.6rem', fontWeight: 'bold', color: '#343a40' }}>{card.valor}</p>
          </div>
        ))}
      </div>

      <div style={{ position: 'relative', background: 'white', borderRadius: '8px', boxShadow: '0 4px 6px rgba(0,0,0,0.1)', marginBottom: '1.8rem', overflow: 'hidden', height: '380px' }}>
        <MapContainer center={CENTRO_SALVADOR} zoom={13} style={{ height: '100%', width: '100%' }}>
          <TileLayer url={TILE_URL} attribution="&copy; OpenStreetMap contributors" />
          <HeatmapLayer dados={ocorrencias} />
        </MapContainer>
        <div style={{ position: 'absolute', bottom: '15px', right: '15px', zIndex: 1000, background: 'rgba(255,255,255,0.92)', padding: '8px 12px', borderRadius: '6px', fontSize: '0.8rem' }}>
          <strong style={{ display: 'block', marginBottom: '4px', color: '#343a40' }}>Concentração de Chamados</strong>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <span>Baixa</span>
            <div style={{ width: '90px', height: '10px', borderRadius: '5px', background: 'linear-gradient(to right, #004aad, #ffc107, #d9534f)' }} />
            <span>Alta</span>
          </div>
        </div>
      </div>

      <div style={{ display: 'flex', gap: '1rem', marginBottom: '1rem', flexWrap: 'wrap', alignItems: 'center', justifyContent: 'space-between' }}>
        <input
          type="text"
          value={busca}
          onChange={(e) => {
            setBusca(e.target.value);
            setPagina(1);
          }}
          placeholder="🔍 Buscar por protocolo, tipo, descrição ou secretaria..."
          style={{ flex: 1, minWidth: '260px', padding: '0.75rem 1rem', borderRadius: '6px', border: '1px solid #ced4da', fontSize: '0.95rem' }}
        />
        <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'center', flexWrap: 'wrap' }}>
          {['Todos', 'Aberto', 'Em Andamento', 'Resolvido'].map((statusOpcao) => (
            <button
              key={statusOpcao}
              type="button"
              onClick={() => {
                setFiltroStatus(statusOpcao);
                setPagina(1);
              }}
              style={{
                padding: '0.55rem 0.9rem',
                borderRadius: '20px',
                border: filtroStatus === statusOpcao ? 'none' : '1px solid #ced4da',
                background: filtroStatus === statusOpcao ? '#004aad' : 'white',
                color: filtroStatus === statusOpcao ? 'white' : '#495057',
                fontWeight: 'bold',
                cursor: 'pointer',
                fontSize: '0.85rem',
              }}
            >
              {statusOpcao}
            </button>
          ))}
        </div>
      </div>

      {/* Resumo Territorial por Prefeitura-Bairro */}
      {territoriosResumo.some((t) => t.total > 0) && (
        <div style={{ background: 'white', borderRadius: '8px', padding: '1rem 1.2rem', marginBottom: '1.5rem', boxShadow: '0 2px 4px rgba(0,0,0,0.06)' }}>
          <h4 style={{ margin: '0 0 0.75rem 0', color: '#004aad', fontSize: '0.95rem' }}>
            🗺️ Demandas por Prefeitura-Bairro
          </h4>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.6rem' }}>
            {territoriosResumo.filter((t) => t.total > 0).map((t) => (
              <span key={t.prefeitura_bairro_id} style={{ background: '#f1f5f9', padding: '0.4rem 0.75rem', borderRadius: '999px', fontSize: '0.82rem', color: '#1e293b' }}>
                <strong>{t.prefeitura_bairro}:</strong> {t.total} ({t.taxa_resolucao_pct}% resol.)
              </span>
            ))}
          </div>
        </div>
      )}

      <div style={{ overflowX: 'auto', background: 'white', borderRadius: '8px', boxShadow: '0 4px 6px rgba(0,0,0,0.1)' }}>
        <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left' }}>
          <thead>
            <tr style={{ background: '#343a40', color: 'white' }}>
              <th style={{ padding: '1rem' }}>Protocolo</th>
              <th style={{ padding: '1rem' }}>Território</th>
              <th style={{ padding: '1rem' }}>Tipo / Apoios</th>
              <th style={{ padding: '1rem' }}>Descrição</th>
              <th style={{ padding: '1rem' }}>Urgência</th>
              <th style={{ padding: '1rem' }}>Órgão / HITL</th>
              <th style={{ padding: '1rem' }}>Status</th>
            </tr>
          </thead>
          <tbody>
            {carregando ? (
              <tr><td colSpan="7" style={{ padding: '2rem', textAlign: 'center', color: '#6c757d' }}>Carregando chamados...</td></tr>
            ) : ocorrencias.length === 0 ? (
              <tr><td colSpan="7" style={{ padding: '2rem', textAlign: 'center', color: '#6c757d' }}>Nenhuma ocorrência encontrada para os filtros selecionados.</td></tr>
            ) : (
              ocorrencias.map((occ) => (
                <tr key={occ.id} style={{ borderBottom: '1px solid #dee2e6' }}>
                  <td style={{ padding: '1rem', fontWeight: 'bold', color: '#495057', fontFamily: 'monospace' }}>
                    {occ.protocolo}
                    <div style={{ fontSize: '0.75rem', color: '#6c757d', fontFamily: 'sans-serif', fontWeight: 'normal' }}>
                      {occ.data_criacao_formatada || occ.data_criacao}
                    </div>
                  </td>
                  <td style={{ padding: '1rem', fontSize: '0.86rem', color: '#334155' }}>
                    <strong>{occ.bairro || 'Não identificado'}</strong>
                    <div style={{ fontSize: '0.75rem', color: '#64748b' }}>{occ.prefeitura_bairro || '—'}</div>
                  </td>
                  <td style={{ padding: '1rem', fontWeight: 'bold' }}>
                    {occ.tipo}
                    {occ.total_apoios > 0 && (
                      <div style={{ fontSize: '0.75rem', color: '#0f766e', fontWeight: '600' }}>👍 {occ.total_apoios} apoio(s)</div>
                    )}
                  </td>
                  <td title={occ.descricao || 'Sem descrição'} style={{ padding: '1rem', maxWidth: '220px', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                    {occ.descricao}
                  </td>
                  <td style={{ padding: '1rem' }}>
                    <UrgenciaBadge urgencia={occ.urgencia} />
                    {occ.requer_revisao_humana && !occ.revisado_manual && (
                      <div style={{ fontSize: '0.72rem', color: '#b45309', marginTop: '4px', fontWeight: '600' }}>⚠ Revisar IA</div>
                    )}
                  </td>
                  <td style={{ padding: '1rem', fontSize: '0.88rem' }}>
                    <div style={{ fontWeight: 'bold', color: '#004aad' }}>{occ.secretaria_atribuida || occ.secretaria_sugerida}</div>
                    <button
                      type="button"
                      onClick={() => abrirRevisaoHitl(occ)}
                      style={{ marginTop: '4px', fontSize: '0.75rem', padding: '2px 8px', borderRadius: '4px', border: '1px solid #cbd5e1', background: '#f8fafc', cursor: 'pointer' }}
                    >
                      {occ.revisado_manual ? '✓ Revisado' : 'Revisar IA'}
                    </button>
                  </td>
                  <td style={{ padding: '1rem' }}>
                    <select
                      value={occ.status}
                      disabled={atualizandoId === occ.id}
                      onChange={(e) => atualizarStatus(occ.id, e.target.value)}
                      style={{
                        padding: '0.5rem',
                        borderRadius: '4px',
                        border: '1px solid #ced4da',
                        background: occ.status === 'Aberto' ? '#fff3cd' : occ.status === 'Em Andamento' ? '#cce5ff' : '#d4edda',
                        fontWeight: 'bold',
                        cursor: 'pointer',
                        width: '100%',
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

      {revisandoOcc && (
        <div
          onClick={() => setRevisandoOcc(null)}
          style={{ position: 'fixed', inset: 0, background: 'rgba(15,23,42,0.5)', zIndex: 3100, display: 'flex', justifyContent: 'center', alignItems: 'center' }}
        >
          <form
            onClick={(e) => e.stopPropagation()}
            onSubmit={salvarRevisaoHitl}
            style={{ background: 'white', borderRadius: '12px', padding: '1.5rem', width: '90%', maxWidth: '420px', display: 'flex', flexDirection: 'column', gap: '0.9rem' }}
          >
            <h3 style={{ margin: 0, color: '#004aad' }}>Revisão Humana (HITL) — {revisandoOcc.protocolo}</h3>
            <div style={{ fontSize: '0.84rem', color: '#475569' }}>
              Sugestão IA: <strong>{revisandoOcc.urgencia_ia}</strong> / <strong>{revisandoOcc.secretaria_sugerida}</strong>
            </div>
            <label style={{ fontSize: '0.85rem', fontWeight: '600' }}>
              Urgência Final
              <select value={revUrgencia} onChange={(e) => setRevUrgencia(e.target.value)} style={{ width: '100%', padding: '0.5rem', marginTop: '4px' }}>
                <option value="Baixa">Baixa</option>
                <option value="Média">Média</option>
                <option value="Alta">Alta</option>
              </select>
            </label>
            <label style={{ fontSize: '0.85rem', fontWeight: '600' }}>
              Secretaria Responsável
              <select value={revSecretaria} onChange={(e) => setRevSecretaria(e.target.value)} style={{ width: '100%', padding: '0.5rem', marginTop: '4px' }}>
                <option value="SEMAN">SEMAN</option>
                <option value="TRANSALVADOR">TRANSALVADOR</option>
                <option value="LIMPURB">LIMPURB</option>
                <option value="DESAL">DESAL</option>
              </select>
            </label>
            <label style={{ fontSize: '0.85rem', fontWeight: '600' }}>
              Observação (opcional)
              <input value={revObs} onChange={(e) => setRevObs(e.target.value)} placeholder="Justificativa da triagem" style={{ width: '100%', padding: '0.5rem', marginTop: '4px', boxSizing: 'border-box' }} />
            </label>
            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '0.5rem' }}>
              <button type="button" onClick={() => setRevisandoOcc(null)} style={{ padding: '0.5rem 1rem', borderRadius: '6px', border: '1px solid #cbd5e1', background: 'white', cursor: 'pointer' }}>Cancelar</button>
              <button type="submit" style={{ padding: '0.5rem 1rem', borderRadius: '6px', border: 'none', background: '#004aad', color: 'white', fontWeight: 'bold', cursor: 'pointer' }}>Confirmar Revisão</button>
            </div>
          </form>
        </div>
      )}

      {/* Paginação server-side */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: '1rem', fontSize: '0.9rem', color: '#495057' }}>
        <span>Exibindo página {meta.page} de {meta.total_pages} ({meta.total} registros filtrados)</span>
        <div style={{ display: 'flex', gap: '0.5rem' }}>
          <button
            type="button"
            disabled={pagina <= 1}
            onClick={() => setPagina((p) => Math.max(1, p - 1))}
            style={{ padding: '0.5rem 0.9rem', borderRadius: '6px', border: '1px solid #ced4da', background: 'white', cursor: pagina <= 1 ? 'not-allowed' : 'pointer' }}
          >
            ← Anterior
          </button>
          <button
            type="button"
            disabled={pagina >= meta.total_pages}
            onClick={() => setPagina((p) => p + 1)}
            style={{ padding: '0.5rem 0.9rem', borderRadius: '6px', border: '1px solid #ced4da', background: 'white', cursor: pagina >= meta.total_pages ? 'not-allowed' : 'pointer' }}
          >
            Próxima →
          </button>
        </div>
      </div>
    </div>
  );
}
