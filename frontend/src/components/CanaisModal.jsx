import React from 'react';

export default function CanaisModal({ aberto, aoFechar, modo = 'cidadao' }) {
  if (!aberto) return null;

  const isCorp = modo === 'corporativo';

  return (
    <div
      onClick={aoFechar}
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
        alignItems: 'center',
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
          boxShadow: '0 20px 50px rgba(0, 0, 0, 0.3)',
        }}
      >
        <h3 style={{ marginTop: 0, color: '#004aad', fontSize: '1.25rem' }}>
          📞 Canais de Atendimento
        </h3>
        <p style={{ color: '#475569', fontSize: '0.9rem', lineHeight: 1.5 }}>
          {isCorp
            ? 'Canais oficiais de suporte e atendimento da Prefeitura Municipal de Salvador:'
            : 'Precisa de suporte ou deseja acompanhar solicitações por outros meios oficiais da Prefeitura de Salvador?'}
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
            <strong style={{ color: '#004aad' }}>
              {isCorp ? 'Suporte Técnico Corporativo (COGEL/NTIC)' : 'Prefeitura-Bairro'}
            </strong>
            <div style={{ color: '#64748b', fontSize: '0.85rem', marginTop: '2px' }}>
              {isCorp ? 'Ramal Interno • suporte.ti@salvador.ba.gov.br' : 'Atendimento presencial nas unidades regionais'}
            </div>
          </div>
        </div>
        <div style={{ textAlign: 'right' }}>
          <button
            type="button"
            onClick={aoFechar}
            style={{
              background: '#004aad',
              color: 'white',
              border: 'none',
              borderRadius: '8px',
              padding: '0.65rem 1.3rem',
              fontWeight: '700',
              cursor: 'pointer',
            }}
          >
            Fechar
          </button>
        </div>
      </div>
    </div>
  );
}
