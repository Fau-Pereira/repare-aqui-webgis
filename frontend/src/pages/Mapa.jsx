import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { MapContainer, TileLayer, Marker, Popup, Circle, ZoomControl, useMapEvents, useMap } from 'react-leaflet';
import axios from 'axios';
import 'leaflet/dist/leaflet.css';

import L from 'leaflet';
import icon from 'leaflet/dist/images/marker-icon.png';
import iconShadow from 'leaflet/dist/images/marker-shadow.png';

let DefaultIcon = L.icon({
    iconUrl: icon,
    shadowUrl: iconShadow,
    iconSize: [25, 41],
    iconAnchor: [12, 41]
});
L.Marker.prototype.options.icon = DefaultIcon;

// Sub-componente para escutar os cliques no mapa
function CapturadorDeClique({ aoClicar }) {
  useMapEvents({
    click(evento) {
      aoClicar(evento.latlng);
    },
  });
  return null;
}

// Sub-componente para centralizar o mapa e remover controle de zoom superior duplicado
function ControladorVisaoMapa({ posicaoUsuario }) {
  const map = useMap();
  useEffect(() => {
    if (map.zoomControl) {
      map.zoomControl.remove();
    }
  }, [map]);

  useEffect(() => {
    if (posicaoUsuario) {
      map.setView([posicaoUsuario.lat, posicaoUsuario.lng], 16);
    }
  }, [posicaoUsuario, map]);
  return null;
}

