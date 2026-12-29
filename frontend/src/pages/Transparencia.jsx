import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { publicApi } from '../services/api';

export default function Transparencia() {
  const [dados, setDados] = useState(null);
  const [hotspots, setHotspots] = useState([]);
  const [carregando, setCarregando] = useState(true);
  const [erro, setErro] = useState('');
  const navigate = useNavigate();

  useEffect(() => {
    let ativo = true;
    Promise.all([
      publicApi.get('/transparencia/indicadores'),
      publicApi.get('/transparencia/hotspots'),
    ])
      .then(([resInd, resHot]) => {
        if (!ativo) return;
        setDados(resInd.data);
        setHotspots(resHot.data || []);
      })
      .catch(() => {
        if (ativo) setErro('Não foi possível carregar os indicadores públicos de transparência.');
      })
      .finally(() => {
        if (ativo) setCarregando(false);
      });
    return () => {
      ativo = false;
    };
  }, []);

  const baixarDadosAbertos = (formato) => {
    const base = import.meta.env.VITE_API_BASE_URL || '/api';
    window.open(`${base}/transparencia/dados-abertos?formato=${formato}`, '_blank', 'noopener,noreferrer');
  };

  const fonte = "'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif";
  const resumo = dados?.resumo || {};
  const mun = dados?.municipio || { nome: 'Salvador', uf: 'BA' };

  return (
    <div style={{ minHeight: '100vh', background: '#f8fafc', fontFamily: fonte, color: '#0f172a' }}>
      <header style={{ background: '#004aad', color: 'white', padding: '1.2rem 2rem', display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '1rem' }}>
        <div>
          <h2 style={{ margin: 0, fontSize: '1.3rem' }}>📊 Portal de Transparência Ativa — RepareAqui</h2>
          <span style={{ fontSize: '0.84rem', opacity: 0.9 }}>
            {mun.nome}-{mun.uf} • Dados Abertos Anonimizados (LAI nº 12.527/2011 • CC-BY-4.0)
          </span>
        </div>
        <div style={{ display: 'flex', gap: '0.6rem', flexWrap: 'wrap' }}>
          <button type="button" onClick={() => baixarDadosAbertos('csv')} style={{ background: '#0f766e', color: 'white', border: 'none', borderRadius: '6px', padding: '0.55rem 1rem', fontWeight: '700', cursor: 'pointer' }}>
            ⬇ Dados Abertos (CSV)
          </button>
          <button type="button" onClick={() => baixarDadosAbertos('geojson')} style={{ background: '#1e293b', color: 'white', border: 'none', borderRadius: '6px', padding: '0.55rem 1rem', fontWeight: '700', cursor: 'pointer' }}>
            ⬇ GeoJSON (QGIS)
          </button>
          <button type="button" onClick={() => navigate('/login')} style={{ background: 'white', color: '#004aad', border: 'none', borderRadius: '6px', padding: '0.55rem 1rem', fontWeight: '700', cursor: 'pointer' }}>
            Acessar Plataforma
          </button>
        </div>
      </header>

      <main style={{ maxWidth: '1120px', margin: '2rem auto', padding: '0 1rem' }}>
        {carregando ? (
          <p style={{ textAlign: 'center', color: '#64748b' }}>Carregando indicadores públicos...</p>
        ) : erro ? (
          <div style={{ background: '#fee2e2', color: '#991b1b', padding: '1rem', borderRadius: '8px' }}>{erro}</div>
        ) : (
          <>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))', gap: '1rem', marginBottom: '2rem' }}>
              {[
                { titulo: 'Total de Chamados', valor: resumo.total ?? 0, cor: '#004aad' },
                { titulo: 'Abertos', valor: resumo.abertos ?? 0, cor: '#f59e0b' },
                { titulo: 'Em Andamento', valor: resumo.em_andamento ?? 0, cor: '#0284c7' },
                { titulo: 'Taxa de Resolução', valor: `${resumo.taxa_resolucao_pct ?? 0}%`, cor: '#16a34a' },
                { titulo: 'Tempo Médio (MTTR)', valor: resumo.tempo_medio_resolucao_horas != null ? `${resumo.tempo_medio_resolucao_horas}h` : 'N/A', cor: '#7c3aed' },
              ].map((card) => (
                <div key={card.titulo} style={{ background: 'white', padding: '1.2rem', borderRadius: '10px', borderLeft: `5px solid ${card.cor}`, boxShadow: '0 2px 6px rgba(15,23,42,0.06)' }}>
                  <div style={{ fontSize: '0.8rem', color: '#64748b', textTransform: 'uppercase', fontWeight: '700' }}>{card.titulo}</div>
                  <div style={{ fontSize: '1.7rem', fontWeight: '800', marginTop: '0.35rem' }}>{card.valor}</div>
                </div>
              ))}
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))', gap: '1.25rem', marginBottom: '2rem' }}>
              <section style={{ background: 'white', padding: '1.3rem', borderRadius: '10px', boxShadow: '0 2px 6px rgba(15,23,42,0.06)' }}>
                <h3 style={{ marginTop: 0, color: '#004aad', fontSize: '1.05rem' }}>Demandas por Prefeitura-Bairro</h3>
                {(dados?.por_prefeitura_bairro || []).filter((t) => t.total > 0).length === 0 ? (
                  <p style={{ color: '#64748b', fontSize: '0.9rem' }}>Sem registros territoriais até o momento.</p>
                ) : (
                  <ul style={{ listStyle: 'none', padding: 0, margin: 0, display: 'flex', flexDirection: 'column', gap: '0.6rem' }}>
                    {dados.por_prefeitura_bairro.filter((t) => t.total > 0).map((t) => (
                      <li key={t.prefeitura_bairro_id} style={{ display: 'flex', justifyContent: 'space-between', borderBottom: '1px solid #f1f5f9', paddingBottom: '0.45rem', fontSize: '0.9rem' }}>
                        <span>{t.prefeitura_bairro}</span>
                        <strong>{t.total} ({t.taxa_resolucao_pct}% resol.)</strong>
                      </li>
                    ))}
                  </ul>
                )}
              </section>

              <section style={{ background: 'white', padding: '1.3rem', borderRadius: '10px', boxShadow: '0 2px 6px rgba(15,23,42,0.06)' }}>
                <h3 style={{ marginTop: 0, color: '#004aad', fontSize: '1.05rem' }}>Demandas por Categoria</h3>
                {(dados?.por_categoria || []).length === 0 ? (
                  <p style={{ color: '#64748b', fontSize: '0.9rem' }}>Sem registros cadastrados.</p>
                ) : (
                  <ul style={{ listStyle: 'none', padding: 0, margin: 0, display: 'flex', flexDirection: 'column', gap: '0.6rem' }}>
                    {dados.por_categoria.map((c) => (
                      <li key={c.categoria} style={{ display: 'flex', justifyContent: 'space-between', borderBottom: '1px solid #f1f5f9', paddingBottom: '0.45rem', fontSize: '0.9rem' }}>
                        <span>{c.categoria}</span>
                        <strong>{c.total}</strong>
                      </li>
                    ))}
                  </ul>
                )}
              </section>
            </div>

            <section style={{ background: 'white', padding: '1.3rem', borderRadius: '10px', boxShadow: '0 2px 6px rgba(15,23,42,0.06)' }}>
              <h3 style={{ marginTop: 0, color: '#004aad', fontSize: '1.05rem' }}>🔥 Principais Concentrações Espaciais (Hotspots ~100m)</h3>
              {hotspots.length === 0 ? (
                <p style={{ color: '#64748b', fontSize: '0.9rem' }}>Ainda não há dados suficientes para identificar concentrações espaciais.</p>
              ) : (
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))', gap: '0.8rem' }}>
                  {hotspots.slice(0, 8).map((h, idx) => (
                    <div key={`${h.latitude}-${h.longitude}-${idx}`} style={{ background: '#f8fafc', border: '1px solid #e2e8f0', borderRadius: '8px', padding: '0.8rem', fontSize: '0.86rem' }}>
                      <strong>{h.tipo}</strong> — {h.total} ocorrência(s)
                      <div style={{ color: '#475569', marginTop: '2px' }}>{h.prefeitura_bairro}</div>
                      <div style={{ color: '#94a3b8', fontSize: '0.76rem', fontFamily: 'monospace', marginTop: '2px' }}>
                        {h.latitude}, {h.longitude}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </section>
          </>
        )}
      </main>
    </div>
  );
}
