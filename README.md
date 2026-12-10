# AdotaMatch Comunitário

Plataforma web para adoção responsável de cães e gatos e para o registro comunitário de animais de rua que precisam de ajuda.

**Site no ar:** https://brunomkads.pythonanywhere.com

## Sobre o projeto

O AdotaMatch aproxima quem quer adotar de quem precisa doar um animal. O adotante informa como é a sua rotina (espaço em casa, presença de crianças, nível de energia e porte desejados) e o site calcula a compatibilidade com cada animal disponível. Além disso, qualquer pessoa pode marcar no mapa um animal de rua que esteja ferido ou abandonado, para que a comunidade e os protetores locais saibam onde agir.

### Relação com os ODS da ONU

- **ODS 11 – Cidades e comunidades sustentáveis:** o mapa comunitário de alertas usa a participação dos moradores para mapear animais em situação de rua, o que ajuda no cuidado com o espaço urbano e na saúde pública.
- **ODS 15 – Vida terrestre:** o projeto incentiva a adoção responsável e o resgate de animais abandonados, o que contribui para o bem-estar animal e para combater o abandono.

## Funcionalidades

- **Match de adoção:** o adotante preenche um formulário e recebe os animais ordenados por compatibilidade (0 a 100%).
- **Cadastro para doação:** cadastro de cães e gatos com fotos, características e WhatsApp do doador.
- **Galeria:** lista dos animais disponíveis, com link direto para o WhatsApp do doador.
- **Mapa comunitário:** registro de casos de animais de rua com localização no mapa (Leaflet + OpenStreetMap), descrição e fotos. O CPF de quem registra é validado e não aparece no site.
- **Administração (`/admin`):** área protegida por senha para marcar animais como adotados, remover animais e remover casos do mapa.
- **Auditoria (`/admin_logs`):** registro das ações feitas no site (buscas, cadastros e ações de administração), com data e hora.
- **Avaliação:** banner com link para um formulário de avaliação do site (Google Forms).

## Tecnologias

- **Back-end:** Python 3 e Flask
- **Banco de dados:** SQLite
- **Front-end:** HTML, Jinja2, Bootstrap 5, JavaScript e Leaflet
- **Hospedagem:** PythonAnywhere

## Estrutura do repositório

```
.
├── mysite/
│   ├── flask_app.py        # aplicação Flask (rotas, regras e acesso ao banco)
│   ├── schema.sql          # criação das tabelas e dados iniciais
│   ├── requirements.txt    # dependências Python
│   ├── templates/
│   │   ├── index.html      # página principal
│   │   ├── admin.html      # administração
│   │   └── logs.html       # auditoria
│   └── static/uploads/     # fotos enviadas pelos usuários (não versionadas)
├── .env.example            # variáveis de ambiente esperadas
├── .gitignore
└── rodar_local.sh          # script para rodar localmente
```

## Banco de dados

O arquivo `mysite/schema.sql` tem a modelagem completa. Ele é executado automaticamente quando a aplicação inicia e pode ser rodado várias vezes sem duplicar dados.

| Tabela          | Conteúdo                                                          |
|-----------------|-------------------------------------------------------------------|
| `animais`       | animais para adoção (espécie, porte, energia, convívio, contato)  |
| `animais_fotos` | fotos de cada animal                                              |
| `casos_rua`     | casos do mapa comunitário (título, descrição, latitude/longitude) |
| `casos_fotos`   | fotos de cada caso                                                |
| `logs_acesso`   | registro de auditoria das ações                                   |

As tabelas de fotos usam chave estrangeira com `ON DELETE CASCADE`: quando um animal ou caso é removido, as fotos dele também são apagadas.

## Como rodar localmente

Pré-requisito: Python 3.9 ou superior.

```bash
git clone https://github.com/BrunoMachadoK/AdotaMatch.git
cd AdotaMatch
cp .env.example .env        # depois edite o .env com seus valores
./rodar_local.sh
```

O site abre em http://127.0.0.1:5000. O banco `mysite/adotamatch.db` é criado na primeira execução, já com alguns animais de exemplo.

Sem o script (por exemplo, no Windows):

```bash
python -m venv .venv
.venv\Scripts\activate      # no Linux/macOS: source .venv/bin/activate
pip install -r mysite/requirements.txt
cd mysite
python flask_app.py
```

### Variáveis de ambiente

| Variável           | Para que serve                                                    |
|--------------------|-------------------------------------------------------------------|
| `SECRET_KEY`       | chave usada pelo Flask para assinar a sessão                      |
| `ADMIN_USER`       | usuário das páginas `/admin` e `/admin_logs` (padrão: `admin`)    |
| `ADMIN_PASSWORD`   | senha dessas páginas; se ficar vazia, o acesso fica bloqueado     |
| `GOOGLE_FORMS_URL` | link do formulário de avaliação; se ficar vazio, o botão some     |

O arquivo `.env` com os valores reais não faz parte do repositório.
