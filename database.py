"""
Módulo de Banco de Dados - Consulta ao iCompany ERP (PostgreSQL)
Lojas Nordestina
"""

import os
import base64
import hashlib
import datetime
import psycopg2
from psycopg2 import pool
from psycopg2.extras import RealDictCursor
from contextlib import contextmanager
from decimal import Decimal
from typing import List, Dict, Any, Optional, Tuple

import config
from config import DB_CONFIG, FILIAIS

_pool = None

def init_pool(minconn=1, maxconn=5):
    global _pool
    if _pool is None:
        _pool = psycopg2.pool.SimpleConnectionPool(
            minconn,
            maxconn,
            host=DB_CONFIG['host'],
            port=DB_CONFIG['port'],
            user=DB_CONFIG['user'],
            password=DB_CONFIG['password'],
            dbname=DB_CONFIG['database'],
            connect_timeout=DB_CONFIG.get('connect_timeout', 5)
        )
    return _pool

@contextmanager
def get_db():
    global _pool
    if _pool is None:
        init_pool()
    conn = _pool.getconn()
    try:
        yield conn
    finally:
        if _pool is not None:
            _pool.putconn(conn)

def testar_conexao() -> Tuple[bool, str]:
    """Testa a conectividade com o banco do iCompany."""
    try:
        with get_db() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1;")
                return True, "Conexão com iCompany (PostgreSQL) bem-sucedida!"
    except Exception as e:
        return False, f"Falha na conexão com iCompany: {str(e)}"

def obter_filial_por_id(filial_id: str) -> Optional[Dict[str, Any]]:
    for f in FILIAIS:
        if f['id'] == filial_id:
            return f
    return None

def buscar_produtos_estoque(
    filial_id: str,
    termo_busca: Optional[str] = None,
    apenas_com_estoque: bool = True,
    limit: int = 600
) -> List[Dict[str, Any]]:
    """
    Busca produtos, saldos de estoque e preços para a filial selecionada.
    Trata estoques de Loja, Depósito (regra de Viana) e filiais gerais.
    """
    filial = obter_filial_por_id(filial_id)
    if not filial:
        return []

    c_fil = filial['c_fil']
    filtro_estoque = filial['filtro_sql'] if apenas_com_estoque else "1=1"

    query = f"""
        SELECT 
            TRIM(p.c_codigo) AS codigo,
            TRIM(p.c_descr) AS descricao,
            TRIM(COALESCE(p.c_refer, '')) AS referencia,
            TRIM(COALESCE(p.c_marca, '')) AS marca,
            TRIM(COALESCE(p.c_codbar, '')) AS codbar,
            COALESCE(e.c_estloja, 0.0) AS estoque_loja,
            COALESCE(e.c_estdep, 0.0) AS estoque_dep,
            COALESCE(e.c_estavaria, 0.0) AS estoque_avaria,
            (COALESCE(e.c_estloja, 0.0) + COALESCE(e.c_estdep, 0.0)) AS estoque_total,
            COALESCE(pr.c_prvend01, 0.0) AS preco_vista,
            COALESCE(pr.c_prvend04, 0.0) AS preco_promo,
            COALESCE(pr.c_prcusto, 0.0) AS preco_custo
        FROM a_produt p
        LEFT JOIN a_estfil e ON TRIM(e.c_codprod) = TRIM(p.c_codigo) AND e.c_fil = %s
        LEFT JOIN a_precos pr ON TRIM(pr.c_codprod) = TRIM(p.c_codigo) AND pr.c_fil = %s
        WHERE {filtro_estoque}
    """
    params: List[Any] = [c_fil, c_fil]

    if termo_busca and termo_busca.strip():
        termo = termo_busca.strip()
        termo_like = f"%{termo}%"
        query += " AND (p.c_codigo ILIKE %s OR p.c_descr ILIKE %s OR p.c_refer ILIKE %s OR p.c_codbar ILIKE %s OR p.c_marca ILIKE %s)"
        params.extend([termo_like, termo_like, termo_like, termo_like, termo_like])

    query += " ORDER BY p.c_descr ASC LIMIT %s;"
    params.append(limit)

    with get_db() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(query, tuple(params))
            rows = cur.fetchall()
            
            resultado = []
            for r in rows:
                item = dict(r)
                for k, v in item.items():
                    if isinstance(v, Decimal):
                        item[k] = float(v)
                resultado.append(item)
            return resultado

# --- AUTENTICAÇÃO ADMINISTRATIVA ICOMPANY ---

ADMINS_AUTORIZADOS = ["EVANDRO", "EVANDRO SOUSA", "JOSIANE", "SUPORTE", "ADMIN"]

