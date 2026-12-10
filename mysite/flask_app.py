import hmac
import secrets
import math
import os
import re
import sqlite3
import uuid
from datetime import datetime, timezone
from functools import wraps
from zoneinfo import ZoneInfo

from flask import (Flask, Response, flash, redirect, render_template, request,
                   session, url_for)
from werkzeug.utils import secure_filename

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

try:
    from dotenv import find_dotenv, load_dotenv

    load_dotenv(find_dotenv(usecwd=True))
    load_dotenv(os.path.join(BASE_DIR, "..", ".env"))
except ImportError:
    pass

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "troque-esta-chave-em-producao")
app.config["MAX_CONTENT_LENGTH"] = 25 * 1024 * 1024

UPLOAD_SUBPASTAS = {
    "animais": os.path.join("uploads", "animais"),
    "casos": os.path.join("uploads", "casos"),
}
for _sub in UPLOAD_SUBPASTAS.values():
    os.makedirs(os.path.join(BASE_DIR, "static", _sub), exist_ok=True)

EXTENSOES_PERMITIDAS = {"png", "jpg", "jpeg", "webp", "gif"}
MAX_FOTOS_POR_ENVIO = 8

FOTO_PADRAO = {
    "Cão": "https://images.unsplash.com/photo-1543466835-00a7907e9de1?w=500",
    "Gato": "https://images.unsplash.com/photo-1573865526739-10659fec78a5?w=500",
}

ESPECIES = ("Cão", "Gato")
PORTES = ("Pequeno", "Médio", "Grande")
ENERGIAS = ("Baixa", "Média", "Alta")
ESPACOS = ("Apartamento", "Casa com Quintal")
SIM_NAO = ("Sim", "Não")
SOCIAL_ANIMAIS = ("Amigável", "Apenas com outros cães", "Apenas com outros gatos", "Não amigável")
RACA_PADRAO = "SRD / Não informada"

DB_PATH = os.getenv("DATABASE_PATH", os.path.join(BASE_DIR, "adotamatch.db"))
FUSO = ZoneInfo(os.getenv("FUSO_HORARIO", "America/Sao_Paulo"))


def _converter_data(valor):
    dt = datetime.strptime(valor.decode()[:19], "%Y-%m-%d %H:%M:%S")
    return dt.replace(tzinfo=timezone.utc).astimezone(FUSO).replace(tzinfo=None)


sqlite3.register_converter("DATETIME", _converter_data)


def get_db_connection():
    conn = sqlite3.connect(DB_PATH, detect_types=sqlite3.PARSE_DECLTYPES)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def inicializar_banco():
    with open(os.path.join(BASE_DIR, "schema.sql"), encoding="utf-8") as arq:
        script = arq.read()
    conn = get_db_connection()
    try:
        colunas = {c[1] for c in conn.execute("PRAGMA table_info(animais)")}
        if colunas and "adotado" not in colunas:
            conn.execute("ALTER TABLE animais ADD COLUMN adotado INTEGER NOT NULL DEFAULT 0")
            conn.commit()
        conn.executescript(script)
    finally:
        conn.close()


inicializar_banco()


def consultar(sql, params=()):
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        try:
            cursor.execute(sql, params)
            return [dict(linha) for linha in cursor.fetchall()]
        finally:
            cursor.close()
    finally:
        conn.close()


def registrar_log(nome, acao):
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        try:
            cursor.execute(
                "INSERT INTO logs_acesso (nome_usuario, acao) VALUES (?, ?)",
                ((nome or "Anônimo")[:100], acao[:150]),
            )
            conn.commit()
        finally:
            cursor.close()
    finally:
        conn.close()


