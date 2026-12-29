import React from 'react';

export default function MapaHeader({
  usuarioLogado,
  totalRegistros,
  menuUsuarioAberto,
  setMenuUsuarioAberto,
  irParaSolicitacoes,
  irParaLogin,
  aoSair,
}) {
  return (
    <header
      style={{
        position: 'absolute',
        top: '16px',
        left: '16px',
        right: '16px',
        zIndex: 1000,
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
        pointerEvents: 'none',
      }}
    >
      <div
        style={{
          pointerEvents: 'auto',
          background: 'rgba(255, 255, 255, 0.92)',
          backdropFilter: 'blur(12px)',
          border: '1px solid rgba(226, 232, 240, 0.9)',
          borderRadius: '14px',
          padding: '0.6rem 1.1rem',
          boxShadow: '0 8px 24px rgba(15, 23, 42, 0.08)',
          display: 'flex',
          alignItems: 'center',
          gap: '0.85rem',
        }}
      >
        <div
          style={{
            width: '36px',
            height: '36px',
            borderRadius: '10px',
            background: 'linear-gradient(135deg, #004aad 0%, #002d6b 100%)',
            color: 'white',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            fontWeight: '800',
            fontSize: '1.1rem',
          }}
        >
          R
        </div>
        <div>
          <span style={{ fontWeight: '800', fontSize: '1.05rem', color: '#0f172a', letterSpacing: '-0.3px' }}>
            RepareAqui
          </span>
          <span style={{ display: 'block', fontSize: '0.75rem', color: '#64748b', fontWeight: '500' }}>
            Ouvindo Nosso Bairro • Salvador
          </span>
        </div>
      </div>

      <div style={{ pointerEvents: 'auto', display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
        <button
          type="button"
          onClick={irParaSolicitacoes}
          title="Clique para ver suas solicitações"
          style={{
            background: 'rgba(255, 255, 255, 0.92)',
            backdropFilter: 'blur(12px)',
            border: '1px solid rgba(226, 232, 240, 0.9)',
            borderRadius: '999px',
            padding: '0.5rem 0.95rem',
            boxShadow: '0 8px 24px rgba(15, 23, 42, 0.08)',
            fontSize: '0.82rem',
            color: '#475569',
            fontWeight: '600',
            display: 'flex',
            alignItems: 'center',
            gap: '0.4rem',
            cursor: 'pointer',
          }}
        >
          <span style={{ width: '8px', height: '8px', borderRadius: '50%', background: '#004aad', display: 'inline-block' }} />
          <span>{totalRegistros} {totalRegistros === 1 ? 'registro no mapa' : 'registros no mapa'}</span>
        </button>

        <div style={{ position: 'relative' }}>
          {usuarioLogado ? (
            <>
              <button
                type="button"
                onClick={() => setMenuUsuarioAberto(!menuUsuarioAberto)}
                style={{
                  background: 'rgba(255, 255, 255, 0.95)',
                  color: '#0f172a',
                  border: '1px solid rgba(226, 232, 240, 0.95)',
                  borderRadius: '999px',
                  padding: '0.45rem 0.95rem 0.45rem 0.55rem',
                  cursor: 'pointer',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '0.55rem',
                  fontSize: '0.88rem',
                  boxShadow: '0 8px 24px rgba(15, 23, 42, 0.08)',
                }}
              >
                <span
                  style={{
                    width: '28px',
                    height: '28px',
                    borderRadius: '50%',
                    background: '#f1f5f9',
                    color: '#004aad',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    fontWeight: '700',
                    fontSize: '0.8rem',
                  }}
                >
                  {(usuarioLogado.nome || 'C')[0].toUpperCase()}
                </span>
                <strong style={{ fontWeight: '600', color: '#1e293b' }}>{usuarioLogado.nome}</strong>
                {(usuarioLogado.autenticado_via === 'gov.br' || usuarioLogado.autenticado_via === 'govbr_demo') && (
                  <span style={{ background: '#1351B4', color: 'white', padding: '2px 7px', borderRadius: '999px', fontSize: '0.68rem', fontWeight: '700' }}>
                    gov.br (demo)
                  </span>
                )}
                <span style={{ fontSize: '0.7rem', color: '#64748b' }}>▾</span>
              </button>

              {menuUsuarioAberto && (
                <div
                  style={{
                    position: 'absolute',
                    top: 'calc(100% + 10px)',
                    right: 0,
                    background: 'rgba(255, 255, 255, 0.98)',
                    color: '#1e293b',
                    borderRadius: '14px',
                    border: '1px solid rgba(226, 232, 240, 0.9)',
                    boxShadow: '0 12px 32px rgba(15, 23, 42, 0.14)',
                    minWidth: '220px',
                    padding: '0.4rem',
                    zIndex: 2500,
                    display: 'flex',
                    flexDirection: 'column',
                    gap: '2px',
                  }}
                >
                  <div style={{ padding: '0.5rem 0.75rem', borderBottom: '1px solid #f1f5f9', marginBottom: '2px' }}>
                    <span style={{ display: 'block', fontSize: '0.72rem', color: '#94a3b8', fontWeight: '600', textTransform: 'uppercase' }}>
                      Conta Cidadão
                    </span>
                    <span style={{ fontSize: '0.8rem', color: '#475569', overflow: 'hidden', textOverflow: 'ellipsis', display: 'block' }}>
                      {usuarioLogado.email}
                    </span>
                  </div>
                  <button
                    type="button"
                    onClick={() => {
                      setMenuUsuarioAberto(false);
                      irParaSolicitacoes();
                    }}
                    style={{
                      background: 'transparent',
                      border: 'none',
                      borderRadius: '8px',
                      padding: '0.7rem 0.85rem',
                      textAlign: 'left',
                      cursor: 'pointer',
                      fontSize: '0.88rem',
                      fontWeight: '600',
                      color: '#0f172a',
                    }}
                  >
                    📋 Minhas Solicitações
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      setMenuUsuarioAberto(false);
                      aoSair();
                    }}
                    style={{
                      background: 'transparent',
                      border: 'none',
                      borderRadius: '8px',
                      padding: '0.7rem 0.85rem',
                      textAlign: 'left',
                      cursor: 'pointer',
                      fontSize: '0.88rem',
                      fontWeight: '600',
                      color: '#dc2626',
                    }}
                  >
                    🚪 Sair da Conta
                  </button>
                </div>
              )}
            </>
          ) : (
            <button
              type="button"
              onClick={irParaLogin}
              style={{
                background: '#004aad',
                color: 'white',
                border: 'none',
                borderRadius: '999px',
                padding: '0.55rem 1.15rem',
                cursor: 'pointer',
                fontWeight: '600',
                fontSize: '0.88rem',
              }}
            >
              Entrar
            </button>
          )}
        </div>
      </div>
    </header>
  );
}
