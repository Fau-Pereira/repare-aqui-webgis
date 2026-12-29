import React from 'react';

export function StatusBadge({ status }) {
  let cores = { background: '#fff3cd', color: '#856404', border: '1px solid #ffeeba' };
  if (status === 'Resolvido') {
    cores = { background: '#d4edda', color: '#155724', border: '1px solid #c3e6cb' };
  } else if (status === 'Em Andamento') {
    cores = { background: '#cce5ff', color: '#004085', border: '1px solid #b8daff' };
  }

  return (
    <span
      style={{
        ...cores,
        padding: '0.4rem 0.85rem',
        borderRadius: '20px',
        fontWeight: 'bold',
        fontSize: '0.84rem',
        display: 'inline-block',
      }}
    >
      {status}
    </span>
  );
}

export function UrgenciaBadge({ urgencia }) {
  let cores = { background: '#e9ecef', color: '#495057' };
  if (urgencia === 'Alta') cores = { background: '#f8d7da', color: '#842029' };
  else if (urgencia === 'Média') cores = { background: '#fff3cd', color: '#856404' };
  else if (urgencia === 'Baixa') cores = { background: '#d1e7dd', color: '#0f5132' };

  return (
    <span style={{ ...cores, padding: '4px 10px', borderRadius: '12px', fontSize: '0.8rem', fontWeight: 'bold' }}>
      {urgencia || 'Não avaliada'}
    </span>
  );
}