def requer_admin(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        usuario_ok = os.getenv("ADMIN_USER", "admin")
        senha_ok = os.getenv("ADMIN_PASSWORD", "")
        auth = request.authorization
        if senha_ok and auth and auth.username is not None and auth.password is not None \
                and hmac.compare_digest(auth.username.encode(), usuario_ok.encode()) \
                and hmac.compare_digest(auth.password.encode(), senha_ok.encode()):
            return view(*args, **kwargs)
        return Response(
            "Acesso restrito: informe usuário e senha de administrador.",
            401,
            {"WWW-Authenticate": 'Basic realm="AdotaMatch - Auditoria", charset="UTF-8"'},
        )
    return wrapper


_ASSINATURAS = (
    (b"\x89PNG\r\n\x1a\n", "png"),
    (b"\xff\xd8\xff", "jpeg"),
    (b"GIF87a", "gif"),
    (b"GIF89a", "gif"),
)


def _parece_imagem(arquivo):
    inicio = arquivo.stream.read(12)
    arquivo.stream.seek(0)
    if inicio[:4] == b"RIFF" and inicio[8:12] == b"WEBP":
        return True
    return any(inicio.startswith(sig) for sig, _ in _ASSINATURAS)


def validar_fotos(arquivos):
    enviados = [f for f in arquivos if f and f.filename]
    if len(enviados) > MAX_FOTOS_POR_ENVIO:
        return [], f"Envie no máximo {MAX_FOTOS_POR_ENVIO} fotos por vez."
    for f in enviados:
        ext = f.filename.rsplit(".", 1)[-1].lower() if "." in f.filename else ""
        if ext not in EXTENSOES_PERMITIDAS or not _parece_imagem(f):
            return [], (f"O arquivo '{f.filename}' não é uma imagem aceita "
                        "(use PNG, JPG, JPEG, WEBP ou GIF).")
    return enviados, None


def salvar_fotos(arquivos, tipo):
    subpasta = UPLOAD_SUBPASTAS[tipo]
    caminhos = []
    for f in arquivos:
        ext = f.filename.rsplit(".", 1)[-1].lower()
        seguro = secure_filename(f.filename)
        if not seguro.lower().endswith("." + ext):
            seguro = f"foto.{ext}"
        seguro = seguro[-80:]
        nome = f"{uuid.uuid4().hex}_{seguro}"
        f.save(os.path.join(BASE_DIR, "static", subpasta, nome))
        caminhos.append(f"{subpasta.replace(os.sep, '/')}/{nome}")
    return caminhos


def apagar_fotos(caminhos):
    for c in caminhos:
        try:
            os.remove(os.path.join(BASE_DIR, "static", *c.split("/")))
        except OSError:
            pass


def url_foto(caminho):
    if caminho.startswith(("http://", "https://")):
        return caminho
    return url_for("static", filename=caminho)


def fotos_por_id(tabela, coluna):
    agrupadas = {}
    for linha in consultar(f"SELECT {coluna}, caminho_foto FROM {tabela} ORDER BY id"):
        agrupadas.setdefault(linha[coluna], []).append(url_foto(linha["caminho_foto"]))
    return agrupadas


def buscar_animais(incluir_adotados=False):
    filtro = "" if incluir_adotados else "WHERE adotado = 0 "
    animais = consultar(f"SELECT * FROM animais {filtro}ORDER BY id DESC")
    fotos = fotos_por_id("animais_fotos", "animal_id")
    for a in animais:
        a["fotos"] = fotos.get(a["id"]) or [FOTO_PADRAO.get(a["especie"], FOTO_PADRAO["Cão"])]
    return animais


def buscar_casos():
    casos = consultar("SELECT * FROM casos_rua ORDER BY data_registro DESC")
    fotos = fotos_por_id("casos_fotos", "caso_id")
    return [
        {
            "id": c["id"],
            "titulo": c["titulo"],
            "descricao": c["descricao"],
            "nome_usuario": c["nome_usuario"],
            "lat": float(c["latitude"]),
            "lng": float(c["longitude"]),
            "data": c["data_registro"].strftime("%d/%m/%Y %H:%M") if c["data_registro"] else "",
            "fotos": fotos.get(c["id"], []),
        }
        for c in casos
    ]


def calcular_compatibilidade(animal, pref_porte, pref_energia, pref_espaco, pref_criancas):
    pontos = 0
    if animal["porte"] == pref_porte:
        pontos += 25
    if animal["energia"] == pref_energia:
        pontos += 25
    if animal["espaco_minimo"] == pref_espaco or pref_espaco == "Casa com Quintal":
        pontos += 25
    if animal["social_criancas"] == pref_criancas or pref_criancas == "Não":
        pontos += 25
    return pontos


def cpf_valido(cpf):
    if len(cpf) != 11 or cpf == cpf[0] * 11:
        return False
    for t in (9, 10):
        soma = sum(int(cpf[i]) * (t + 1 - i) for i in range(t))
        if (soma * 10 % 11) % 10 != int(cpf[t]):
            return False
    return True


def coordenada(valor, limite):
    try:
        v = float(valor)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) and -limite <= v <= limite else None


