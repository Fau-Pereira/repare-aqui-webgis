import React, { useCallback, useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { MapContainer, TileLayer, Marker, Popup, Circle, ZoomControl, useMapEvents, useMap } from 'react-leaflet';
import 'leaflet/dist/leaflet.css';
import L from 'leaflet';
import icon from 'leaflet/dist/images/marker-icon.png';
import iconShadow from 'leaflet/dist/images/marker-shadow.png';

import { cidadaoApi, publicApi } from '../services/api';
import { useAuth } from '../context/useAuth';
import MapaHeader from '../components/MapaHeader';
import NovaOcorrenciaModal from '../components/NovaOcorrenciaModal';
import Toast from '../components/Toast';

const DefaultIcon = L.icon({
  iconUrl: icon,
  shadowUrl: iconShadow,
  iconSize: [25, 41],
  iconAnchor: [12, 41],
});
L.Marker.prototype.options.icon = DefaultIcon;

const CENTRO_SALVADOR = [-12.9777, -38.5016];
const TILE_URL = import.meta.env.VITE_TILE_URL || 'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png';

function CapturadorDeClique({ aoClicar }) {
  useMapEvents({
    click(evento) {
      aoClicar(evento.latlng);
    },
  });
  return null;
}

function ControladorVisaoMapa({ posicaoUsuario }) {
  const map = useMap();
  useEffect(() => {
    if (map.zoomControl) map.zoomControl.remove();
  }, [map]);

  useEffect(() => {
    if (posicaoUsuario) {
      map.setView([posicaoUsuario.lat, posicaoUsuario.lng], posicaoUsuario.aproximadaPorIp ? 13 : 16);
    }
  }, [posicaoUsuario, map]);

  return null;
}

export default function Mapa() {
  const { usuarioCidadao, logoutCidadao } = useAuth();
  const [ocorrencias, setOcorrencias] = useState([]);
  const [categorias, setCategorias] = useState([]);
  const [modoSelecao, setModoSelecao] = useState(false);
  const [mostrarModal, setMostrarModal] = useState(false);
  const [novaCoordenada, setNovaCoordenada] = useState(null);
  const [menuUsuarioAberto, setMenuUsuarioAberto] = useState(false);
  const [enviando, setEnviando] = useState(false);
  const [notificacao, setNotificacao] = useState(null);
  const [posicaoUsuario, setPosicaoUsuario] = useState(null);
  const [buscandoLocalizacao, setBuscandoLocalizacao] = useState(false);
  const [tipo, setTipo] = useState('Buraco na via');
  const [descricao, setDescricao] = useState('');
  const navigate = useNavigate();

  const exibirNotificacao = useCallback((texto, tipoAlerta = 'sucesso') => {
    setNotificacao({ texto, tipo: tipoAlerta });
  }, []);

  const carregarDadosDoUsuario = useCallback(async () => {
    if (!usuarioCidadao) return [];
    const res = await cidadaoApi.get('/cidadao/minhas-ocorrencias');
    return res.data;
  }, [usuarioCidadao]);

  const buscarDados = useCallback(async () => {
    if (!usuarioCidadao) {
      setOcorrencias([]);
      return;
    }
    try {
      const lista = await carregarDadosDoUsuario();
      setOcorrencias(lista);
    } catch (error) {
      if (error.response?.status === 401) {
        logoutCidadao();
        setOcorrencias([]);
        exibirNotificacao('Sessão expirada. Faça login novamente.', 'erro');
      }
    }
  }, [usuarioCidadao, carregarDadosDoUsuario, logoutCidadao, exibirNotificacao]);

  useEffect(() => {
    let ativo = true;

    if (usuarioCidadao) {
      carregarDadosDoUsuario()
        .then((lista) => {
          if (ativo) setOcorrencias(lista);
        })
        .catch((error) => {
          if (!ativo) return;
          if (error.response?.status === 401) {
            logoutCidadao();
            setOcorrencias([]);
            exibirNotificacao('Sessão expirada. Faça login novamente.', 'erro');
          }
        });
    }

    publicApi.get('/cidadao/categorias')
      .then((res) => {
        if (ativo && Array.isArray(res.data) && res.data.length > 0) {
          setCategorias(res.data);
          setTipo(res.data[0].nome);
        }
      })
      .catch(() => {});

    return () => {
      ativo = false;
    };
  }, [usuarioCidadao, carregarDadosDoUsuario, logoutCidadao, exibirNotificacao]);

  useEffect(() => {
    const aoPressionarTecla = (e) => {
      if (e.key === 'Escape') {
        setModoSelecao(false);
        setMostrarModal(false);
        setMenuUsuarioAberto(false);
      }
    };
    window.addEventListener('keydown', aoPressionarTecla);
    return () => window.removeEventListener('keydown', aoPressionarTecla);
  }, []);

  const localizarUsuario = () => {
    setBuscandoLocalizacao(true);

    const usarFallbackPorIP = async () => {
      const consentiu = window.confirm(
        'Não foi possível obter sua localização pelo navegador. Deseja consultar uma localização aproximada pela rede (envia seu endereço IP ao serviço externo ipapi.co)?'
      );
      if (!consentiu) {
        setBuscandoLocalizacao(false);
        exibirNotificacao('Consulta externa por IP cancelada.', 'erro');
        return;
      }
      try {
        const res = await fetch('https://ipapi.co/json/');
        const dadosIp = await res.json();
        if (dadosIp?.latitude && dadosIp?.longitude) {
          setPosicaoUsuario({ lat: dadosIp.latitude, lng: dadosIp.longitude, precisao: null, aproximadaPorIp: true });
          exibirNotificacao('Localização aproximada (cidade/provedor) obtida via IP.');
        } else {
          exibirNotificacao('Não foi possível obter sua localização atual.', 'erro');
        }
      } catch {
        exibirNotificacao('Não foi possível obter sua localização atual.', 'erro');
      } finally {
        setBuscandoLocalizacao(false);
      }
    };

    if (!navigator.geolocation) {
      usarFallbackPorIP();
      return;
    }

    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setPosicaoUsuario({
          lat: pos.coords.latitude,
          lng: pos.coords.longitude,
          precisao: pos.coords.accuracy || 100,
          aproximadaPorIp: false,
        });
        setBuscandoLocalizacao(false);
        exibirNotificacao('Mapa centralizado na sua localização!');
      },
      () => usarFallbackPorIP(),
      { enableHighAccuracy: false, timeout: 6000, maximumAge: 60000 }
    );
  };

  const iniciarSelecaoProblema = () => {
    if (!usuarioCidadao) {
      exibirNotificacao('Faça login para registrar uma solicitação.', 'erro');
      navigate('/login');
      return;
    }
    setModoSelecao(true);
  };

  const lidarComCliqueNoMapa = (latlng) => {
    if (modoSelecao) {
      setNovaCoordenada(latlng);
      setMostrarModal(true);
      setModoSelecao(false);
    }
  };

  const enviarOcorrencia = async (e) => {
    e.preventDefault();
    if (enviando) return;
    setEnviando(true);
    try {
      const res = await cidadaoApi.post('/cidadao/registrar', {
        tipo,
        descricao,
        latitude: novaCoordenada.lat,
        longitude: novaCoordenada.lng,
      });
      setMostrarModal(false);
      setDescricao('');
      buscarDados();
      exibirNotificacao(`Ocorrência registrada! Protocolo: ${res.data.protocolo || 'Gerado'}`);
    } catch (error) {
      if (error.response?.status === 401) {
        logoutCidadao();
        setMostrarModal(false);
        navigate('/login');
        return;
      }
      exibirNotificacao(error.response?.data?.erro || 'Erro ao registrar a ocorrência.', 'erro');
    } finally {
      setEnviando(false);
    }
  };

  const fonte = "'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif";

  return (
    <div style={{ height: '100vh', width: '100vw', position: 'relative', overflow: 'hidden', fontFamily: fonte }}>
      <style>{'.leaflet-top.leaflet-left .leaflet-control-zoom { display: none !important; }'}</style>

      <MapaHeader
        usuarioLogado={usuarioCidadao}
        totalRegistros={ocorrencias.length}
        menuUsuarioAberto={menuUsuarioAberto}
        setMenuUsuarioAberto={setMenuUsuarioAberto}
        irParaSolicitacoes={() => navigate('/minhas-solicitacoes')}
        irParaLogin={() => navigate('/login')}
        aoSair={() => {
          logoutCidadao();
          setOcorrencias([]);
          navigate('/login');
        }}
      />

      <Toast notificacao={notificacao} aoFechar={() => setNotificacao(null)} duracaoMs={4500} />

      {modoSelecao && (
        <div
          style={{
            position: 'absolute',
            top: '82px',
            left: '50%',
            transform: 'translateX(-50%)',
            background: 'rgba(255, 255, 255, 0.96)',
            color: '#0f172a',
            border: '2px solid #004aad',
            padding: '10px 18px',
            borderRadius: '999px',
            zIndex: 1000,
            fontWeight: '600',
            fontSize: '0.9rem',
            display: 'flex',
            alignItems: 'center',
            gap: '12px',
          }}
        >
          <span>📍 Toque no ponto do mapa onde está o problema</span>
          <button
            type="button"
            onClick={() => setModoSelecao(false)}
            style={{ background: '#f1f5f9', color: '#475569', border: 'none', borderRadius: '999px', padding: '5px 12px', cursor: 'pointer', fontWeight: '700', fontSize: '0.78rem' }}
          >
            ✕ Cancelar
          </button>
        </div>
      )}

      {!mostrarModal && (
        <button
          type="button"
          onClick={localizarUsuario}
          disabled={buscandoLocalizacao}
          style={{
            position: 'absolute',
            bottom: '92px',
            right: '24px',
            zIndex: 1000,
            background: 'rgba(255, 255, 255, 0.95)',
            color: '#1e293b',
            border: '1px solid rgba(226, 232, 240, 0.95)',
            borderRadius: '999px',
            padding: '10px 18px',
            fontWeight: '600',
            fontSize: '0.88rem',
            cursor: 'pointer',
            boxShadow: '0 8px 24px rgba(15, 23, 42, 0.12)',
          }}
        >
          {buscandoLocalizacao ? '⏳ Localizando...' : '📍 Minha Localização'}
        </button>
      )}

      <MapContainer center={CENTRO_SALVADOR} zoom={13} zoomControl={false} style={{ height: '100vh', width: '100vw' }}>
        <ZoomControl position="bottomleft" />
        <TileLayer url={TILE_URL} attribution="&copy; OpenStreetMap contributors" />
        <CapturadorDeClique aoClicar={lidarComCliqueNoMapa} />
        <ControladorVisaoMapa posicaoUsuario={posicaoUsuario} />

        {posicaoUsuario && (
          <>
            {!posicaoUsuario.aproximadaPorIp && posicaoUsuario.precisao && (
              <Circle center={[posicaoUsuario.lat, posicaoUsuario.lng]} radius={posicaoUsuario.precisao} />
            )}
            <Marker position={[posicaoUsuario.lat, posicaoUsuario.lng]}>
              <Popup>
                <strong>
                  {posicaoUsuario.aproximadaPorIp
                    ? 'Localização aproximada via IP (cidade/provedor)'
                    : 'Você está aqui!'}
                </strong>
              </Popup>
            </Marker>
          </>
        )}

        {ocorrencias.map((occ) => (
          <Marker key={occ.id} position={[occ.latitude, occ.longitude]}>
            <Popup>
              <div style={{ fontFamily: fonte, minWidth: '180px' }}>
                <strong style={{ color: '#004aad', fontSize: '0.98rem', display: 'block', marginBottom: '4px' }}>
                  {occ.tipo}
                </strong>
                <p style={{ margin: '0.4rem 0', color: '#334155', fontSize: '0.88rem' }}>{occ.descricao}</p>
                <div style={{ fontSize: '0.78rem', color: '#64748b', borderTop: '1px solid #f1f5f9', paddingTop: '6px' }}>
                  <div><strong>Protocolo:</strong> {occ.protocolo}</div>
                  <div><strong>Status:</strong> {occ.status}</div>
                </div>
              </div>
            </Popup>
          </Marker>
        ))}
      </MapContainer>

      {!modoSelecao && !mostrarModal && (
        <button
          type="button"
          onClick={iniciarSelecaoProblema}
          style={{
            position: 'absolute',
            bottom: '28px',
            right: '24px',
            zIndex: 1000,
            background: 'linear-gradient(135deg, #004aad 0%, #003580 100%)',
            color: 'white',
            border: 'none',
            borderRadius: '999px',
            padding: '0 22px',
            height: '50px',
            fontSize: '0.92rem',
            fontWeight: '600',
            cursor: 'pointer',
            boxShadow: '0 10px 25px rgba(0, 74, 173, 0.35)',
          }}
        >
          + Reportar Problema
        </button>
      )}

      <NovaOcorrenciaModal
        aberto={mostrarModal}
        coordenada={novaCoordenada}
        categorias={categorias}
        tipo={tipo}
        setTipo={setTipo}
        descricao={descricao}
        setDescricao={setDescricao}
        enviando={enviando}
        aoCancelar={() => setMostrarModal(false)}
        aoEnviar={enviarOcorrencia}
      />
    </div>
  );
}
