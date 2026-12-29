import React, { useEffect } from 'react';

export default function Toast({ notificacao, aoFechar, duracaoMs = 4000, posicao = 'top-center' }) {
  useEffect(() => {
    if (!notificacao) return undefined;
    const timer = setTimeout(() => {
      aoFechar();
    }, duracaoMs);
    return () => clearTimeout(timer);
  }, [notificacao, aoFechar, duracaoMs]);

  if (!notificacao) return null;

  const isErro = notificacao.tipo === 'erro';
  const estiloPosicao =
    posicao === 'top-right'
      ? { position: 'fixed', top: '20px', right: '20px', borderRadius: '6px' }
      : { position: 'absolute', top: '82px', left: '50%', transform: 'translateX(-50%)', borderRadius: '999px' };

  return (
    <div
      role="status"
      style={{
        ...estiloPosicao,
        background: isErro ? 'rgba(220, 38, 38, 0.95)' : 'rgba(15, 23, 42, 0.92)',
        backdropFilter: 'blur(8px)',
        color: 'white',
        padding: '10px 20px',
        zIndex: 3000,
        fontWeight: '600',
        fontSize: '0.88rem',
        boxShadow: '0 8px 24px rgba(15, 23, 42, 0.2)',
      }}
    >
      {notificacao.texto}
    </div>
  );
}
