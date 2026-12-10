CREATE TABLE IF NOT EXISTS animais (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    nome             VARCHAR(100) NOT NULL,
    especie          VARCHAR(10)  NOT NULL,
    raca             VARCHAR(100) NOT NULL DEFAULT 'SRD / Não informada',
    porte            VARCHAR(20)  NOT NULL,
    energia          VARCHAR(20)  NOT NULL,
    espaco_minimo    VARCHAR(20)  NOT NULL,
    social_criancas  VARCHAR(10)  NOT NULL,
    social_animais   VARCHAR(30)  NOT NULL,
    descricao        TEXT,
    whatsapp_doador  VARCHAR(20)  NOT NULL,
    adotado          INTEGER NOT NULL DEFAULT 0,
    data_cadastro    DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_animais_especie ON animais (especie);

CREATE TABLE IF NOT EXISTS animais_fotos (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    animal_id     INT NOT NULL,
    caminho_foto  VARCHAR(500) NOT NULL,
    CONSTRAINT fk_animais_fotos_animal FOREIGN KEY (animal_id)
        REFERENCES animais (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS casos_rua (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    nome_usuario   VARCHAR(100) NOT NULL,
    cpf            CHAR(11) NULL,
    titulo         VARCHAR(150) NOT NULL,
    descricao      TEXT NOT NULL,
    latitude       REAL NOT NULL,
    longitude      REAL NOT NULL,
    data_registro  DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS casos_fotos (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    caso_id       INT NOT NULL,
    caminho_foto  VARCHAR(500) NOT NULL,
    CONSTRAINT fk_casos_fotos_caso FOREIGN KEY (caso_id)
        REFERENCES casos_rua (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS logs_acesso (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    nome_usuario      VARCHAR(100) NOT NULL,
    acao              VARCHAR(150) NOT NULL,
    data_hora_acesso  DATETIME DEFAULT CURRENT_TIMESTAMP
);

INSERT INTO animais (nome, especie, raca, porte, energia, espaco_minimo, social_criancas, social_animais, descricao, whatsapp_doador)
SELECT * FROM (
    SELECT 'Thor' AS nome, 'Cão' AS especie, 'SRD (Vira-lata)' AS raca, 'Médio' AS porte, 'Baixa' AS energia,
           'Apartamento' AS espaco_minimo, 'Sim' AS social_criancas, 'Amigável' AS social_animais,
           'Vacinado, castrado e muito calmo. Ideal para ambientes internos.' AS descricao, '5511999999999' AS whatsapp_doador
    UNION ALL
    SELECT 'Mel', 'Cão', 'Shih Tzu', 'Pequeno', 'Média', 'Apartamento', 'Sim', 'Apenas com outros cães',
           'Dócil, brincalhona e adora companhia constante.', '5511999999999'
    UNION ALL
    SELECT 'Max', 'Cão', 'Pastor Alemão', 'Grande', 'Alta', 'Casa com Quintal', 'Sim', 'Apenas com outros cães',
           'Protetor, cheio de energia e precisa de espaço para correr.', '5511999999999'
    UNION ALL
    SELECT 'Luna', 'Gato', 'SRD (Vira-lata)', 'Pequeno', 'Baixa', 'Apartamento', 'Sim', 'Amigável',
           'Castrada e vacinada. Tranquila, gosta de colo e de janelas teladas.', '5511999999999'
    UNION ALL
    SELECT 'Tigrão', 'Gato', 'SRD Tigrado', 'Pequeno', 'Alta', 'Apartamento', 'Não', 'Apenas com outros gatos',
           'Jovem, curioso e muito ativo. Melhor em casa sem crianças pequenas.', '5511999999999'
) AS seed
WHERE NOT EXISTS (SELECT 1 FROM animais);

INSERT INTO animais_fotos (animal_id, caminho_foto)
SELECT a.id, s.url FROM animais a
JOIN (
    SELECT 'Thor' AS nome, 'https://images.unsplash.com/photo-1543466835-00a7907e9de1?w=500' AS url
    UNION ALL SELECT 'Thor',   'https://images.unsplash.com/photo-1587300003388-59208cc962cb?w=500'
    UNION ALL SELECT 'Mel',    'https://images.unsplash.com/photo-1583511655857-d19b40a7a54e?w=500'
    UNION ALL SELECT 'Max',    'https://images.unsplash.com/photo-1552053831-71594a27632d?w=500'
    UNION ALL SELECT 'Luna',   'https://images.unsplash.com/photo-1514888286974-6c03e2ca1dba?w=500'
    UNION ALL SELECT 'Tigrão', 'https://images.unsplash.com/photo-1574158622682-e40e69881006?w=500'
    UNION ALL SELECT 'Tigrão', 'https://images.unsplash.com/photo-1495360010541-f48722b34f7d?w=500'
) AS s ON s.nome = a.nome
WHERE NOT EXISTS (SELECT 1 FROM animais_fotos);

INSERT INTO casos_rua (nome_usuario, titulo, descricao, latitude, longitude)
SELECT * FROM (
    SELECT 'Equipe AdotaMatch' AS nome_usuario,
           'Cão caramelo mancando perto da praça' AS titulo,
           'Cão de porte médio, dócil, mancando da pata traseira. Costuma ficar perto da Praça Saldanha Marinho, em frente às lojas.' AS descricao,
           -29.6847000 AS latitude, -53.8069000 AS longitude
) AS seed
WHERE NOT EXISTS (SELECT 1 FROM casos_rua);