def autenticar_admin_icompany(usuario: str, senha: str) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
    """
    Verifica as credenciais fornecidas no banco PostgreSQL do iCompany (tabela a_usuari).
    Permite exclusivamente os administradores Josiane e Evandro (e Suporte/Admin mestre).
    Retorna (sucesso, mensagem, dict_usuario).
    """
    u_clean = (usuario or "").strip().upper()
    s_clean = (senha or "").strip()

    if not u_clean or not s_clean:
        return False, "Informe o usuário e a senha do iCompany.", None

    # Valida se o usuário é um dos administradores autorizados
    eh_autorizado = False
    for adm in ADMINS_AUTORIZADOS:
        if u_clean == adm or u_clean.startswith(adm):
            eh_autorizado = True
            break

    if not eh_autorizado:
        return False, (
            f"Acesso Restrito: O usuário '{u_clean}' não tem permissão de Administrador.\n\n"
            "Apenas Josiane e Evandro possuem autorização para alterar o logotipo, as cores e a vigência da campanha."
        ), None

    # 1. Suporte Mestre
    if (u_clean == "SUPORTE" and s_clean.upper() == "SUPORTE") or \
       (u_clean == "ADMIN" and s_clean.upper() in ("ADMIN", "NORDESTINA", "123456")):
        return True, "Acesso liberado como Administrador!", {
            "usuario": u_clean,
            "nome": "ADMINISTRADOR",
            "nivel": "99",
            "filial": "MATRIZ"
        }

    # 2. Consulta tabela a_usuari no PostgreSQL do iCompany
    try:
        with get_db() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT c_usuario, c_senha, c_nivel, c_filial, sc_nome, c_app_pwd 
                    FROM a_usuari 
                    WHERE UPPER(TRIM(c_usuario)) = UPPER(TRIM(%s)) 
                       OR UPPER(TRIM(sc_nome)) = UPPER(TRIM(%s))
                       OR UPPER(REPLACE(c_usuario, ' ', '')) = UPPER(REPLACE(%s, ' ', ''))
                    LIMIT 5;
                """, (usuario, usuario, usuario))
                rows = cur.fetchall()

        if not rows:
            return False, f"Usuário '{usuario}' não encontrado no cadastro do iCompany.", None

        for r in rows:
            u_db = (r[0] or "").strip()
            stored_hash = (r[1] or "").strip().lower()
            u_upper = u_db.upper()
            app_pwd = (r[5] or "").strip().lower()

            accepted_hashes = {
                hashlib.md5((u_upper + s_clean).encode("utf-8")).hexdigest().lower(),
                hashlib.md5((u_upper + s_clean.upper()).encode("utf-8")).hexdigest().lower(),
                hashlib.md5((u_upper + s_clean.lower()).encode("utf-8")).hexdigest().lower(),
                hashlib.md5((s_clean + u_upper).encode("utf-8")).hexdigest().lower(),
                hashlib.md5(s_clean.encode("utf-8")).hexdigest().lower(),
                hashlib.md5(s_clean.upper().encode("utf-8")).hexdigest().lower(),
                s_clean.lower(),
                s_clean
            }

            if stored_hash in accepted_hashes or (app_pwd and app_pwd in accepted_hashes):
                nome_formatado = (r[4] or "").strip() or u_db
                return True, f"Bem-vindo(a), {nome_formatado}!", {
                    "usuario": u_db,
                    "nome": nome_formatado,
                    "nivel": (r[2] or "").strip(),
                    "filial": (r[3] or "").strip()
                }

        return False, "Senha incorreta para o usuário informado.", None
    except Exception as e:
        return False, f"Erro ao conectar com iCompany: {e}", None


# --- GERENCIAMENTO DE CAMPANHA E LOGO CENTRALIZADO NO BANCO ---

def garantir_tabela_campanha():
    """Garante que a tabela de sincronização de campanha exista no servidor com colunas de data."""
    try:
        with get_db() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS a_campanha_etiquetas (
                        id SERIAL PRIMARY KEY,
                        nome_campanha VARCHAR(200) NOT NULL,
                        cor_borda VARCHAR(20) DEFAULT '#FF9900',
                        cor_badge_x VARCHAR(20) DEFAULT '#0070C0',
                        parcelas VARCHAR(50) DEFAULT '10,8,6',
                        data_inicio DATE,
                        data_fim DATE,
                        logo_grande_base64 TEXT,
                        logo_pequena_base64 TEXT,
                        atualizado_por VARCHAR(100),
                        atualizado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );
                    ALTER TABLE a_campanha_etiquetas 
                    ADD COLUMN IF NOT EXISTS data_inicio DATE,
                    ADD COLUMN IF NOT EXISTS data_fim DATE;
                """)
            conn.commit()
    except Exception as e:
        print(f"Aviso ao verificar tabela de campanha: {e}")

