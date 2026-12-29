import React from 'react';

const CATEGORIAS_PADRAO = [
  'Buraco na via',
  'Semáforo quebrado',
  'Iluminação pública',
  'Calçada irregular',
  'Entulho na calçada',
  'Árvore precisando de poda',
  'Outros',
];

export default function NovaOcorrenciaModal({
  aberto,
  coordenada,
  categorias,
  tipo,
  setTipo,
  descricao,
  setDescricao,
  enviando,
  aoCancelar,
  aoEnviar,
}) {
  if (!aberto) return null;

  const opcoes = categorias?.length ? categorias.map((c) => c.nome) : CATEGORIAS_PADRAO;

  return (
    <div
      style={{
        position: 'absolute',
        top: 0,
        left: 0,
        width: '100%',
        height: '100%',
        background: 'rgba(15, 23, 42, 0.45)',
        backdropFilter: 'blur(4px)',
        zIndex: 2000,
        display: 'flex',
        justifyContent: 'center',
        alignItems: 'center',
      }}
    >
      <div
        style={{
          background: 'white',
          padding: '24px',
          borderRadius: '16px',
          width: '90%',
          maxWidth: '420px',
          boxShadow: '0 20px 40px rgba(15, 23, 42, 0.2)',
          border: '1px solid #f1f5f9',
        }}
      >
        <h3 style={{ marginTop: 0, marginBottom: '0.35rem', color: '#0f172a', fontSize: '1.2rem' }}>
          Nova Solicitação Urbana
        </h3>
        {coordenada && (
          <p style={{ margin: '0 0 1.1rem 0', fontSize: '0.8rem', color: '#475569', background: '#f8fafc', padding: '8px 12px', borderRadius: '8px', border: '1px solid #e2e8f0' }}>
            📍 Coordenadas: <strong>{coordenada.lat.toFixed(5)}, {coordenada.lng.toFixed(5)}</strong>
          </p>
        )}
        <form onSubmit={aoEnviar} style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
          <div>
            <label style={{ display: 'block', fontWeight: '600', fontSize: '0.88rem', color: '#334155', marginBottom: '6px' }}>
              Categoria da Ocorrência
            </label>
            <select
              value={tipo}
              onChange={(e) => setTipo(e.target.value)}
              style={{ width: '100%', padding: '10px 12px', borderRadius: '8px', border: '1px solid #cbd5e1', fontSize: '0.92rem', color: '#0f172a', background: '#fff' }}
            >
              {opcoes.map((nome) => (
                <option key={nome} value={nome}>{nome}</option>
              ))}
            </select>
          </div>

          <div>
            <label style={{ display: 'block', fontWeight: '600', fontSize: '0.88rem', color: '#334155', marginBottom: '6px' }}>
              Descrição e Ponto de Referência
            </label>
            <textarea
              value={descricao}
              onChange={(e) => setDescricao(e.target.value)}
              required
              maxLength={1000}
              rows="3"
              placeholder="Descreva pontos de referência e detalhes do problema..."
              style={{ width: '100%', padding: '10px 12px', borderRadius: '8px', border: '1px solid #cbd5e1', resize: 'none', boxSizing: 'border-box', fontSize: '0.92rem' }}
            />
          </div>

          <div style={{ display: 'flex', gap: '10px', justifyContent: 'flex-end', marginTop: '6px' }}>
            <button
              type="button"
              disabled={enviando}
              onClick={aoCancelar}
              style={{ padding: '10px 16px', background: '#f1f5f9', color: '#475569', border: 'none', borderRadius: '8px', cursor: 'pointer', fontWeight: '600', fontSize: '0.9rem' }}
            >
              Cancelar
            </button>
            <button
              type="submit"
              disabled={enviando}
              style={{ padding: '10px 18px', background: enviando ? '#94a3b8' : '#004aad', color: 'white', border: 'none', borderRadius: '8px', cursor: enviando ? 'not-allowed' : 'pointer', fontWeight: '600', fontSize: '0.9rem' }}
            >
              {enviando ? '⏳ Analisando com IA...' : 'Registrar Solicitação'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
