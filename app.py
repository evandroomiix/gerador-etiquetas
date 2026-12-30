# -*- coding: utf-8 -*-
"""
Gerador de Etiquetas Promocionais (v2.2 Web UI) — Lojas Nordestina
Preserva 100% do backend (database.py, etiquetas_pdf.py, etiquetas_excel.py).
"""
import argparse
from datetime import datetime
import io
import os
import socket
import subprocess
import sys
import tempfile
import threading
import time
import webbrowser

from flask import Flask, jsonify, render_template, request, send_file

import config
import database
from etiquetas_excel import exportar_para_excel
from etiquetas_pdf import GeradorEtiquetasPDF

if getattr(sys, "frozen", False):
    BASE_DIR = sys._MEIPASS
    APP_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    APP_DIR = BASE_DIR

app = Flask(
    __name__,
    template_folder=os.path.join(BASE_DIR, "templates"),
    static_folder=os.path.join(BASE_DIR, "static"),
)


def _default_campanha():
    return {
        "nome": "SHOW DE PREMIOS DA VIRADA",
        "parcelas": [10, 8, 6],
        "cor_borda": "#FF9900",
        "cor_badge_x": "#0070C0",
        "cor_preco": "#D32F2F",
        "logo_grande": config.DEFAULT_LOGO_GRANDE,
        "logo_pequena": config.DEFAULT_LOGO_PEQUENA,
    }


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/init")
def api_init():
    ok_db, msg_db = database.testar_conexao()
    camp = _default_campanha()
    try:
        srv = database.carregar_campanha_servidor()
        if srv:
            camp.update({k: v for k, v in srv.items() if v is not None})
    except Exception:
        pass
    filiais = [{"id": f["id"], "nome": f["nome"]} for f in config.FILIAIS]
    return jsonify({"ok": True, "db_ok": ok_db, "db_msg": msg_db, "filiais": filiais, "campanha": camp})


@app.route("/api/produtos")
def api_produtos():
    filial = request.args.get("filial", "00-T")
    termo = request.args.get("q", "").strip()
    apenas_est = request.args.get("estoque", "1") == "1"
    try:
        rows = database.buscar_produtos_estoque(filial, termo_busca=termo or None, apenas_com_estoque=apenas_est, limit=400)
        out = []
        for r in rows:
            out.append({
                "codigo": str(r.get("codigo", "")).strip(),
                "descricao": str(r.get("descricao", "")).strip(),
                "marca": str(r.get("marca", "")).strip(),
                "est_loja": float(r.get("estoque_loja", 0) or 0),
                "est_dep": float(r.get("estoque_dep", 0) or 0),
                "est_total": float(r.get("estoque_total", 0) or 0),
                "preco_vista": float(r.get("preco_vista", 0) or 0),
                "preco_promo": float(r.get("preco_promo", 0) or 0),
            })
        return jsonify({"ok": True, "produtos": out})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500


@app.route("/api/campanha/sincronizar", methods=["POST"])
def api_campanha_sync():
    try:
        srv = database.carregar_campanha_servidor()
        camp = _default_campanha()
        if srv:
            camp.update({k: v for k, v in srv.items() if v is not None})
        return jsonify({"ok": True, "campanha": camp})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500


@app.route("/api/admin/login", methods=["POST"])
def api_admin_login():
    data = request.get_json(force=True) or {}
    usuario = (data.get("usuario") or "").strip()
    senha = data.get("senha") or ""
    ok_auth, msg_auth, info = database.autenticar_admin_icompany(usuario, senha)
    if not ok_auth:
        return jsonify({"ok": False, "error": msg_auth}), 403
    return jsonify({"ok": True, "message": msg_auth, "admin": info})