@app.after_request
def cabecalhos_seguranca(resp):
    resp.headers.setdefault("X-Content-Type-Options", "nosniff")
    return resp


@app.errorhandler(413)
def arquivo_grande(_erro):
    flash("As fotos enviadas passam do limite de 25 MB no total. Envie imagens menores.", "danger")
    return redirect(url_for("index"))


@app.route("/", methods=["GET", "POST"])
def index():
    animais = buscar_animais()
    resultados = None
    nome_adotante = None
    especie_busca = None

    if request.method == "POST" and "buscar_match" in request.form:
        nome_adotante = request.form.get("nome_adotante", "").strip()
        especie_busca = request.form.get("especie", "")
        pref_porte = request.form.get("porte", "")
        pref_energia = request.form.get("energia", "")
        pref_espaco = request.form.get("espaco", "")
        pref_criancas = request.form.get("criancas", "")

        if not nome_adotante or especie_busca not in ESPECIES or pref_porte not in PORTES \
                or pref_energia not in ENERGIAS or pref_espaco not in ESPACOS \
                or pref_criancas not in SIM_NAO:
            flash("Preencha todos os campos da busca de Match.", "warning")
            return redirect(url_for("index") + "#match")

        registrar_log(
            nome_adotante,
            f"Realizou busca de Match (Espécie: {especie_busca}, Porte: {pref_porte}, "
            f"Espaço: {pref_espaco})",
        )

        resultados_match = []
        for animal in animais:
            if animal["especie"] != especie_busca:
                continue
            item = dict(animal)
            item["compatibilidade"] = calcular_compatibilidade(
                animal, pref_porte, pref_energia, pref_espaco, pref_criancas
            )
            resultados_match.append(item)
        resultados_match.sort(key=lambda a: a["compatibilidade"], reverse=True)
        resultados = resultados_match

    return render_template(
        "index.html",
        animais=animais,
        resultados=resultados,
        nome_adotante=nome_adotante,
        especie_busca=especie_busca,
        casos=buscar_casos(),
        google_forms_url=os.getenv("GOOGLE_FORMS_URL", ""),
        opcoes={
            "especies": ESPECIES, "portes": PORTES, "energias": ENERGIAS,
            "espacos": ESPACOS, "sim_nao": SIM_NAO, "social_animais": SOCIAL_ANIMAIS,
        },
    )


