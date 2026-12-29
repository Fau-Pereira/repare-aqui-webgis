from app.models import CategoriaOcorrencia, Secretaria, db

SECRETARIAS_INICIAIS = [
    ("SEMAN", "Secretaria de Manutenção da Cidade", None),
    ("TRANSALVADOR", "Superintendência de Trânsito de Salvador", None),
    ("LIMPURB", "Empresa de Limpeza Urbana de Salvador", None),
    ("DESAL", "Companhia de Desenvolvimento Urbano de Salvador", None),
]

CATEGORIAS_INICIAIS = [
    ("Buraco na via", "SEMAN"),
    ("Semáforo quebrado", "TRANSALVADOR"),
    ("Iluminação pública", "SEMAN"),
    ("Calçada irregular", "SEMAN"),
    ("Entulho na calçada", "LIMPURB"),
    ("Árvore precisando de poda", "LIMPURB"),
    ("Outros", None),
]


def seed_catalogos_iniciais() -> dict[str, int]:
    """Popula de forma idempotente o catálogo inicial de secretarias e categorias."""
    criadas_sec = 0
    mapa_sec: dict[str, Secretaria] = {}

    for sigla, nome, email in SECRETARIAS_INICIAIS:
        sec = Secretaria.query.filter_by(sigla=sigla).first()
        if not sec:
            sec = Secretaria(sigla=sigla, nome=nome, email_contato=email)
            db.session.add(sec)
            criadas_sec += 1
        mapa_sec[sigla] = sec

    db.session.flush()

    criadas_cat = 0
    for nome_cat, sigla_sec in CATEGORIAS_INICIAIS:
        cat = CategoriaOcorrencia.query.filter_by(nome=nome_cat).first()
        if not cat:
            sec_padrao = mapa_sec.get(sigla_sec) if sigla_sec else None
            cat = CategoriaOcorrencia(
                nome=nome_cat,
                ativa=True,
                secretaria_padrao_id=sec_padrao.id if sec_padrao else None,
            )
            db.session.add(cat)
            criadas_cat += 1

    db.session.commit()
    return {"secretarias_criadas": criadas_sec, "categorias_criadas": criadas_cat}
