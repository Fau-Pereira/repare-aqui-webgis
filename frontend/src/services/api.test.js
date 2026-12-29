import { beforeEach, describe, expect, it } from 'vitest';
import {
  limparSessaoCidadao,
  limparSessaoCorporativo,
  obterSessaoCidadao,
  obterSessaoCorporativo,
  salvarSessaoCidadao,
  salvarSessaoCorporativo,
} from './api';

function criarStorageEmMemoria() {
  const store = new Map();
  return {
    getItem: (k) => (store.has(k) ? store.get(k) : null),
    setItem: (k, v) => store.set(k, String(v)),
    removeItem: (k) => store.delete(k),
    clear: () => store.clear(),
  };
}

describe('services/api — gestão segura de sessão', () => {
  beforeEach(() => {
    globalThis.sessionStorage = criarStorageEmMemoria();
    globalThis.localStorage = criarStorageEmMemoria();
  });

  it('salva sessão cidadão sem persistir CPF bruto e limpa legado localStorage', () => {
    localStorage.setItem('usuario', '{"cpf":"12345678901"}');
    salvarSessaoCidadao('jwt-cidadao', {
      id: 'u-1',
      nome: 'Maria',
      email: 'maria@exemplo.com',
      perfil: 'cidadao',
      cpf: '52998224725',
      cpf_mascarado: '***.982.247-**',
    });

    expect(localStorage.getItem('usuario')).toBeNull();
    const sessao = obterSessaoCidadao();
    expect(sessao.token).toBe('jwt-cidadao');
    expect(sessao.usuario.cpf).toBeUndefined();
    expect(sessao.usuario.cpf_mascarado).toBe('***.982.247-**');

    limparSessaoCidadao();
    expect(obterSessaoCidadao()).toBeNull();
  });

  it('rejeita perfil não-corporativo em obterSessaoCorporativo', () => {
    salvarSessaoCorporativo('jwt-fake', { id: 'u-2', nome: 'Cidadao', perfil: 'cidadao' });
    expect(obterSessaoCorporativo()).toBeNull();

    salvarSessaoCorporativo('jwt-corp', { id: 'u-3', nome: 'Gestor', perfil: 'corporativo' });
    expect(obterSessaoCorporativo().usuario.perfil).toBe('corporativo');

    limparSessaoCorporativo();
    expect(obterSessaoCorporativo()).toBeNull();
  });
});