@app.route("/api/campanha/logo", methods=["POST"])
def api_campanha_logo():
    if "logo" not in request.files or not request.files["logo"].filename:
        return jsonify({"ok": False, "error": "Nenhum arquivo de logo enviado."}), 400
    f = request.files["logo"]
    ext = os.path.splitext(f.filename)[1].lower() or ".png"
    out_path = os.path.join(config.ASSETS_DIR, f"logo_campanha_custom{ext}")
    f.save(out_path)

    # Extrair cores dominantes da logo usando PIL
    cores = ["#FF9900", "#0070C0", "#D32F2F"]
    try:
        from PIL import Image
        img = Image.open(out_path).convert("RGB")
        img.thumbnail((120, 120))
        quant = img.quantize(colors=8, method=Image.MEDIANCUT).convert("RGB")
        pal = quant.getcolors(maxcolors=256) or []
        pal.sort(key=lambda x: x[0], reverse=True)
        filtradas = []
        for _, (r, g, b) in pal:
            if (r > 235 and g > 235 and b > 235) or (r < 25 and g < 25 and b < 25):
                continue
            hex_c = f"#{r:02X}{g:02X}{b:02X}"
            if hex_c not in filtradas:
                filtradas.append(hex_c)
        for idx, c_hex in enumerate(filtradas[:3]):
            cores[idx] = c_hex
    except Exception:
        pass

    return jsonify({
        "ok": True,
        "logo_path": out_path,
        "cor_borda": cores[0],
        "cor_badge_x": cores[1],
        "cor_preco": cores[2],
    })


@app.route("/api/campanha/salvar", methods=["POST"])
def api_campanha_salvar():
    data = request.get_json(force=True) or {}
    usuario = (data.get("usuario") or "").strip()
    senha = data.get("senha") or ""
    ok_auth, msg_auth, _ = database.autenticar_admin_icompany(usuario, senha)
    if not ok_auth:
        return jsonify({"ok": False, "error": msg_auth}), 403
    camp = data.get("campanha") or {}
    try:
        database.salvar_campanha_servidor(
            nome=camp.get("nome", "CAMPANHA"),
            parcelas=camp.get("parcelas", [10, 8, 6]),
            cor_borda=camp.get("cor_borda", "#FF9900"),
            cor_badge_x=camp.get("cor_badge_x", "#0070C0"),
            cor_preco=camp.get("cor_preco", "#D32F2F"),
            logo_grande_path=camp.get("logo_grande"),
            logo_pequena_path=camp.get("logo_pequena"),
            usuario_admin=usuario,
        )
        return jsonify({"ok": True, "message": "Campanha salva no servidor com sucesso!"})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500


def _build_pdf_file(payload, out_path):
    camp = payload.get("campanha") or _default_campanha()
    itens = payload.get("itens") or []
    modelo = payload.get("modelo") or "COMPLETA"
    gerador = GeradorEtiquetasPDF(
        caminho_saida=out_path,
        campanha_nome=camp.get("nome", "CAMPANHA"),
        logo_grande_path=camp.get("logo_grande") or config.DEFAULT_LOGO_GRANDE,
        logo_pequena_path=camp.get("logo_pequena") or config.DEFAULT_LOGO_PEQUENA,
        cor_borda_hex=camp.get("cor_borda", "#FF9900"),
        cor_badge_x_hex=camp.get("cor_badge_x", "#0070C0"),
        cor_preco_hex=camp.get("cor_preco", "#D32F2F"),
        parcelas=camp.get("parcelas", [10, 8, 6]),
    )
    gerador.gerar_pdf(itens, modelo=modelo)


@app.route("/api/pdf/preview", methods=["POST"])
def api_pdf_preview():
    payload = request.get_json(force=True) or {}
    if not payload.get("itens"):
        return jsonify({"ok": False, "error": "Adicione ao menos 1 item na fila."}), 400
    tmp = os.path.join(tempfile.gettempdir(), f"etiquetas_prev_{os.getpid()}.pdf")
    try:
        _build_pdf_file(payload, tmp)
        with open(tmp, "rb") as f:
            buf = io.BytesIO(f.read())
        ts = datetime.now().strftime("%d-%m-%Y_%H%M%S")
        return send_file(buf, mimetype="application/pdf", as_attachment=False, download_name=f"Preview_Etiquetas_{ts}.pdf")
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500