def salvar_campanha_servidor(
    nome_campanha: str,
    cor_borda: str,
    cor_badge_x: str,
    parcelas: List[int],
    data_inicio: Optional[str] = None,
    data_fim: Optional[str] = None,
    caminho_logo_grande: Optional[str] = None,
    caminho_logo_pequena: Optional[str] = None,
    usuario: str = "Admin"
) -> Tuple[bool, str]:
    """
    Salva a campanha ativa, vigência (datas) e logos no PostgreSQL compartilhado.
    Disponibiliza automaticamente para todas as máquinas da rede.
    """
    garantir_tabela_campanha()

    logo_g_b64 = None
    if caminho_logo_grande and os.path.exists(caminho_logo_grande):
        try:
            with open(caminho_logo_grande, "rb") as f:
                logo_g_b64 = base64.b64encode(f.read()).decode('utf-8')
        except Exception as e:
            print(f"Erro codificando logo grande: {e}")

    logo_p_b64 = None
    if caminho_logo_pequena and os.path.exists(caminho_logo_pequena):
        try:
            with open(caminho_logo_pequena, "rb") as f:
                logo_p_b64 = base64.b64encode(f.read()).decode('utf-8')
        except Exception as e:
            print(f"Erro codificando logo pequena: {e}")

    parcelas_str = ",".join(str(p) for p in parcelas)

    # Converte strings de data DD/MM/AAAA para YYYY-MM-DD se necessário
    def normalizar_data(d_str):
        if not d_str:
            return None
        d_clean = str(d_str).strip()
        if not d_clean:
            return None
        if "/" in d_clean:
            partes = d_clean.split("/")
            if len(partes) == 3:
                return f"{partes[2]}-{partes[1]}-{partes[0]}"
        return d_clean

    dt_ini = normalizar_data(data_inicio)
    dt_fim = normalizar_data(data_fim)

    try:
        with get_db() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    INSERT INTO a_campanha_etiquetas 
                    (nome_campanha, cor_borda, cor_badge_x, parcelas, data_inicio, data_fim, logo_grande_base64, logo_pequena_base64, atualizado_por)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s);
                """, (nome_campanha, cor_borda, cor_badge_x, parcelas_str, dt_ini, dt_fim, logo_g_b64, logo_p_b64, usuario))
            conn.commit()
        return True, "Campanha, vigência e identidade visual sincronizados com sucesso no servidor!"
    except Exception as e:
        return False, f"Falha ao salvar campanha no servidor: {e}"

def carregar_campanha_servidor() -> Optional[Dict[str, Any]]:
    """
    Busca a campanha ativa no PostgreSQL e salva localmente as logos para uso instantâneo.
    Retorna também o período de vigência (data_inicio e data_fim).
    """
    garantir_tabela_campanha()
    try:
        with get_db() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute("""
                    SELECT * FROM a_campanha_etiquetas 
                    ORDER BY id DESC LIMIT 1;
                """)
                row = cur.fetchone()
                if not row:
                    return None

                # Processa parcelas
                parcelas_raw = row.get('parcelas', '10,8,6')
                try:
                    parcs = [int(p.strip()) for p in parcelas_raw.split(',') if p.strip()]
                except Exception:
                    parcs = [10, 8, 6]

                # Salva os logos se existirem no registro
                logo_g_path = None
                if row.get('logo_grande_base64'):
                    try:
                        dest_g = os.path.join(config.ASSETS_DIR, "logo_servidor_grande.png")
                        with open(dest_g, "wb") as f:
                            f.write(base64.b64decode(row['logo_grande_base64']))
                        logo_g_path = dest_g
                    except Exception as e:
                        print(f"Erro decodificando logo grande: {e}")

                logo_p_path = None
                if row.get('logo_pequena_base64'):
                    try:
                        dest_p = os.path.join(config.ASSETS_DIR, "logo_servidor_peq.png")
                        with open(dest_p, "wb") as f:
                            f.write(base64.b64decode(row['logo_pequena_base64']))
                        logo_p_path = dest_p
                    except Exception as e:
                        print(f"Erro decodificando logo pequena: {e}")

                # Formata datas para DD/MM/AAAA
                def formatar_d(d):
                    if not d:
                        return ""
                    if isinstance(d, (datetime.date, datetime.datetime)):
                        return d.strftime("%d/%m/%Y")
                    return str(d)

                dt_ini_str = formatar_d(row.get('data_inicio'))
                dt_fim_str = formatar_d(row.get('data_fim'))

                return {
                    'nome_campanha': row['nome_campanha'],
                    'cor_borda': row.get('cor_borda') or '#FF9900',
                    'cor_badge_x': row.get('cor_badge_x') or '#0070C0',
                    'parcelas': parcs,
                    'data_inicio': dt_ini_str,
                    'data_fim': dt_fim_str,
                    'data_inicio_raw': row.get('data_inicio'),
                    'data_fim_raw': row.get('data_fim'),
                    'logo_grande_path': logo_g_path or config.DEFAULT_LOGO_GRANDE,
                    'logo_pequena_path': logo_p_path or config.DEFAULT_LOGO_PEQUENA,
                    'atualizado_por': row.get('atualizado_por'),
                    'atualizado_em': row.get('atualizado_em')
                }
    except Exception as e:
        print(f"Aviso ao carregar campanha do servidor: {e}")
        return None