@app.route("/cadastrar_animal", methods=["POST"])
@app.route("/cadastrar_cao", methods=["POST"])
def cadastrar_animal():
    f = request.form
    nome_doador = f.get("nome_doador", "").strip()
    nome_animal = (f.get("nome_animal") or f.get("nome_cao") or "").strip()
    especie = f.get("especie", "")
    raca = f.get("raca", "").strip() or RACA_PADRAO
    porte = f.get("porte", "")
    energia = f.get("energia", "")
    espaco_minimo = f.get("espaco_minimo", "")
    social_criancas = f.get("social_criancas", "")
    social_animais = f.get("social_animais", "")
    descricao = f.get("descricao", "").strip()
    whatsapp = re.sub(r"\D", "", f.get("whatsapp", ""))

    if not nome_doador or not nome_animal or especie not in ESPECIES or porte not in PORTES \
            or energia not in ENERGIAS or espaco_minimo not in ESPACOS \
            or social_criancas not in SIM_NAO or social_animais not in SOCIAL_ANIMAIS \
            or not (10 <= len(whatsapp) <= 15):
        flash("Não foi possível cadastrar: confira os campos obrigatórios e o WhatsApp "
              "(somente números com DDI+DDD, ex: 5511999999999).", "danger")
        return redirect(url_for("index") + "#doacao")

    fotos, erro = validar_fotos(request.files.getlist("fotos"))
    if erro:
        flash(erro, "danger")
        return redirect(url_for("index") + "#doacao")

    caminhos = []
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        try:
            cursor.execute(
                "INSERT INTO animais (nome, especie, raca, porte, energia, espaco_minimo, "
                "social_criancas, social_animais, descricao, whatsapp_doador) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (nome_animal[:100], especie, raca[:100], porte, energia, espaco_minimo,
                 social_criancas, social_animais, descricao, whatsapp),
            )
            animal_id = cursor.lastrowid
            caminhos = salvar_fotos(fotos, "animais")
            cursor.executemany(
                "INSERT INTO animais_fotos (animal_id, caminho_foto) VALUES (?, ?)",
                [(animal_id, c) for c in caminhos],
            )
            conn.commit()
        except Exception:
            conn.rollback()
            apagar_fotos(caminhos)
            raise
        finally:
            cursor.close()
    finally:
        conn.close()

    registrar_log(nome_doador, f"Cadastrou o animal '{nome_animal[:100]}' ({especie}) para doação")
    flash(f"{nome_animal} foi cadastrado(a) para adoção. Obrigado!", "success")
    return redirect(url_for("index") + "#galeria")


@app.route("/cadastrar_caso", methods=["POST"])
def cadastrar_caso():
    f = request.form
    nome_usuario = f.get("nome_usuario", "").strip()
    cpf = re.sub(r"\D", "", f.get("cpf", ""))
    titulo = f.get("titulo", "").strip()
    descricao = f.get("descricao", "").strip()
    latitude = coordenada(f.get("latitude"), 90)
    longitude = coordenada(f.get("longitude"), 180)

    if not nome_usuario or not titulo or not descricao:
        flash("Preencha seu nome, o título e a descrição do caso.", "danger")
        return redirect(url_for("index") + "#mapa")
    if not cpf_valido(cpf):
        flash("CPF inválido. Confira os números digitados.", "danger")
        return redirect(url_for("index") + "#mapa")
    if latitude is None or longitude is None:
        flash("Clique no mapa para marcar a localização do animal antes de enviar.", "danger")
        return redirect(url_for("index") + "#mapa")

    fotos, erro = validar_fotos(request.files.getlist("fotos"))
    if erro:
        flash(erro, "danger")
        return redirect(url_for("index") + "#mapa")

    caminhos = []
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        try:
            cursor.execute(
                "INSERT INTO casos_rua (nome_usuario, cpf, titulo, descricao, latitude, longitude) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (nome_usuario[:100], cpf, titulo[:150], descricao, round(latitude, 7), round(longitude, 7)),
            )
            caso_id = cursor.lastrowid
            caminhos = salvar_fotos(fotos, "casos")
            cursor.executemany(
                "INSERT INTO casos_fotos (caso_id, caminho_foto) VALUES (?, ?)",
                [(caso_id, c) for c in caminhos],
            )
            conn.commit()
        except Exception:
            conn.rollback()
            apagar_fotos(caminhos)
            raise
        finally:
            cursor.close()
    finally:
        conn.close()

    registrar_log(nome_usuario, f"Reportou caso no mapa: '{titulo}'")
    flash("Caso adicionado ao mapa. Obrigado por ajudar!", "success")
    return redirect(url_for("index") + "#mapa")