@app.route("/api/pdf/download", methods=["POST"])
def api_pdf_download():
    payload = request.get_json(force=True) or {}
    if not payload.get("itens"):
        return jsonify({"ok": False, "error": "Adicione ao menos 1 item na fila."}), 400
    tmp = os.path.join(tempfile.gettempdir(), f"etiquetas_dl_{os.getpid()}.pdf")
    try:
        _build_pdf_file(payload, tmp)
        with open(tmp, "rb") as f:
            buf = io.BytesIO(f.read())
        ts = datetime.now().strftime("%d-%m-%Y_%H%M%S")
        return send_file(buf, mimetype="application/pdf", as_attachment=True, download_name=f"Etiquetas_Lojas_Nordestina_{ts}.pdf")
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500


@app.route("/api/pdf/imprimir", methods=["POST"])
def api_pdf_imprimir():
    payload = request.get_json(force=True) or {}
    if not payload.get("itens"):
        return jsonify({"ok": False, "error": "Adicione ao menos 1 item na fila."}), 400
    tmp = os.path.join(tempfile.gettempdir(), f"etiquetas_print_{os.getpid()}.pdf")
    try:
        _build_pdf_file(payload, tmp)
        try:
            os.startfile(tmp, "print")
        except Exception:
            os.startfile(tmp)
        return jsonify({"ok": True, "message": "PDF enviado para impressao."})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500


@app.route("/api/excel", methods=["POST"])
def api_excel():
    payload = request.get_json(force=True) or {}
    itens = payload.get("itens") or []
    if not itens:
        return jsonify({"ok": False, "error": "Adicione ao menos 1 item na fila."}), 400
    modelo = payload.get("modelo") or "COMPLETA"
    parcelas = (payload.get("campanha") or {}).get("parcelas", [10, 8, 6])
    tmp = os.path.join(tempfile.gettempdir(), f"etiquetas_excel_{os.getpid()}.xlsx")
    try:
        exportar_para_excel(itens, modelo=modelo, caminho_saida=tmp, parcelas=parcelas)
        with open(tmp, "rb") as f:
            buf = io.BytesIO(f.read())
        return send_file(
            buf,
            mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            as_attachment=True,
            download_name="Etiquetas_Lojas_Nordestina.xlsx",
        )
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500


def _abrir_como_programa(url: str):
    import shutil
    profile_dir = os.path.join(tempfile.gettempdir(), "ln_app_etiquetas")
    candidatos = [
        shutil.which("msedge"),
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        shutil.which("chrome"),
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    ]
    for exe in candidatos:
        if exe and os.path.exists(exe):
            subprocess.Popen([
                exe,
                f"--app={url}",
                f"--user-data-dir={profile_dir}",
                "--new-window",
                "--start-maximized",
            ])
            return
    webbrowser.open(url)


def _esperar_porta(port: int):
    for _ in range(50):
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.3):
                return True
        except OSError:
            time.sleep(0.1)
    return False


def _abrir_janela_nativa(url: str):
    try:
        import webview
        webview.create_window("Lojas Nordestina — Gerador de Etiquetas", url, maximized=True)
        webview.start()
        return True
    except Exception:
        return False


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-login", action="store_true")
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--port", type=int, default=5064)
    args = parser.parse_args()
    if not args.no_login:
        try:
            from auth_icompany import solicitar_login_icompany
            ico = os.path.join(BASE_DIR, "static", "img", "etiquetas.ico")
            logo = os.path.join(BASE_DIR, "static", "img", "logo-nord.png")
            user = solicitar_login_icompany(
                titulo_app="Lojas Nordestina — Gerador de Etiquetas",
                arquivo_icone=ico if os.path.exists(ico) else None,
                arquivo_logo=logo if os.path.exists(logo) else None,
            )
            if not user:
                sys.exit(0)
        except Exception as exc:
            print(f"Aviso login: {exc}")

    def _run_server():
        app.run(host="127.0.0.1", port=args.port, debug=False, use_reloader=False)

    if args.no_browser:
        _run_server()
    else:
        threading.Thread(target=_run_server, daemon=True).start()
        _esperar_porta(args.port)
        url = f"http://127.0.0.1:{args.port}/"
        if not _abrir_janela_nativa(url):
            _abrir_como_programa(url)
        os._exit(0)