export default function Mapa() {
  const [ocorrencias, setOcorrencias] = useState([]);
  const [modoSelecao, setModoSelecao] = useState(false);
  const [mostrarModal, setMostrarModal] = useState(false);
  const [novaCoordenada, setNovaCoordenada] = useState(null);
  const [usuarioLogado, setUsuarioLogado] = useState(null);
  const [menuUsuarioAberto, setMenuUsuarioAberto] = useState(false);
  const [enviando, setEnviando] = useState(false);
  const [notificacao, setNotificacao] = useState(null);
  const [posicaoUsuario, setPosicaoUsuario] = useState(null);
  const [buscandoLocalizacao, setBuscandoLocalizacao] = useState(false);
  const navigate = useNavigate();
  
  // Estados para o formulário
  const [tipo, setTipo] = useState('Buraco na via');
  const [descricao, setDescricao] = useState('');

  const exibirNotificacao = (texto, tipoAlerta = 'sucesso') => {
    setNotificacao({ texto, tipoAlerta });
    setTimeout(() => setNotificacao(null), 4500);
  };

  // Busca os dados ao carregar
  const buscarDados = async () => {
    try {
      const res = await axios.get('/api/cidadao/ocorrencias');
      setOcorrencias(res.data);
    } catch (error) {
      console.error("Erro ao buscar as ocorrências:", error);
    }
  };

  useEffect(() => {
    const dadosSalvos = localStorage.getItem('usuario');
    if (dadosSalvos) {
      try {
        setUsuarioLogado(JSON.parse(dadosSalvos));
      } catch (e) {
        console.error("Erro ao ler dados do usuário:", e);
      }
    }
    buscarDados();
  }, []);

  // Permite cancelar o modo de seleção ou modal com a tecla ESC (Heurística #3)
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
      try {
        const res = await fetch('https://ipapi.co/json/');
        const dadosIp = await res.json();
        if (dadosIp && dadosIp.latitude && dadosIp.longitude) {
          setPosicaoUsuario({
            lat: dadosIp.latitude,
            lng: dadosIp.longitude,
            precisao: 500
          });
          exibirNotificacao('Localização aproximada obtida via rede.', 'sucesso');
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
          precisao: pos.coords.accuracy || 100
        });
        setBuscandoLocalizacao(false);
        exibirNotificacao('Mapa centralizado na sua localização!', 'sucesso');
      },
      () => {
        // Fallback automático caso o PC/Linux não tenha serviço de GPS ativo
        usarFallbackPorIP();
      },
      { enableHighAccuracy: false, timeout: 6000, maximumAge: 60000 }
    );
  };

  const sairDaConta = () => {
    localStorage.removeItem('usuario');
    navigate('/login');
  };

  const lidarComCliqueNoMapa = (latlng) => {
    if (modoSelecao) {
      setNovaCoordenada(latlng);
      setMostrarModal(true);
      setModoSelecao(false); // Desliga o modo de seleção
    }
  };

  const enviarOcorrencia = async (e) => {
    e.preventDefault();
    if (enviando) return;
    setEnviando(true);

    try {
      const res = await axios.post('/api/cidadao/registrar', {
        tipo,
        descricao,
        latitude: novaCoordenada.lat,
        longitude: novaCoordenada.lng,
        usuario_id: usuarioLogado?.id
      });
      
      // Limpa e fecha o modal
      setMostrarModal(false);
      setDescricao('');
      
      // Atualiza os marcadores na tela
      buscarDados();
      exibirNotificacao(
        `Ocorrência registrada! Protocolo: ${res.data.protocolo || 'Gerado'}`,
        'sucesso'
      );
      
    } catch (error) {
      exibirNotificacao(
        error.response?.data?.erro || 'Erro ao registrar a ocorrência. Tente novamente.',
        'erro'
      );
    } finally {
      setEnviando(false);
    }
  };

  const centroSalvador = [-12.9777, -38.5016];
  const fonteModerna = "'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif";

  // Filtra apenas os registros cadastrados pelo usuário logado
  const registrosDoUsuario = usuarioLogado
    ? ocorrencias.filter((occ) => occ.usuario_id === usuarioLogado.id)
    : [];

  return (
    <div style={{ height: '100vh', width: '100vw', position: 'relative', overflow: 'hidden', fontFamily: fonteModerna }}>
      {/* Garante que o controle de zoom padrão superior esquerdo nunca fique duplicado */}
      <style>{`
        .leaflet-top.leaflet-left .leaflet-control-zoom {
          display: none !important;
        }
      `}</style>
      
      {/* Menu Superior Flutuante Estilo WebGIS SEDUR Salvador */}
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
          pointerEvents: 'none' // Permite clicar no mapa nos espaços vazios se houver
        }}
      >
        {/* Bloco Esquerdo: Marca e Subtítulo Institucional */}
        <div
          style={{
            pointerEvents: 'auto',
            background: 'rgba(255, 255, 255, 0.92)',
            backdropFilter: 'blur(12px)',
            WebkitBackdropFilter: 'blur(12px)',
            border: '1px solid rgba(226, 232, 240, 0.9)',
            borderRadius: '14px',
            padding: '0.6rem 1.1rem',
            boxShadow: '0 8px 24px rgba(15, 23, 42, 0.08)',
            display: 'flex',
            alignItems: 'center',
            gap: '0.85rem'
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
              boxShadow: '0 2px 8px rgba(0, 74, 173, 0.25)'
            }}
          >
            R
          </div>
          <div>
            <div style={{ display: 'flex', alignItems: 'center' }}>
              <span style={{ fontWeight: '800', fontSize: '1.05rem', color: '#0f172a', letterSpacing: '-0.3px' }}>
                RepareAqui
              </span>
            </div>
            <span style={{ display: 'block', fontSize: '0.75rem', color: '#64748b', fontWeight: '500' }}>
              Ouvindo Nosso Bairro • Salvador
            </span>
          </div>
        </div>

        {/* Bloco Direito: Contador Minimalista (apenas do usuário) + Menu Flutuante do Usuário */}
        <div
          style={{
            pointerEvents: 'auto',
            display: 'flex',
            alignItems: 'center',
            gap: '0.75rem'
          }}
        >
          {/* Botão informativo de ocorrências cadastradas pelo usuário logado */}
          <button
            type="button"
            onClick={() => navigate('/minhas-solicitacoes')}
            title="Clique para ver suas solicitações"
            style={{
              background: 'rgba(255, 255, 255, 0.92)',
              backdropFilter: 'blur(12px)',
              WebkitBackdropFilter: 'blur(12px)',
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
              cursor: 'pointer'
            }}
          >
            <span style={{ width: '8px', height: '8px', borderRadius: '50%', background: '#004aad', display: 'inline-block' }} />
            <span>{registrosDoUsuario.length} {registrosDoUsuario.length === 1 ? 'registro no mapa' : 'registros no mapa'}</span>
          </button>

          {/* Menu do Usuário */}
          <div style={{ position: 'relative' }}>
            {usuarioLogado ? (
              <>
                <button
                  type="button"
                  onClick={() => setMenuUsuarioAberto(!menuUsuarioAberto)}
                  style={{
                    background: 'rgba(255, 255, 255, 0.95)',
                    backdropFilter: 'blur(12px)',
                    WebkitBackdropFilter: 'blur(12px)',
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
                    transition: 'all 0.2s ease'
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
                      fontSize: '0.8rem'
                    }}
                  >
                    {(usuarioLogado.nome || 'C')[0].toUpperCase()}
                  </span>
                  <strong style={{ fontWeight: '600', color: '#1e293b' }}>{usuarioLogado.nome}</strong>
                  {usuarioLogado.autenticado_via === 'gov.br' && (
                    <span style={{ background: '#1351B4', color: 'white', padding: '2px 7px', borderRadius: '999px', fontSize: '0.68rem', fontWeight: '700' }}>
                      gov.br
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
                      backdropFilter: 'blur(16px)',
                      color: '#1e293b',
                      borderRadius: '14px',
                      border: '1px solid rgba(226, 232, 240, 0.9)',
                      boxShadow: '0 12px 32px rgba(15, 23, 42, 0.14)',
                      minWidth: '220px',
                      padding: '0.4rem',
                      zIndex: 2500,
                      display: 'flex',
                      flexDirection: 'column',
                      gap: '2px'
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
                        navigate('/minhas-solicitacoes');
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
                        display: 'flex',
                        alignItems: 'center',
                        gap: '0.6rem'
                      }}
                    >
                      <span>📋</span> Minhas Solicitações
                    </button>

                    <button
                      type="button"
                      onClick={() => {
                        setMenuUsuarioAberto(false);
                        sairDaConta();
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
                        display: 'flex',
                        alignItems: 'center',
                        gap: '0.6rem'
                      }}
                    >
                      <span>🚪</span> Sair da Conta
                    </button>
                  </div>
                )}
              </>
            ) : (
              <button
                onClick={() => navigate('/login')}
                style={{
                  background: '#004aad',
                  color: 'white',
                  border: 'none',
                  borderRadius: '999px',
                  padding: '0.55rem 1.15rem',
                  cursor: 'pointer',
                  fontWeight: '600',
                  fontSize: '0.88rem',
                  boxShadow: '0 8px 20px rgba(0, 74, 173, 0.25)'
                }}
              >
                Entrar
              </button>
            )}
          </div>
        </div>
      </header>

      {/* Toast de Notificação Flutuante Minimalista */}
      {notificacao && (
        <div
          style={{
            position: 'absolute',
            top: '82px',
            left: '50%',
            transform: 'translateX(-50%)',
            background: notificacao.tipoAlerta === 'erro' ? 'rgba(220, 38, 38, 0.95)' : 'rgba(15, 23, 42, 0.92)',
            backdropFilter: 'blur(8px)',
            color: 'white',
            padding: '10px 20px',
            borderRadius: '999px',
            zIndex: 2200,
            fontWeight: '600',
            fontSize: '0.88rem',
            boxShadow: '0 8px 24px rgba(15, 23, 42, 0.2)'
          }}
        >
          {notificacao.texto}
        </div>
      )}

      {/* Aviso flutuante indicando o modo de seleção com botão de cancelar */}
      {modoSelecao && (
        <div
          style={{
            position: 'absolute',
            top: '82px',
            left: '50%',
            transform: 'translateX(-50%)',
            background: 'rgba(255, 255, 255, 0.96)',
            backdropFilter: 'blur(12px)',
            color: '#0f172a',
            border: '2px solid #004aad',
            padding: '10px 18px',
            borderRadius: '999px',
            zIndex: 1000,
            fontWeight: '600',
            fontSize: '0.9rem',
            boxShadow: '0 10px 30px rgba(15, 23, 42, 0.15)',
            display: 'flex',
            alignItems: 'center',
            gap: '12px'
          }}
        >
          <span>📍 Toque no ponto do mapa onde está o problema</span>
          <button
            type="button"
            onClick={() => setModoSelecao(false)}
            style={{
              background: '#f1f5f9',
              color: '#475569',
              border: 'none',
              borderRadius: '999px',
              padding: '5px 12px',
              cursor: 'pointer',
              fontWeight: '700',
              fontSize: '0.78rem'
            }}
          >
            ✕ Cancelar
          </button>
        </div>
      )}

      {/* Botão de Minha Localização posicionado logo acima do botão de Reportar Problema */}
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
            backdropFilter: 'blur(10px)',
            color: '#1e293b',
            border: '1px solid rgba(226, 232, 240, 0.95)',
            borderRadius: '999px',
            padding: '10px 18px',
            fontWeight: '600',
            fontSize: '0.88rem',
            cursor: 'pointer',
            boxShadow: '0 8px 24px rgba(15, 23, 42, 0.12)',
            display: 'flex',
            alignItems: 'center',
            gap: '6px'
          }}
        >
          {buscandoLocalizacao ? '⏳ Localizando...' : '📍 Minha Localização'}
        </button>
      )}

      {/* Mapa ocupando 100% da Viewport */}
      <MapContainer
        center={centroSalvador}
        zoom={13}
        zoomControl={false}
        style={{ height: '100vh', width: '100vw' }}
      >
        <ZoomControl position="bottomleft" />
        <TileLayer
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          attribution='&copy; OpenStreetMap contributors'
        />
        
        <CapturadorDeClique aoClicar={lidarComCliqueNoMapa} />
        <ControladorVisaoMapa posicaoUsuario={posicaoUsuario} />

        {posicaoUsuario && (
          <>
            <Circle center={[posicaoUsuario.lat, posicaoUsuario.lng]} radius={posicaoUsuario.precisao} />
            <Marker position={[posicaoUsuario.lat, posicaoUsuario.lng]}>
              <Popup>
                <strong>Você está aqui!</strong>
              </Popup>
            </Marker>
          </>
        )}
        
        {registrosDoUsuario.map((occ) => (
          <Marker key={occ.id} position={[occ.latitude, occ.longitude]}>
            <Popup>
              <div style={{ fontFamily: fonteModerna, minWidth: '180px' }}>
                <strong style={{ color: '#004aad', fontSize: '0.98rem', display: 'block', marginBottom: '4px' }}>
                  {occ.tipo}
                </strong>
                <p style={{ margin: '0.4rem 0', color: '#334155', fontSize: '0.88rem', lineHeight: 1.4 }}>
                  {occ.descricao}
                </p>
                <div style={{ fontSize: '0.78rem', color: '#64748b', borderTop: '1px solid #f1f5f9', paddingTop: '6px', marginTop: '6px' }}>
                  <div><strong>Protocolo:</strong> {occ.protocolo}</div>
                  <div><strong>Status:</strong> {occ.status}</div>
                </div>
              </div>
            </Popup>
          </Marker>
        ))}
      </MapContainer>

      {/* Botão de Ação Flutuante Refinado */}
      {!modoSelecao && !mostrarModal && (
        <button 
          onClick={() => setModoSelecao(true)}
          title="Clique para reportar um problema urbano no mapa"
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
            display: 'flex',
            justifyContent: 'center',
            alignItems: 'center',
            gap: '8px'
          }}
        >
          <span style={{ fontSize: '1.25rem', lineHeight: 1 }}>+</span> Reportar Problema
        </button>
      )}

      {/* Janela Modal do Formulário Minimalista */}
      {mostrarModal && (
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
            alignItems: 'center'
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
              border: '1px solid #f1f5f9'
            }}
          >
            <h3 style={{ marginTop: 0, marginBottom: '0.35rem', color: '#0f172a', fontSize: '1.2rem' }}>
              Nova Solicitação Urbana
            </h3>
            {novaCoordenada && (
              <p style={{ margin: '0 0 1.1rem 0', fontSize: '0.8rem', color: '#475569', background: '#f8fafc', padding: '8px 12px', borderRadius: '8px', border: '1px solid #e2e8f0' }}>
                📍 Coordenadas: <strong>{novaCoordenada.lat.toFixed(5)}, {novaCoordenada.lng.toFixed(5)}</strong>
              </p>
            )}
            <form onSubmit={enviarOcorrencia} style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
              
              <div>
                <label style={{ display: 'block', fontWeight: '600', fontSize: '0.88rem', color: '#334155', marginBottom: '6px' }}>
                  Categoria da Ocorrência
                </label>
                <select
                  value={tipo}
                  onChange={(e) => setTipo(e.target.value)}
                  style={{ width: '100%', padding: '10px 12px', borderRadius: '8px', border: '1px solid #cbd5e1', fontSize: '0.92rem', color: '#0f172a', background: '#fff' }}
                >
                  <option value="Buraco na via">Buraco na via</option>
                  <option value="Semáforo quebrado">Semáforo quebrado</option>
                  <option value="Iluminação pública">Iluminação pública queimada</option>
                  <option value="Calçada irregular">Calçada irregular</option>
                  <option value="Entulho na calçada">Entulho na calçada / Acúmulo de lixo</option>
                  <option value="Árvore precisando de poda">Árvore precisando de poda</option>
                  <option value="Outros">Outros</option>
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
                  rows="3"
                  placeholder="Descreva pontos de referência e detalhes do problema..."
                  style={{ width: '100%', padding: '10px 12px', borderRadius: '8px', border: '1px solid #cbd5e1', resize: 'none', boxSizing: 'border-box', fontSize: '0.92rem', fontFamily: fonteModerna }}
                />
              </div>

              <div style={{ display: 'flex', gap: '10px', justifyContent: 'flex-end', marginTop: '6px' }}>
                <button
                  type="button"
                  disabled={enviando}
                  onClick={() => setMostrarModal(false)}
                  style={{ padding: '10px 16px', background: '#f1f5f9', color: '#475569', border: 'none', borderRadius: '8px', cursor: 'pointer', fontWeight: '600', fontSize: '0.9rem' }}
                >
                  Cancelar
                </button>
                <button
                  type="submit"
                  disabled={enviando}
                  style={{ padding: '10px 18px', background: enviando ? '#94a3b8' : '#004aad', color: 'white', border: 'none', borderRadius: '8px', cursor: enviando ? 'not-allowed' : 'pointer', fontWeight: '600', fontSize: '0.9rem', boxShadow: '0 4px 12px rgba(0, 74, 173, 0.25)' }}
                >
                  {enviando ? '⏳ Analisando com IA...' : 'Registrar Solicitação'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}