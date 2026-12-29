import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || '/api';

const KEY_TOKEN_CIDADAO = 'repareaqui_token_cidadao';
const KEY_USER_CIDADAO = 'repareaqui_usuario_cidadao';
const KEY_TOKEN_CORP = 'repareaqui_token_corporativo';
const KEY_USER_CORP = 'repareaqui_usuario_corporativo';

function sanitizarUsuario(usuario) {
  if (!usuario || typeof usuario !== 'object') return null;
  // Garante por defesa em profundidade que CPF bruto nunca seja persistido no navegador
  return {
    id: usuario.id,
    nome: usuario.nome,
    email: usuario.email,
    perfil: usuario.perfil,
    cpf_mascarado: usuario.cpf_mascarado || null,
    autenticado_via: usuario.autenticado_via || null,
  };
}

export function salvarSessaoCidadao(token, usuario) {
  // Remove chaves legadas do localStorage (anteriores ao Horizonte P0)
  localStorage.removeItem('usuario');
  sessionStorage.setItem(KEY_TOKEN_CIDADAO, token);
  sessionStorage.setItem(KEY_USER_CIDADAO, JSON.stringify(sanitizarUsuario(usuario)));
}

export function obterSessaoCidadao() {
  const token = sessionStorage.getItem(KEY_TOKEN_CIDADAO);
  const raw = sessionStorage.getItem(KEY_USER_CIDADAO);
  if (!token || !raw) return null;
  try {
    return { token, usuario: JSON.parse(raw) };
  } catch {
    limparSessaoCidadao();
    return null;
  }
}

export function limparSessaoCidadao() {
  localStorage.removeItem('usuario');
  sessionStorage.removeItem(KEY_TOKEN_CIDADAO);
  sessionStorage.removeItem(KEY_USER_CIDADAO);
}

export function salvarSessaoCorporativo(token, usuario) {
  localStorage.removeItem('usuario_corporativo');
  sessionStorage.setItem(KEY_TOKEN_CORP, token);
  sessionStorage.setItem(KEY_USER_CORP, JSON.stringify(sanitizarUsuario(usuario)));
}

const PERFIS_CORPORATIVOS = ['corporativo', 'admin_central', 'operador_secretaria', 'gestor_regional'];

export function obterSessaoCorporativo() {
  const token = sessionStorage.getItem(KEY_TOKEN_CORP);
  const raw = sessionStorage.getItem(KEY_USER_CORP);
  if (!token || !raw) return null;
  try {
    const usuario = JSON.parse(raw);
    if (!PERFIS_CORPORATIVOS.includes(usuario?.perfil)) {
      limparSessaoCorporativo();
      return null;
    }
    return { token, usuario };
  } catch {
    limparSessaoCorporativo();
    return null;
  }
}

export function limparSessaoCorporativo() {
  localStorage.removeItem('usuario_corporativo');
  sessionStorage.removeItem(KEY_TOKEN_CORP);
  sessionStorage.removeItem(KEY_USER_CORP);
}

export const publicApi = axios.create({
  baseURL: API_BASE_URL,
  timeout: 15000,
});

export const cidadaoApi = axios.create({
  baseURL: API_BASE_URL,
  timeout: 15000,
});

cidadaoApi.interceptors.request.use((config) => {
  const sessao = obterSessaoCidadao();
  if (sessao?.token) {
    config.headers.Authorization = `Bearer ${sessao.token}`;
  }
  return config;
});

export const corporativoApi = axios.create({
  baseURL: API_BASE_URL,
  timeout: 15000,
});

corporativoApi.interceptors.request.use((config) => {
  const sessao = obterSessaoCorporativo();
  if (sessao?.token) {
    config.headers.Authorization = `Bearer ${sessao.token}`;
  }
  return config;
});