def token_csrf():
    if "csrf" not in session:
        session["csrf"] = secrets.token_hex(16)
    return session["csrf"]


def csrf_ok():
    enviado = request.form.get("csrf", "")
    return bool(enviado) and hmac.compare_digest(enviado, session.get("csrf", ""))


def caminhos_locais(tabela, coluna, id_pai):
    linhas = consultar(f"SELECT caminho_foto FROM {tabela} WHERE {coluna} = ?", (id_pai,))
    return [l["caminho_foto"] for l in linhas
            if not l["caminho_foto"].startswith(("http://", "https://"))]


def executar(sql, params=()):
    conn = get_db_connection()
    try:
        alteradas = conn.execute(sql, params).rowcount
        conn.commit()
        return alteradas
    finally:
        conn.close()


@app.route("/admin", methods=["GET"])
@requer_admin
def admin():
    return render_template(
        "admin.html",
        animais=buscar_animais(incluir_adotados=True),
        casos=buscar_casos(),
        csrf=token_csrf(),
    )


@app.route("/admin/animal/<int:animal_id>/adotado", methods=["POST"])
@requer_admin
def admin_alternar_adotado(animal_id):
    if not csrf_ok():
        flash("Sessão expirada. Tente de novo.", "danger")
        return redirect(url_for("admin"))
    animal = consultar("SELECT nome, adotado FROM animais WHERE id = ?", (animal_id,))
    if animal:
        novo = 0 if animal[0]["adotado"] else 1
        executar("UPDATE animais SET adotado = ? WHERE id = ?", (novo, animal_id))
        acao = "Marcou como adotado" if novo else "Voltou para adoção"
        registrar_log(request.authorization.username, f"{acao}: '{animal[0]['nome']}'")
        flash(f"{animal[0]['nome']}: {acao.lower()}.", "success")
    return redirect(url_for("admin") + "#animais")


@app.route("/admin/animal/<int:animal_id>/remover", methods=["POST"])
@requer_admin
def admin_remover_animal(animal_id):
    if not csrf_ok():
        flash("Sessão expirada. Tente de novo.", "danger")
        return redirect(url_for("admin"))
    animal = consultar("SELECT nome FROM animais WHERE id = ?", (animal_id,))
    if animal:
        fotos = caminhos_locais("animais_fotos", "animal_id", animal_id)
        executar("DELETE FROM animais WHERE id = ?", (animal_id,))
        apagar_fotos(fotos)
        registrar_log(request.authorization.username, f"Removeu o animal '{animal[0]['nome']}'")
        flash(f"{animal[0]['nome']} foi removido(a).", "success")
    return redirect(url_for("admin") + "#animais")


@app.route("/admin/caso/<int:caso_id>/remover", methods=["POST"])
@requer_admin
def admin_remover_caso(caso_id):
    if not csrf_ok():
        flash("Sessão expirada. Tente de novo.", "danger")
        return redirect(url_for("admin"))
    caso = consultar("SELECT titulo FROM casos_rua WHERE id = ?", (caso_id,))
    if caso:
        fotos = caminhos_locais("casos_fotos", "caso_id", caso_id)
        executar("DELETE FROM casos_rua WHERE id = ?", (caso_id,))
        apagar_fotos(fotos)
        registrar_log(request.authorization.username, f"Removeu o caso '{caso[0]['titulo'][:100]}'")
        flash("Caso removido do mapa.", "success")
    return redirect(url_for("admin") + "#casos")


@app.route("/admin_logs", methods=["GET"])
@requer_admin
def admin_logs():
    logs = consultar("SELECT * FROM logs_acesso ORDER BY data_hora_acesso DESC, id DESC")
    return render_template("logs.html", logs=logs)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
