from sqlalchemy import text
from werkzeug.security import generate_password_hash
from app import create_app, db
# Importamos os modelos para o SQLAlchemy reconhecê-los antes de criar as tabelas
from app.models import Usuario, Secretaria, Ocorrencia, HistoricoStatus

app = create_app()

if __name__ == '__main__':
    # Cria as tabelas automaticamente no banco se elas não existirem
    with app.app_context():
        db.create_all()
        # Garante que a coluna senha_hash exista caso a tabela usuarios tenha sido criada antes
        try:
            db.session.execute(text("ALTER TABLE usuarios ADD COLUMN IF NOT EXISTS senha_hash VARCHAR(255)"))
            db.session.commit()
        except Exception:
            db.session.rollback()

        # Cria usuário gestor corporativo padrão se ainda não existir
        gestor_padrao = Usuario.query.filter_by(email='admin@salvador.ba.gov.br').first()
        if not gestor_padrao:
            gestor_padrao = Usuario(
                nome_completo='Gestor Municipal',
                email='admin@salvador.ba.gov.br',
                senha_hash=generate_password_hash('admin123'),
                tipo_perfil='corporativo'
            )
            db.session.add(gestor_padrao)
            db.session.commit()
            print("👤 Usuário corporativo padrão criado (admin@salvador.ba.gov.br / senha: admin123)")

        print("✅ Tabelas verificadas/criadas com sucesso!")
        
    app.run(debug=True, host='0.0.0.0', port=5000)