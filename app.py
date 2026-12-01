"""
Aplicativo Desktop - Gerador de Etiquetas Promocionais
Lojas Nordestina - iCompany ERP
Desenvolvido por Evandro Magno

Tema Visual: Verde Nordestina & Branco (Inspirado no Purity UI Dashboard)
Design Econômico de Etiquetas: Fundo Branco com Caixa de Borda na cor da Campanha
"""

import os
import sys
import tempfile
import threading
import tkinter as tk
from tkinter import ttk, messagebox, filedialog, colorchooser
from typing import List, Dict, Any, Optional
from datetime import datetime

import customtkinter as ctk
from PIL import Image, ImageTk

try:
    from PySide6.QtGui import QGuiApplication
    from PySide6.QtPdf import QPdfDocument
    from PySide6.QtCore import QSize, QBuffer, QIODevice
    import io
    PYSIDE_PDF_DISPONIVEL = True
except Exception:
    PYSIDE_PDF_DISPONIVEL = False

import config
import database
from etiquetas_pdf import GeradorEtiquetasPDF, formatar_moeda
from etiquetas_excel import exportar_para_excel

# Configuração de Tema CustomTkinter
ctk.set_appearance_mode("Light")
ctk.set_default_color_theme("green")

COR_PRIMARIA = ("#166534", "#34D399")
COR_PRIMARIA_HOVER = ("#15803D", "#10B981")
COR_HEADER_BG = ("#166534", "#0D1B15")
COR_CARD_BG = ("#FFFFFF", "#0D1B15")
COR_SUBTLE_BG = ("#F1F5F9", "#13261E")
COR_BG_GERAL = ("#F8FAFC", "#07110D")
COR_BORDA_CARD = ("#E2E8F0", "#1F3A2E")
COR_TEXTO_TITULO = ("#0F172A", "#F0FDF4")
COR_TEXTO_MUTED = ("#64748B", "#94B8A8")

class JanelaPrevia(ctk.CTkToplevel):
    """
    Janela de Visualização Prévia de Impressão (Print Preview).
    Abre maximizada, traz para frente, centraliza a folha A4 e permite imprimir direto.
    """
    def __init__(self, parent, itens: List[Dict[str, Any]], modelo: str, config_campanha: Dict[str, Any]):
        super().__init__(parent)
        self.parent = parent
        self.itens = itens
        self.modelo = modelo
        self.config_campanha = config_campanha

        self.title("👁️ Pré-visualização de Impressão - Lojas Nordestina")
        self.geometry("1100x820")
        self.minsize(850, 600)
        self.configure(fg_color="#F8FAFC")

        # Garante que a janela venha para a frente da tela
        self.transient(parent)
        self.lift()
        self.focus_force()
        self.after(50, lambda: self.state('zoomed'))

        # Armazena referências persistentes de imagens para o Tkinter não descartar da memória
        self.imagens_tk = []
        self._resize_timer = None

        self.qapp = None
        self.pdf_doc = None
        if PYSIDE_PDF_DISPONIVEL:
            try:
                self.qapp = QGuiApplication.instance() or QGuiApplication(sys.argv)
                self.pdf_doc = QPdfDocument()
            except Exception as e:
                print(f"Aviso PySide6: {e}")

        # Expande lista conforme quantidades
        self.itens_expandidos = []
        for it in self.itens:
            qtd = int(it.get('quantidade', 1))
            for _ in range(max(1, qtd)):
                self.itens_expandidos.append(it)

        self.itens_por_pagina = 4 if self.modelo == 'ELETROS_PEQ' else 2
        self.total_paginas = max(1, (len(self.itens_expandidos) + self.itens_por_pagina - 1) // self.itens_por_pagina)
        self.pagina_atual = 1

        self.caminho_pdf_temp = os.path.join(tempfile.gettempdir(), f"preview_etiquetas_{os.getpid()}.pdf")

        self._gerar_pdf_temporario()
        self._construir_interface()

        # Vincula redimensionamento do canvas para manter a folha sempre perfeitamente centralizada
        self.canvas.bind("<Configure>", self._ao_redimensionar)

    def _gerar_pdf_temporario(self):
        try:
            gerador = GeradorEtiquetasPDF(
                caminho_saida=self.caminho_pdf_temp,
                campanha_nome=self.config_campanha['nome'],
                logo_grande_path=self.config_campanha['logo_grande'],
                logo_pequena_path=self.config_campanha['logo_pequena'],
                cor_borda_hex=self.config_campanha['cor_borda'],
                cor_badge_x_hex=self.config_campanha.get('cor_badge_x', '#0070C0'),
                cor_preco_hex=self.config_campanha.get('cor_preco', '#D32F2F'),
                parcelas=self.config_campanha['parcelas']
            )
            gerador.gerar_pdf(self.itens, modelo=self.modelo)
            if self.pdf_doc and os.path.exists(self.caminho_pdf_temp):
                self.pdf_doc.load(self.caminho_pdf_temp)
                if self.pdf_doc.pageCount() > 0:
                    self.total_paginas = self.pdf_doc.pageCount()
        except Exception as e:
            print(f"Aviso ao gerar PDF temporário de preview: {e}")

    def _construir_interface(self):
        # Barra Superior de Ações
        top_bar = ctk.CTkFrame(self, height=62, fg_color="#FFFFFF", corner_radius=0, border_width=1, border_color="#E2E8F0")
        top_bar.pack(fill="x", side="top", padx=0, pady=0)

        # Informações da Página
        self.lbl_pag = ctk.CTkLabel(
            top_bar,
            text=f"Página {self.pagina_atual} de {self.total_paginas} ({len(self.itens_expandidos)} etiquetas)",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color="#0F172A"
        )
        self.lbl_pag.pack(side="left", padx=20)

        # Botão Imprimir Direto
        btn_imprimir = ctk.CTkButton(
            top_bar,
            text="🖨️ IMPRIMIR AGORA",
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color="#059669",
            hover_color="#047857",
            width=160,
            height=38,
            command=self._imprimir_direto
        )
        btn_imprimir.pack(side="right", padx=15)

        # Botão Abrir no Leitor PDF
        btn_abrir_pdf = ctk.CTkButton(
            top_bar,
            text="📄 Abrir no Leitor PDF",
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color="#DC2626",
            hover_color="#B91C1C",
            width=150,
            height=38,
            command=self._abrir_leitor_pdf
        )
        btn_abrir_pdf.pack(side="right", padx=6)

        # Controles de Navegação de Página
        nav_frame = ctk.CTkFrame(top_bar, fg_color="transparent")
        nav_frame.pack(side="right", padx=20)

        self.btn_ant = ctk.CTkButton(
            nav_frame,
            text="◀ Anterior",
            width=85,
            height=32,
            font=ctk.CTkFont(size=11),
            fg_color="#475569",
            hover_color="#334155",
            command=self._pagina_anterior
        )
        self.btn_ant.pack(side="left", padx=3)

        self.btn_prox = ctk.CTkButton(
            nav_frame,
            text="Próxima ▶",
            width=85,
            height=32,
            font=ctk.CTkFont(size=11),
            fg_color="#475569",
            hover_color="#334155",
            command=self._proxima_pagina
        )
        self.btn_prox.pack(side="left", padx=3)

        # Container do Canvas
        canvas_container = ctk.CTkFrame(self, fg_color="#F1F5F9")
        canvas_container.pack(fill="both", expand=True, padx=15, pady=10)

        self.canvas = tk.Canvas(canvas_container, bg="#CBD5E1", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)

    def _ao_redimensionar(self, event=None):
        if self._resize_timer:
            self.after_cancel(self._resize_timer)
        self._resize_timer = self.after(50, lambda: self._desenhar_pagina(self.pagina_atual))

    def _pagina_anterior(self):
        if self.pagina_atual > 1:
            self.pagina_atual -= 1
            self._desenhar_pagina(self.pagina_atual)

    def _proxima_pagina(self):
        if self.pagina_atual < self.total_paginas:
            self.pagina_atual += 1
            self._desenhar_pagina(self.pagina_atual)

    def _desenhar_pagina(self, num_pag: int):
        self.canvas.delete("all")
        self.imagens_tk.clear()

        self.lbl_pag.configure(text=f"Página {num_pag} de {self.total_paginas} ({len(self.itens_expandidos)} etiquetas no total)")
        self.btn_ant.configure(state="normal" if num_pag > 1 else "disabled")
        self.btn_prox.configure(state="normal" if num_pag < self.total_paginas else "disabled")

        cw = self.canvas.winfo_width() or 950
        ch = self.canvas.winfo_height() or 750

        is_landscape = (self.modelo == 'ELETROS_PEQ')
        if is_landscape:
            sheet_h = min(ch - 30, int((cw - 40) * 210 / 297))
            sheet_w = int(sheet_h * 297 / 210)
        else:
            sheet_h = min(ch - 30, int((cw - 40) * 297 / 210), 960)
            sheet_w = int(sheet_h * 210 / 297)

        sx = (cw - sheet_w) / 2
        sy = max(10, (ch - sheet_h) / 2)

        # 1. Renderização DIRETO DO PDF (100% idêntica ao que sai na impressora e leitores PDF)
        p_idx = num_pag - 1
        renderizado_pdf = False
        if self.pdf_doc and self.pdf_doc.pageCount() > p_idx:
            try:
                qimg = self.pdf_doc.render(p_idx, QSize(sheet_w, sheet_h))
                if not qimg.isNull():
                    buf = QBuffer()
                    buf.open(QIODevice.WriteOnly)
                    qimg.save(buf, "PNG")
                    pil_img = Image.open(io.BytesIO(buf.data().data()))
                    tk_img = ImageTk.PhotoImage(pil_img)
                    self.imagens_tk.append(tk_img)

                    # Sombra realista de folha de papel
                    self.canvas.create_rectangle(sx + 5, sy + 5, sx + sheet_w + 5, sy + sheet_h + 5, fill="#94A3B8", outline="")
                    self.canvas.create_image(sx, sy, image=tk_img, anchor="nw")
                    self.canvas.create_rectangle(sx, sy, sx + sheet_w, sy + sheet_h, outline="#64748B", width=1)
                    renderizado_pdf = True
            except Exception as e:
                print(f"Aviso ao renderizar página via PDF: {e}")

        if renderizado_pdf:
            return

        # Fallback para desenho vetorial manual caso o renderizador PDF não esteja disponível
        self.canvas.create_rectangle(sx + 5, sy + 5, sx + sheet_w + 5, sy + sheet_h + 5, fill="#94A3B8", outline="")
        self.canvas.create_rectangle(sx, sy, sx + sheet_w, sy + sheet_h, fill="#FFFFFF", outline="#64748B", width=1)

        start_idx = (num_pag - 1) * self.itens_por_pagina
        end_idx = start_idx + self.itens_por_pagina
        itens_pagina = self.itens_expandidos[start_idx:end_idx]

        cor_borda = self.config_campanha['cor_borda']
        cor_badge_x = self.config_campanha.get('cor_badge_x', '#0070C0')
        cor_preco = self.config_campanha.get('cor_preco', '#D32F2F')
        parcelas = self.config_campanha['parcelas']

        if is_landscape:
            half_w = sheet_w / 2
            half_h = sheet_h / 2

            self.canvas.create_line(sx + half_w, sy, sx + half_w, sy + sheet_h, fill="#CBD5E1", dash=(4, 4))
            self.canvas.create_line(sx, sy + half_h, sx + sheet_w, sy + half_h, fill="#CBD5E1", dash=(4, 4))

            quads = [
                (sx, sy, half_w, half_h),
                (sx + half_w, sy, half_w, half_h),
                (sx, sy + half_h, half_w, half_h),
                (sx + half_w, sy + half_h, half_w, half_h)
            ]

            for q_idx, it in enumerate(itens_pagina):
                qx, qy, qw, qh = quads[q_idx]
                self._desenhar_card_pequeno(qx, qy, qw, qh, it, cor_borda, cor_badge_x, cor_preco, parcelas)
        else:
            half_h = sheet_h / 2

            self.canvas.create_line(sx, sy + half_h, sx + sheet_w, sy + half_h, fill="#CBD5E1", dash=(4, 4))
            self.canvas.create_text(sx + 40, sy + half_h - 8, text="✂ CORTE", fill="#94A3B8", font=("Segoe UI", 9))

            if len(itens_pagina) >= 1:
                self._desenhar_card_grande(sx, sy, sheet_w, half_h, itens_pagina[0], cor_borda, cor_badge_x, cor_preco, parcelas)
            if len(itens_pagina) >= 2:
                self._desenhar_card_grande(sx, sy + half_h, sheet_w, half_h, itens_pagina[1], cor_borda, cor_badge_x, cor_preco, parcelas)

    def _desenhar_card_grande(self, x, y, w, h, it, cor_borda, cor_badge_x, cor_preco, parcelas):
        m = 8
        bx = x + m
        by = y + m
        bw = w - (2 * m)
        bh = h - (2 * m)

        # Borda externa da etiqueta
        self.canvas.create_rectangle(bx, by, bx + bw, by + bh, outline=cor_borda, width=3)

        # 1. Header do Produto (Caixa Branca com Borda na cor da Campanha)
        hdr_h = 56
        box_x = bx + 10
        box_y = by + 10
        box_w = bw - 20

        self.canvas.create_rectangle(box_x, box_y, box_x + box_w, box_y + hdr_h, outline=cor_borda, width=2.5, fill="#FFFFFF")

        cod = str(it.get('codigo', '')).strip()
        descr = str(it.get('descricao', '')).strip().upper()

        # Linha 1: Código (em cima, cor âmbar)
        self.canvas.create_text(box_x + 14, box_y + 16, text=f"CÓDIGO: {cod}", fill="#B45309", anchor="w", font=("Segoe UI", 10, "bold"))

        # Linha 2: Nome do Produto (em baixo, preto grande)
        f_size = 11 if len(descr) > 40 else 13
        self.canvas.create_text(box_x + 14, box_y + 38, text=descr[:46], fill="#0F172A", anchor="w", font=("Segoe UI", f_size, "bold"))

        # 2. Coluna Esquerda: LOGO DA CAMPANHA
        left_w = bw * 0.44
        logo_path = self.config_campanha['logo_grande']
        if os.path.exists(logo_path):
            try:
                img_pil = Image.open(logo_path).convert("RGBA")
                max_w = int(left_w - 20)
                max_h = int(bh - hdr_h - 45)
                img_pil.thumbnail((max_w, max_h), Image.Resampling.LANCZOS)
                img_tk = ImageTk.PhotoImage(img_pil)
                self.imagens_tk.append(img_tk)

                lx = bx + 10 + ((left_w - img_pil.width) / 2) + (img_pil.width / 2)
                ly = box_y + hdr_h + 12 + (max_h / 2)
                self.canvas.create_image(lx, ly, image=img_tk)
            except Exception as e:
                print(f"Erro ao renderizar logo preview: {e}")

        # 3. Coluna Direita: PREÇO TOTAL (VERMELHO VIVO) + 3 PARCELAS
        right_x = bx + left_w + 16
        preco_val = float(it.get('preco_total') or it.get('preco_por') or it.get('preco_vista') or 0.0)

        if self.modelo == 'DE_POR':
            p_de = float(it.get('preco_de') or it.get('preco_vista') or 0.0)
            self.canvas.create_text(right_x, box_y + hdr_h + 16, text=f"DE:  {formatar_moeda(p_de)}", fill="#64748B", anchor="w", font=("Segoe UI", 11, "bold"))
            self.canvas.create_line(right_x, box_y + hdr_h + 16, right_x + 130, box_y + hdr_h + 16, fill="#DC2626", width=2)
            self.canvas.create_text(right_x, box_y + hdr_h + 38, text=f"POR: {formatar_moeda(preco_val)}", fill=cor_preco, anchor="w", font=("Segoe UI", 21, "bold"))
            start_y = box_y + hdr_h + 68
        else:
            self.canvas.create_text(right_x, box_y + hdr_h + 14, text="PREÇO TOTAL:", fill="#1E293B", anchor="w", font=("Segoe UI", 10, "bold"))
            self.canvas.create_text(right_x, box_y + hdr_h + 38, text=formatar_moeda(preco_val), fill=cor_preco, anchor="w", font=("Segoe UI", 22, "bold"))
            start_y = box_y + hdr_h + 62

        # Linha divisória sutil abaixo do preço
        self.canvas.create_line(right_x, start_y - 8, bx + bw - 15, start_y - 8, fill="#E2E8F0", width=1)

        # 3 Parcelas com Badge [X] na cor escolhida
        step = 40
        for idx, parc in enumerate(parcelas[:3]):
            py = start_y + (idx * step)
            v_parc = preco_val / parc if parc > 0 else 0.0

            # Número da Parcela (ex: 10, 8, 6)
            self.canvas.create_text(right_x + 6, py + 12, text=f"{parc:2d}", fill="#0F172A", font=("Segoe UI", 17, "bold"))

            # Badge [X] na cor escolhida
            badge_x = right_x + 40
            badge_y = py + 2
            badge_size = 22
            self.canvas.create_rectangle(badge_x, badge_y, badge_x + badge_size, badge_y + badge_size, fill=cor_badge_x, outline="")
            self.canvas.create_text(badge_x + (badge_size / 2), badge_y + (badge_size / 2), text="X", fill="#FFFFFF", font=("Segoe UI", 11, "bold"))

            # Valor da Parcela
            self.canvas.create_text(badge_x + badge_size + 12, py + 12, text=formatar_moeda(v_parc), fill="#0F172A", anchor="w", font=("Segoe UI", 16, "bold"))

    def _desenhar_card_pequeno(self, x, y, w, h, it, cor_borda, cor_badge_x, cor_preco, parcelas):
        m = 6
        bx = x + m
        by = y + m
        bw = w - (2 * m)
        bh = h - (2 * m)

        self.canvas.create_rectangle(bx, by, bx + bw, by + bh, outline=cor_borda, width=3, fill="#FFFFFF")

        # Header Produto
        box_w = bw - 14
        box_h = 36
        box_x = bx + 7
        box_y = by + 7

        self.canvas.create_rectangle(box_x, box_y, box_x + box_w, box_y + box_h, outline=cor_borda, width=2, fill="#FFFFFF")
        cod = str(it.get('codigo', '')).strip()
        descr = str(it.get('descricao', '')).strip().upper()
        self.canvas.create_text(box_x + 8, box_y + 11, text=f"CÓDIGO: {cod}", fill="#B45309", anchor="w", font=("Segoe UI", 8, "bold"))
        self.canvas.create_text(box_x + 8, box_y + 25, text=descr[:32], fill="#0F172A", anchor="w", font=("Segoe UI", 9, "bold"))

        # Preço Vermelho à Direita
        preco_val = float(it.get('preco_total') or it.get('preco_por') or it.get('preco_vista') or 0.0)
        right_x = bx + (bw * 0.46)
        self.canvas.create_text(right_x, box_y + box_h + 12, text="PREÇO TOTAL:", fill="#1E293B", anchor="w", font=("Segoe UI", 7, "bold"))
        self.canvas.create_text(right_x, box_y + box_h + 28, text=formatar_moeda(preco_val), fill=cor_preco, anchor="w", font=("Segoe UI", 14, "bold"))

        # Logo à Esquerda
        logo_path = self.config_campanha['logo_pequena']
        if os.path.exists(logo_path):
            try:
                img_pil = Image.open(logo_path).convert("RGBA")
                img_pil.thumbnail((120, 80), Image.Resampling.LANCZOS)
                img_tk = ImageTk.PhotoImage(img_pil)
                self.imagens_tk.append(img_tk)
                self.canvas.create_image(bx + 65, by + box_h + 45, image=img_tk)
            except Exception:
                pass

        # Parcelas com Badge [X]
        step = 26
        start_y = box_y + box_h + 38
        for idx, parc in enumerate(parcelas[:3]):
            py = start_y + (idx * step)
            v_parc = preco_val / parc if parc > 0 else 0.0

            self.canvas.create_text(right_x + 2, py + 8, text=f"{parc:2d}", fill="#0F172A", font=("Segoe UI", 11, "bold"))
            badge_size = 16
            self.canvas.create_rectangle(right_x + 24, py, right_x + 24 + badge_size, py + badge_size, fill=cor_badge_x, outline="")
            self.canvas.create_text(right_x + 24 + (badge_size / 2), py + (badge_size / 2), text="X", fill="#FFFFFF", font=("Segoe UI", 9, "bold"))
            self.canvas.create_text(right_x + 24 + badge_size + 6, py + 8, text=formatar_moeda(v_parc), fill="#0F172A", anchor="w", font=("Segoe UI", 11, "bold"))

    def _imprimir_direto(self):
        if not os.path.exists(self.caminho_pdf_temp):
            messagebox.showerror("Erro", "Arquivo temporário não encontrado.")
            return

        try:
            os.startfile(self.caminho_pdf_temp, "print")
            messagebox.showinfo("Impressão Enviada", "Documento enviado para a impressora padrão com sucesso!")
        except Exception as e:
            messagebox.showerror("Erro ao Imprimir", f"Falha ao enviar para a impressora:\n{e}\n\nVocê pode abrir no leitor PDF e imprimir por lá.")

    def _abrir_leitor_pdf(self):
        if os.path.exists(self.caminho_pdf_temp):
            os.startfile(self.caminho_pdf_temp)

class JanelaLoginAdmin(ctk.CTkToplevel):
    """
    Janela Modal de Login de Administrador.
    Autentica com as credenciais oficiais do iCompany no PostgreSQL (tabela a_usuari).
    Acesso restrito exclusivamente aos administradores Josiane e Evandro.
    """
    def __init__(self, parent, on_sucesso_callback):
        super().__init__(parent)
        self.parent = parent
        self.on_sucesso_callback = on_sucesso_callback
        self.title("🔐 Acesso de Administrador — iCompany")
        self.geometry("420x460")
        self.resizable(False, False)
        self.configure(fg_color="#181818")

        self.transient(parent)
        self.grab_set()
        self.lift()
        self.focus_force()

        # Centralizar na tela
        self.update_idletasks()
        w = 420
        h = 460
        x = (self.winfo_screenwidth() // 2) - (w // 2)
        y = (self.winfo_screenheight() // 2) - (h // 2)
        self.geometry(f"{w}x{h}+{x}+{y}")

        self._construir_ui()
        self.bind("<Return>", lambda e: self._executar_login())
        self.bind("<Escape>", lambda e: self.destroy())

    def _construir_ui(self):
        container = ctk.CTkFrame(self, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=25, pady=20)

        lbl_titulo = ctk.CTkLabel(
            container, 
            text="LOJAS NORDESTINA", 
            font=ctk.CTkFont(size=20, weight="bold"), 
            text_color="#10B981"
        )
        lbl_titulo.pack(pady=(5, 2))

        lbl_sub = ctk.CTkLabel(
            container, 
            text="Gestão de Campanha & Identidade Visual", 
            font=ctk.CTkFont(size=12, weight="bold"), 
            text_color="#E2E8F0"
        )
        lbl_sub.pack(pady=(0, 2))

        lbl_aviso = ctk.CTkLabel(
            container, 
            text="Acesso restrito aos administradores Josiane e Evandro.\nUtilize seu usuário e senha do iCompany.", 
            font=ctk.CTkFont(size=11), 
            text_color="#94A3B8",
            justify="center"
        )
        lbl_aviso.pack(pady=(0, 14))

        card = ctk.CTkFrame(container, fg_color="#242424", corner_radius=10, border_width=1, border_color="#333333")
        card.pack(fill="x", padx=4, pady=(0, 10), ipady=6)

        lbl_u = ctk.CTkLabel(card, text="Usuário iCompany:", font=ctk.CTkFont(size=12, weight="bold"), text_color="#E2E8F0", anchor="w")
        lbl_u.pack(fill="x", padx=16, pady=(8, 2))

        self.entry_usuario = ctk.CTkEntry(
            card, 
            placeholder_text="Ex: josiane ou evandro", 
            height=36, 
            corner_radius=6, 
            fg_color="#1C1C1C", 
            border_color="#3E3E3E", 
            text_color="#FFFFFF"
        )
        self.entry_usuario.pack(fill="x", padx=16, pady=(0, 10))

        lbl_s = ctk.CTkLabel(card, text="Senha do iCompany:", font=ctk.CTkFont(size=12, weight="bold"), text_color="#E2E8F0", anchor="w")
        lbl_s.pack(fill="x", padx=16, pady=(0, 2))

        self.entry_senha = ctk.CTkEntry(
            card, 
            placeholder_text="Sua senha de login", 
            show="•", 
            height=36, 
            corner_radius=6, 
            fg_color="#1C1C1C", 
            border_color="#3E3E3E", 
            text_color="#FFFFFF"
        )
        self.entry_senha.pack(fill="x", padx=16, pady=(0, 6))

        self.var_mostrar = ctk.BooleanVar(value=False)
        chk_mostrar = ctk.CTkCheckBox(
            card, 
            text="Mostrar senha", 
            variable=self.var_mostrar, 
            command=self._alternar_senha,
            font=ctk.CTkFont(size=11), 
            text_color="#94A3B8",
            checkbox_width=16, 
            checkbox_height=16
        )
        chk_mostrar.pack(anchor="w", padx=16, pady=(0, 6))

        self.lbl_status = ctk.CTkLabel(
            container, 
            text="", 
            font=ctk.CTkFont(size=11), 
            text_color="#EF4444", 
            wraplength=360, 
            justify="center"
        )
        self.lbl_status.pack(pady=(0, 8))

        self.btn_entrar = ctk.CTkButton(
            container, 
            text="ENTRAR COMO ADMINISTRADOR", 
            font=ctk.CTkFont(size=12, weight="bold"), 
            fg_color="#059669", 
            hover_color="#047857", 
            height=38,
            command=self._executar_login
        )
        self.btn_entrar.pack(fill="x", padx=4, pady=(0, 6))

        btn_cancelar = ctk.CTkButton(
            container, 
            text="Cancelar", 
            font=ctk.CTkFont(size=11), 
            fg_color="transparent", 
            hover_color="#27272A", 
            text_color="#94A3B8", 
            height=28,
            command=self.destroy
        )
        btn_cancelar.pack(fill="x", padx=4)

        self.entry_usuario.focus()

    def _alternar_senha(self):
        self.entry_senha.configure(show="" if self.var_mostrar.get() else "•")

    def _executar_login(self):
        u = self.entry_usuario.get().strip()
        s = self.entry_senha.get().strip()
        if not u or not s:
            self.lbl_status.configure(text="Informe o usuário e a senha.")
            return

        self.btn_entrar.configure(state="disabled", text="Autenticando...")
        self.lbl_status.configure(text="Conectando ao iCompany...", text_color="#FBBF24")
        self.update_idletasks()

        def worker():
            sucesso, msg, dados = database.autenticar_admin_icompany(u, s)
            self.after(0, lambda: self._processar_resultado(sucesso, msg, dados))

        threading.Thread(target=worker, daemon=True).start()

    def _processar_resultado(self, sucesso, msg, dados):
        self.btn_entrar.configure(state="normal", text="ENTRAR COMO ADMINISTRADOR")
        if sucesso and dados:
            self.on_sucesso_callback(dados)
            self.destroy()
        else:
            self.lbl_status.configure(text=msg, text_color="#EF4444")

class AppGeradorEtiquetas(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Gerador de Etiquetas Promocionais - Lojas Nordestina (iCompany ERP)")
        self.geometry("1340x860")
        self.minsize(1100, 720)
        self.configure(fg_color=COR_BG_GERAL)

        self.campanha_nome_var = tk.StringVar(value=config.CAMPANHA_PADRAO['nome'])
        self.cor_borda_var = tk.StringVar(value=config.CAMPANHA_PADRAO['cor_borda'])
        self.cor_badge_x_var = tk.StringVar(value=config.CAMPANHA_PADRAO.get('cor_badge_vezes', '#0070C0'))
        self.data_inicio_var = tk.StringVar(value=config.CAMPANHA_PADRAO.get('data_inicio', '01/11/2026'))
        self.data_fim_var = tk.StringVar(value=config.CAMPANHA_PADRAO.get('data_fim', '31/12/2026'))
        self.logo_grande_path = config.DEFAULT_LOGO_GRANDE
        self.logo_pequena_path = config.DEFAULT_LOGO_PEQUENA

        self.parc1_var = tk.StringVar(value="10")
        self.parc2_var = tk.StringVar(value="8")
        self.parc3_var = tk.StringVar(value="6")

        # Estado da Sessão de Administrador
        self.admin_logado = False
        self.admin_usuario: Optional[Dict[str, Any]] = None
        self.controles_campanha_admin: List[Any] = []

        self.filial_selecionada_var = tk.StringVar(value="Viana - Loja")
        self.apenas_estoque_var = tk.BooleanVar(value=True)
        self.termo_busca_var = tk.StringVar()

        self.produtos_carregados: List[Dict[str, Any]] = []
        self.fila_etiquetas: List[Dict[str, Any]] = []

        # Rastreia mudanças nas datas para atualizar o badge de vigência em tempo real
        self.data_inicio_var.trace_add("write", lambda *args: self._atualizar_status_vigencia())
        self.data_fim_var.trace_add("write", lambda *args: self._atualizar_status_vigencia())

        self._configurar_estilos()
        self._construir_interface()
        self._inicializar_conexao_e_campanha()

    def _configurar_estilos(self):
        is_dark = ctk.get_appearance_mode().lower() == "dark"
        bg = "#0D1B15" if is_dark else "#FFFFFF"
        fg = "#F0FDF4" if is_dark else "#0F172A"
        hd_bg = "#13261E" if is_dark else "#166534"
        hd_fg = "#34D399" if is_dark else "#FFFFFF"
        sel_bg = "#1F3A2E" if is_dark else "#DCFCE7"
        sel_fg = "#34D399" if is_dark else "#166534"

        style = ttk.Style()
        style.theme_use("clam")

        style.configure(
            "Produtos.Treeview",
            background=bg,
            foreground=fg,
            fieldbackground=bg,
            font=("Segoe UI", 11),
            rowheight=32,
            borderwidth=0,
        )
        style.configure(
            "Produtos.Treeview.Heading",
            background=hd_bg,
            foreground=hd_fg,
            font=("Segoe UI", 11, "bold"),
            relief="flat",
            padding=(6, 6),
        )
        style.map(
            "Produtos.Treeview",
            background=[("selected", sel_bg)],
            foreground=[("selected", sel_fg)],
        )

        style.configure(
            "Fila.Treeview",
            background=bg,
            foreground=fg,
            fieldbackground=bg,
            font=("Segoe UI", 10),
            rowheight=30,
            borderwidth=0,
        )
        style.configure(
            "Fila.Treeview.Heading",
            background=hd_bg,
            foreground=hd_fg,
            font=("Segoe UI", 10, "bold"),
            relief="flat",
            padding=(4, 4),
        )
        style.map(
            "Fila.Treeview",
            background=[("selected", sel_bg)],
            foreground=[("selected", sel_fg)],
        )

    def _alternar_tema(self):
        atual = ctk.get_appearance_mode().lower()
        novo = "Dark" if atual == "light" else "Light"
        ctk.set_appearance_mode(novo)
        self._configurar_estilos()
        if hasattr(self, "btn_tema"):
            self.btn_tema.configure(text="Tema Claro" if novo == "Dark" else "Tema Escuro")

    def _construir_interface(self):
        # 1. Top Bar Verde Nobre
        top_frame = ctk.CTkFrame(self, height=68, corner_radius=0, fg_color=COR_HEADER_BG)
        top_frame.pack(fill="x", side="top")

        titulo_box = ctk.CTkFrame(top_frame, fg_color="transparent")
        titulo_box.pack(side="left", padx=20, pady=10)

        titulo_lbl = ctk.CTkLabel(
            titulo_box,
            text="LOJAS NORDESTINA • GERADOR DE ETIQUETAS",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color="#FFFFFF"
        )
        titulo_lbl.pack(anchor="w")

        subtitulo_lbl = ctk.CTkLabel(
            titulo_box,
            text="Integração Oficial com Estoque & Promoções • iCompany ERP • Dev: Evandro Magno",
            font=ctk.CTkFont(size=11),
            text_color="#A7F3D0"
        )
        subtitulo_lbl.pack(anchor="w")

        self.btn_tema = ctk.CTkButton(
            top_frame,
            text="Tema Escuro",
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color=("#14532D", "#13261E"),
            hover_color=("#15803D", "#1F3A2E"),
            border_width=1,
            border_color=("#22C55E", "#1F3A2E"),
            width=105,
            height=32,
            command=self._alternar_tema
        )
        self.btn_tema.pack(side="right", padx=(0, 16), pady=16)

        self.btn_admin_toggle = ctk.CTkButton(
            top_frame,
            text="Acesso Admin",
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color="#334155",
            hover_color="#1E293B",
            width=140,
            height=32,
            command=self._alternar_login_admin
        )
        self.btn_admin_toggle.pack(side="right", padx=(0, 8), pady=16)

        btn_sync = ctk.CTkButton(
            top_frame,
            text="Atualizar do Servidor",
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color=("#15803D", "#13261E"),
            hover_color=("#16A34A", "#1F3A2E"),
            width=155,
            height=32,
            command=self._sincronizar_campanha_servidor
        )
        btn_sync.pack(side="right", padx=(0, 8), pady=16)

        self.status_db_lbl = ctk.CTkLabel(
            top_frame,
            text="🟡 Conectando ao iCompany...",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color="#FBBF24"
        )
        self.status_db_lbl.pack(side="right", padx=15, pady=16)

        # 2. Container Central
        main_container = ctk.CTkFrame(self, fg_color="transparent")
        main_container.pack(fill="both", expand=True, padx=14, pady=10)

        left_col = ctk.CTkFrame(main_container, corner_radius=10, fg_color=COR_CARD_BG, border_width=1, border_color=COR_BORDA_CARD)
        left_col.pack(side="left", fill="both", expand=True, padx=(0, 8), pady=0)

        right_col = ctk.CTkFrame(main_container, width=540, corner_radius=10, fg_color=COR_CARD_BG, border_width=1, border_color=COR_BORDA_CARD)
        right_col.pack(side="right", fill="both", expand=False, padx=(8, 0), pady=0)
        right_col.pack_propagate(False)

        self._construir_coluna_produtos(left_col)
        self._construir_coluna_campanha_fila(right_col)

    def _construir_coluna_produtos(self, parent):
        hdr = ctk.CTkFrame(parent, fg_color="transparent")
        hdr.pack(fill="x", padx=16, pady=(14, 6))

        lbl = ctk.CTkLabel(
            hdr,
            text="📦 Consulta de Estoque da Loja",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=COR_TEXTO_TITULO
        )
        lbl.pack(side="left")

        filtros_box = ctk.CTkFrame(parent, fg_color="#F8FAFC", corner_radius=8, border_width=1, border_color="#E2E8F0")
        filtros_box.pack(fill="x", padx=16, pady=6)

        f1 = ctk.CTkFrame(filtros_box, fg_color="transparent")
        f1.pack(fill="x", padx=12, pady=(10, 6))

        ctk.CTkLabel(f1, text="Filial / Estoque:", font=ctk.CTkFont(size=12, weight="bold"), text_color="#1E293B").pack(side="left", padx=(0, 6))

        nomes_filiais = [f['nome'] for f in config.FILIAIS]
        self.combo_filiais = ctk.CTkComboBox(
            f1,
            values=nomes_filiais,
            variable=self.filial_selecionada_var,
            width=250,
            height=32,
            font=ctk.CTkFont(size=12),
            command=self._ao_trocar_filial
        )
        self.combo_filiais.pack(side="left", padx=4)

        self.chk_estoque = ctk.CTkCheckBox(
            f1,
            text="Somente saldo em estoque > 0",
            variable=self.apenas_estoque_var,
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color="#0F172A",
            command=self._carregar_produtos
        )
        self.chk_estoque.pack(side="left", padx=14)

        f2 = ctk.CTkFrame(filtros_box, fg_color="transparent")
        f2.pack(fill="x", padx=12, pady=(4, 10))

        self.entry_busca = ctk.CTkEntry(
            f2,
            placeholder_text="🔍 Digite Código, Nome do Produto, Referência ou Código de Barras...",
            textvariable=self.termo_busca_var,
            height=36,
            font=ctk.CTkFont(size=12)
        )
        self.entry_busca.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.entry_busca.bind("<Return>", lambda e: self._carregar_produtos())

        btn_buscar = ctk.CTkButton(
            f2,
            text="Pesquisar",
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=COR_PRIMARIA,
            hover_color=COR_PRIMARIA_HOVER,
            width=100,
            height=36,
            command=self._carregar_produtos
        )
        btn_buscar.pack(side="left")

        # Tabela Treeview
        tree_container = ctk.CTkFrame(parent, fg_color="#FFFFFF")
        tree_container.pack(fill="both", expand=True, padx=16, pady=8)

        cols = ("codigo", "descricao", "est_loja", "est_dep", "total_est", "preco_vista", "preco_promo")
        self.tree_produtos = ttk.Treeview(tree_container, columns=cols, show="headings", selectmode="extended", style="Produtos.Treeview")

        self.tree_produtos.heading("codigo", text="Código")
        self.tree_produtos.heading("descricao", text="Descrição do Produto")
        self.tree_produtos.heading("est_loja", text="Est. Loja")
        self.tree_produtos.heading("est_dep", text="Est. Depósito")
        self.tree_produtos.heading("total_est", text="Est. Total")
        self.tree_produtos.heading("preco_vista", text="Preço Normal (R$)")
        self.tree_produtos.heading("preco_promo", text="Preço Promo (R$)")

        self.tree_produtos.column("codigo", width=75, anchor="center")
        self.tree_produtos.column("descricao", width=340, anchor="w")
        self.tree_produtos.column("est_loja", width=80, anchor="center")
        self.tree_produtos.column("est_dep", width=90, anchor="center")
        self.tree_produtos.column("total_est", width=80, anchor="center")
        self.tree_produtos.column("preco_vista", width=115, anchor="e")
        self.tree_produtos.column("preco_promo", width=115, anchor="e")

        sb_y = ttk.Scrollbar(tree_container, orient="vertical", command=self.tree_produtos.yview)
        sb_x = ttk.Scrollbar(tree_container, orient="horizontal", command=self.tree_produtos.xview)
        self.tree_produtos.configure(yscrollcommand=sb_y.set, xscrollcommand=sb_x.set)

        self.tree_produtos.pack(side="left", fill="both", expand=True)
        sb_y.pack(side="right", fill="y")
        sb_x.pack(side="bottom", fill="x")

        self.tree_produtos.bind("<Double-1>", lambda e: self._adicionar_selecionados_fila())

        bottom_box = ctk.CTkFrame(parent, fg_color="transparent")
        bottom_box.pack(fill="x", padx=16, pady=(4, 14))

        self.lbl_contagem = ctk.CTkLabel(bottom_box, text="0 produtos listados", font=ctk.CTkFont(size=12, weight="bold"), text_color="#64748B")
        self.lbl_contagem.pack(side="left")

        btn_add = ctk.CTkButton(
            bottom_box,
            text="Adicionar Selecionados à Fila",
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color=COR_PRIMARIA,
            hover_color=COR_PRIMARIA_HOVER,
            text_color=("#FFFFFF", "#052E16"),
            height=38,
            command=self._adicionar_selecionados_fila
        )
        btn_add.pack(side="right")

    def _construir_coluna_campanha_fila(self, parent):
        camp_frame = ctk.CTkFrame(parent, fg_color="#F8FAFC", corner_radius=8, border_width=1, border_color="#E2E8F0")
        camp_frame.pack(fill="x", padx=14, pady=(14, 6))

        hdr_camp = ctk.CTkFrame(camp_frame, fg_color="transparent")
        hdr_camp.pack(fill="x", padx=12, pady=(10, 4))

        ctk.CTkLabel(
            hdr_camp,
            text="🎨 Campanha & Identidade Visual",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color="#0F172A"
        ).pack(side="left")

        self.btn_upload_servidor = ctk.CTkButton(
            hdr_camp,
            text="☁️ Publicar no Servidor",
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color="#0284C7",
            hover_color="#0369A1",
            width=150,
            height=28,
            command=self._publicar_campanha_servidor
        )
        self.btn_upload_servidor.pack(side="right")

        # Badge de Vigência / Status da Campanha
        badge_frame = ctk.CTkFrame(camp_frame, fg_color="transparent")
        badge_frame.pack(fill="x", padx=12, pady=(2, 4))

        self.lbl_vigencia_status = ctk.CTkLabel(
            badge_frame,
            text="⏳ Verificando vigência...",
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color="#DCFCE7",
            text_color="#166534",
            corner_radius=6,
            height=24,
            padx=10
        )
        self.lbl_vigencia_status.pack(side="left")

        # Banner de Aviso Filial / Admin
        self.banner_admin = ctk.CTkFrame(camp_frame, fg_color="#F1F5F9", corner_radius=6, border_width=1, border_color="#CBD5E1")
        self.banner_admin.pack(fill="x", padx=12, pady=(4, 6))

        self.lbl_banner_admin = ctk.CTkLabel(
            self.banner_admin,
            text="🔒 Modo Filial: Identidade visual gerenciada pela Matriz. Somente Josiane e Evandro podem editar.",
            font=ctk.CTkFont(size=10),
            text_color="#475569"
        )
        self.lbl_banner_admin.pack(side="left", padx=8, pady=4)

        self.btn_login_inline = ctk.CTkButton(
            self.banner_admin,
            text="Desbloquear Admin",
            font=ctk.CTkFont(size=10, weight="bold"),
            fg_color="#0284C7",
            hover_color="#0369A1",
            width=120,
            height=22,
            command=self._abrir_login_admin
        )
        self.btn_login_inline.pack(side="right", padx=6, pady=4)

        # Linha 1: Nome, Cor Borda e Cor Badge X
        c1 = ctk.CTkFrame(camp_frame, fg_color="transparent")
        c1.pack(fill="x", padx=12, pady=3)

        ctk.CTkLabel(c1, text="Nome:", font=ctk.CTkFont(size=11, weight="bold")).pack(side="left", padx=(0, 4))
        self.entry_camp = ctk.CTkEntry(c1, textvariable=self.campanha_nome_var, width=170, height=28)
        self.entry_camp.pack(side="left", padx=(0, 8))

        ctk.CTkLabel(c1, text="Borda:", font=ctk.CTkFont(size=11, weight="bold")).pack(side="left", padx=(0, 2))
        self.cor_preview_btn = tk.Button(
            c1,
            bg=self.cor_borda_var.get(),
            width=3,
            height=1,
            relief="solid",
            command=self._escolher_cor_borda
        )
        self.cor_preview_btn.pack(side="left", padx=(0, 8))

        ctk.CTkLabel(c1, text="Badge X:", font=ctk.CTkFont(size=11, weight="bold")).pack(side="left", padx=(0, 2))
        self.cor_badge_btn = tk.Button(
            c1,
            bg=self.cor_badge_x_var.get(),
            width=3,
            height=1,
            relief="solid",
            command=self._escolher_cor_badge_x
        )
        self.cor_badge_btn.pack(side="left")

        # Linha 2: Vigência da Campanha (Data Inicial e Data Final)
        c_datas = ctk.CTkFrame(camp_frame, fg_color="transparent")
        c_datas.pack(fill="x", padx=12, pady=3)

        ctk.CTkLabel(c_datas, text="Vigência:", font=ctk.CTkFont(size=11, weight="bold")).pack(side="left", padx=(0, 4))
        ctk.CTkLabel(c_datas, text="De:", font=ctk.CTkFont(size=11)).pack(side="left", padx=(0, 2))
        self.entry_data_ini = ctk.CTkEntry(c_datas, textvariable=self.data_inicio_var, width=90, height=28, justify="center")
        self.entry_data_ini.pack(side="left", padx=(0, 8))

        ctk.CTkLabel(c_datas, text="Até:", font=ctk.CTkFont(size=11)).pack(side="left", padx=(0, 2))
        self.entry_data_fim = ctk.CTkEntry(c_datas, textvariable=self.data_fim_var, width=90, height=28, justify="center")
        self.entry_data_fim.pack(side="left", padx=(0, 6))

        ctk.CTkLabel(c_datas, text="(DD/MM/AAAA)", font=ctk.CTkFont(size=10), text_color="#94A3B8").pack(side="left")

        # Linha 3: Logo e Parcelas
        c2 = ctk.CTkFrame(camp_frame, fg_color="transparent")
        c2.pack(fill="x", padx=12, pady=(3, 8))

        self.btn_logo = ctk.CTkButton(
            c2,
            text="🖼️ Fazer Upload Logo...",
            width=140,
            height=28,
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color="#475569",
            hover_color="#334155",
            command=self._selecionar_logo
        )
        self.btn_logo.pack(side="left", padx=(0, 12))

        ctk.CTkLabel(c2, text="Parcelas:", font=ctk.CTkFont(size=11, weight="bold")).pack(side="left", padx=(0, 4))
        self.entry_parc1 = ctk.CTkEntry(c2, textvariable=self.parc1_var, width=32, height=28, justify="center")
        self.entry_parc1.pack(side="left", padx=2)
        ctk.CTkLabel(c2, text="x ,", font=ctk.CTkFont(size=11)).pack(side="left")
        self.entry_parc2 = ctk.CTkEntry(c2, textvariable=self.parc2_var, width=32, height=28, justify="center")
        self.entry_parc2.pack(side="left", padx=2)
        ctk.CTkLabel(c2, text="x ,", font=ctk.CTkFont(size=11)).pack(side="left")
        self.entry_parc3 = ctk.CTkEntry(c2, textvariable=self.parc3_var, width=32, height=28, justify="center")
        self.entry_parc3.pack(side="left", padx=2)
        ctk.CTkLabel(c2, text="x", font=ctk.CTkFont(size=11)).pack(side="left")

        # Registra controles protegidos
        self.controles_campanha_admin = [
            self.entry_camp, self.cor_preview_btn, self.cor_badge_btn,
            self.entry_data_ini, self.entry_data_fim,
            self.btn_logo, self.entry_parc1, self.entry_parc2, self.entry_parc3,
            self.btn_upload_servidor
        ]

        # Inicializa estado visual bloqueado para filial
        self._atualizar_status_vigencia()
        self._aplicar_estado_admin()

        # Fila de Impressão
        fila_hdr = ctk.CTkFrame(parent, fg_color="transparent")
        fila_hdr.pack(fill="x", padx=14, pady=(8, 4))

        ctk.CTkLabel(
            fila_hdr,
            text="🖨️ Fila de Impressão",
            font=ctk.CTkFont(size=15, weight="bold"),
            text_color="#0F172A"
        ).pack(side="left")

        btn_limpar = ctk.CTkButton(
            fila_hdr,
            text="🗑️ Limpar Fila",
            width=90,
            height=26,
            font=ctk.CTkFont(size=11),
            fg_color="#EF4444",
            hover_color="#DC2626",
            command=self._limpar_fila
        )
        btn_limpar.pack(side="right")

        fila_container = ctk.CTkFrame(parent, fg_color="#FFFFFF")
        fila_container.pack(fill="both", expand=True, padx=14, pady=4)

        fila_cols = ("modelo", "codigo", "descricao", "preco_de", "preco_por", "qtd")
        self.tree_fila = ttk.Treeview(fila_container, columns=fila_cols, show="headings", selectmode="browse", style="Fila.Treeview")

        self.tree_fila.heading("modelo", text="Modelo")
        self.tree_fila.heading("codigo", text="Código")
        self.tree_fila.heading("descricao", text="Produto")
        self.tree_fila.heading("preco_de", text="Preço DE/Total")
        self.tree_fila.heading("preco_por", text="Preço POR")
        self.tree_fila.heading("qtd", text="Qtd")

        self.tree_fila.column("modelo", width=95, anchor="center")
        self.tree_fila.column("codigo", width=55, anchor="center")
        self.tree_fila.column("descricao", width=155, anchor="w")
        self.tree_fila.column("preco_de", width=85, anchor="e")
        self.tree_fila.column("preco_por", width=85, anchor="e")
        self.tree_fila.column("qtd", width=35, anchor="center")

        sb_fila_y = ttk.Scrollbar(fila_container, orient="vertical", command=self.tree_fila.yview)
        self.tree_fila.configure(yscrollcommand=sb_fila_y.set)
        self.tree_fila.pack(side="left", fill="both", expand=True)
        sb_fila_y.pack(side="right", fill="y")

        self.tree_fila.bind("<<TreeviewSelect>>", self._ao_selecionar_item_fila)

        # Edição Rápida
        edicao_box = ctk.CTkFrame(parent, fg_color="#F8FAFC", corner_radius=8, border_width=1, border_color="#E2E8F0")
        edicao_box.pack(fill="x", padx=14, pady=6)

        ed1 = ctk.CTkFrame(edicao_box, fg_color="transparent")
        ed1.pack(fill="x", padx=10, pady=(6, 2))

        ctk.CTkLabel(ed1, text="Modelo:", font=ctk.CTkFont(size=11, weight="bold")).pack(side="left", padx=(0, 2))
        self.combo_modelo_item = ctk.CTkComboBox(
            ed1,
            values=["COMPLETA", "DE_POR", "ELETROS_PEQ"],
            width=135,
            height=28,
            command=self._ao_alterar_modelo_item
        )
        self.combo_modelo_item.pack(side="left", padx=4)

        ctk.CTkLabel(ed1, text="Qtd:", font=ctk.CTkFont(size=11, weight="bold")).pack(side="left", padx=(8, 2))
        self.entry_qtd_copias = ctk.CTkEntry(ed1, width=42, height=28, justify="center")
        self.entry_qtd_copias.pack(side="left")
        self.entry_qtd_copias.bind("<Return>", lambda e: self._aplicar_edicao_item())

        btn_remover_item = ctk.CTkButton(
            ed1,
            text="❌ Remover",
            width=70,
            height=28,
            fg_color="#64748B",
            hover_color="#475569",
            command=self._remover_item_fila
        )
        btn_remover_item.pack(side="right")

        ed2 = ctk.CTkFrame(edicao_box, fg_color="transparent")
        ed2.pack(fill="x", padx=10, pady=(4, 8))

        ctk.CTkLabel(ed2, text="DE (R$):", font=ctk.CTkFont(size=11, weight="bold")).pack(side="left", padx=(0, 2))
        self.entry_preco_de = ctk.CTkEntry(ed2, width=75, height=28)
        self.entry_preco_de.pack(side="left", padx=(0, 6))

        ctk.CTkLabel(ed2, text="POR (R$):", font=ctk.CTkFont(size=11, weight="bold")).pack(side="left", padx=(0, 2))
        self.entry_preco_por = ctk.CTkEntry(ed2, width=75, height=28)
        self.entry_preco_por.pack(side="left", padx=(0, 6))

        ctk.CTkLabel(ed2, text="Avaria:", font=ctk.CTkFont(size=10, weight="bold"), text_color="#0F766E").pack(side="left", padx=(0, 2))
        for desc in [10, 20, 30, 40]:
            b_desc = ctk.CTkButton(
                ed2,
                text=f"-{desc}%",
                width=38,
                height=26,
                font=ctk.CTkFont(size=10, weight="bold"),
                fg_color="#E2E8F0",
                text_color="#0F172A",
                hover_color="#CBD5E1",
                command=lambda d=desc: self._aplicar_desconto_avaria(d)
            )
            b_desc.pack(side="left", padx=1)

        btn_salvar_preco = ctk.CTkButton(
            ed2,
            text="💾 Salvar",
            width=65,
            height=28,
            fg_color="#0284C7",
            hover_color="#0369A1",
            command=self._aplicar_edicao_item
        )
        btn_salvar_preco.pack(side="right")

        # Botões de Ação
        acoes_box = ctk.CTkFrame(parent, fg_color="transparent")
        acoes_box.pack(fill="x", padx=14, pady=(6, 14))

        a1 = ctk.CTkFrame(acoes_box, fg_color="transparent")
        a1.pack(fill="x", pady=(0, 6))

        btn_previa = ctk.CTkButton(
            a1,
            text="VISUALIZAR ANTES DE IMPRIMIR",
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color=("#0F766E", "#13261E"),
            hover_color=("#115E59", "#1F3A2E"),
            height=40,
            command=self._abrir_janela_previa
        )
        btn_previa.pack(side="left", fill="x", expand=True, padx=(0, 4))

        btn_imprimir_direto = ctk.CTkButton(
            a1,
            text="IMPRIMIR DIRETO",
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color=COR_PRIMARIA,
            hover_color=COR_PRIMARIA_HOVER,
            text_color=("#FFFFFF", "#052E16"),
            height=40,
            command=self._imprimir_direto_atalho
        )
        btn_imprimir_direto.pack(side="left", fill="x", expand=True, padx=(4, 0))

        a2 = ctk.CTkFrame(acoes_box, fg_color="transparent")
        a2.pack(fill="x")

        btn_pdf = ctk.CTkButton(
            a2,
            text="GERAR E ABRIR PDF (A4)",
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color="#DC2626",
            hover_color="#B91C1C",
            height=36,
            command=self._gerar_e_abrir_pdf
        )
        btn_pdf.pack(side="left", fill="x", expand=True, padx=(0, 4))

        btn_excel = ctk.CTkButton(
            a2,
            text="EXPORTAR EXCEL (.XLSX)",
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=("#15803D", "#166534"),
            hover_color=("#166534", "#15803D"),
            height=36,
            command=self._exportar_excel
        )
        btn_excel.pack(side="left", fill="x", expand=True, padx=(4, 0))

    # --- MÉTODOS DE BANCO & CAMPANHA ---

    def _inicializar_conexao_e_campanha(self):
        def worker():
            sucesso, msg = database.testar_conexao()
            try:
                if not self.winfo_exists():
                    return
                if sucesso:
                    self.after(0, lambda: self.status_db_lbl.configure(text="🟢 iCompany Conectado", text_color="#10B981"))
                    self._sincronizar_campanha_servidor()
                    self.after(0, self._carregar_produtos)
                else:
                    self.after(0, lambda: self.status_db_lbl.configure(text="🔴 Falha Conexão DB", text_color="#EF4444"))
            except Exception:
                pass
        threading.Thread(target=worker, daemon=True).start()

    # --- MÉTODOS DE CONTROLE ADMINISTRATIVO & VIGÊNCIA ---

    def _alternar_login_admin(self):
        if self.admin_logado:
            if messagebox.askyesno("Sair do Modo Admin", "Deseja encerrar a sessão de Administrador e voltar ao modo Filial?"):
                self._fazer_logout_admin()
        else:
            self._abrir_login_admin()

    def _abrir_login_admin(self):
        JanelaLoginAdmin(self, self._ao_sucesso_login_admin)

    def _ao_sucesso_login_admin(self, dados: Dict[str, Any]):
        self.admin_logado = True
        self.admin_usuario = dados
        self._aplicar_estado_admin()
        nome = dados.get('nome', 'Administrador')
        messagebox.showinfo(
            "Acesso Liberado", 
            f"Bem-vindo(a), {nome}!\n\n"
            "Você está no Modo Administrador.\n"
            "A alteração de logotipo, cores da borda/badge, parcelas e vigência da campanha está liberada."
        )

    def _fazer_logout_admin(self):
        self.admin_logado = False
        self.admin_usuario = None
        self._aplicar_estado_admin()
        messagebox.showinfo("Modo Filial", "Sessão de Administrador finalizada. O painel retornou ao modo somente leitura para filiais.")

    def _aplicar_estado_admin(self):
        if self.admin_logado:
            nome = self.admin_usuario.get('nome', 'Admin') if self.admin_usuario else 'Admin'
            self.btn_admin_toggle.configure(
                text=f"🔓 Admin: {nome} (Sair)",
                fg_color="#B45309",
                hover_color="#92400E"
            )
            self.banner_admin.configure(fg_color="#DCFCE7", border_color="#86EFAC")
            self.lbl_banner_admin.configure(
                text=f"🔓 Modo Administrador Ativo: {nome}. Painel de campanha e publicação liberados.",
                text_color="#166534"
            )
            self.btn_login_inline.configure(
                text="Encerrar Sessão",
                fg_color="#64748B",
                hover_color="#475569",
                command=self._fazer_logout_admin
            )

            # Habilita controles
            for c in self.controles_campanha_admin:
                try:
                    c.configure(state="normal")
                except Exception:
                    try:
                        c.config(state="normal")
                    except Exception:
                        pass
        else:
            self.btn_admin_toggle.configure(
                text="🔒 Acesso Admin",
                fg_color="#334155",
                hover_color="#1E293B"
            )
            self.banner_admin.configure(fg_color="#F1F5F9", border_color="#CBD5E1")
            self.lbl_banner_admin.configure(
                text="🔒 Modo Filial: Identidade visual gerenciada pela Matriz. Somente Josiane e Evandro podem editar.",
                text_color="#475569"
            )
            self.btn_login_inline.configure(
                text="Desbloquear Admin",
                fg_color="#0284C7",
                hover_color="#0369A1",
                command=self._abrir_login_admin
            )

            # Desabilita controles para filiais
            for c in self.controles_campanha_admin:
                try:
                    c.configure(state="disabled")
                except Exception:
                    try:
                        c.config(state="disabled")
                    except Exception:
                        pass

    def _atualizar_status_vigencia(self):
        dt_ini_str = self.data_inicio_var.get().strip() if hasattr(self, 'data_inicio_var') else ""
        dt_fim_str = self.data_fim_var.get().strip() if hasattr(self, 'data_fim_var') else ""

        hoje = datetime.now().date()
        def parse_d(s):
            if not s: return None
            for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y"):
                try:
                    return datetime.strptime(s, fmt).date()
                except Exception:
                    pass
            return None

        d_ini = parse_d(dt_ini_str)
        d_fim = parse_d(dt_fim_str)

        if not d_ini and not d_fim:
            txt = "⚪ Vigência Livre (Campanha sem prazo fixo)"
            cor_fg = "#475569"
            cor_bg = "#F1F5F9"
        elif d_fim and hoje > d_fim:
            txt = f"🔴 CAMPANHA EXPIRADA (Encerrou em {d_fim.strftime('%d/%m/%Y')})"
            cor_fg = "#991B1B"
            cor_bg = "#FEE2E2"
        elif d_ini and hoje < d_ini:
            txt = f"🟡 CAMPANHA FUTURA (Inicia em {d_ini.strftime('%d/%m/%Y')})"
            cor_fg = "#854D0E"
            cor_bg = "#FEF9C3"
        else:
            val_txt = f" (De {d_ini.strftime('%d/%m/%Y')} até {d_fim.strftime('%d/%m/%Y')})" if d_ini and d_fim else (f" (Válida até {d_fim.strftime('%d/%m/%Y')})" if d_fim else "")
            txt = f"🟢 CAMPANHA VIGENTE{val_txt}"
            cor_fg = "#166534"
            cor_bg = "#DCFCE7"

        if hasattr(self, 'lbl_vigencia_status'):
            self.lbl_vigencia_status.configure(text=txt, text_color=cor_fg, fg_color=cor_bg)

    def _sincronizar_campanha_servidor(self):
        camp = database.carregar_campanha_servidor()
        if camp:
            self.campanha_nome_var.set(camp['nome_campanha'])
            self._definir_cor_borda(camp['cor_borda'])
            if 'cor_badge_x' in camp and camp['cor_badge_x']:
                self._definir_cor_badge_x(camp['cor_badge_x'])
            if len(camp['parcelas']) >= 3:
                self.parc1_var.set(str(camp['parcelas'][0]))
                self.parc2_var.set(str(camp['parcelas'][1]))
                self.parc3_var.set(str(camp['parcelas'][2]))
            if camp.get('data_inicio'):
                self.data_inicio_var.set(camp['data_inicio'])
            if camp.get('data_fim'):
                self.data_fim_var.set(camp['data_fim'])
            self.logo_grande_path = camp['logo_grande_path']
            self.logo_pequena_path = camp['logo_pequena_path']
            self._atualizar_status_vigencia()

    def _publicar_campanha_servidor(self):
        if not self.admin_logado:
            messagebox.showinfo(
                "Acesso Restrito", 
                "Apenas os administradores (Josiane e Evandro) podem publicar alterações no servidor.\n"
                "Por favor, faça login com seu usuário e senha do iCompany."
            )
            self._abrir_login_admin()
            return

        parcs = self._obter_parcelas_configuradas()
        nome = self.campanha_nome_var.get().strip() or "SHOW DE PRÊMIOS DA VIRADA"
        cor = self.cor_borda_var.get()
        cor_x = self.cor_badge_x_var.get()
        dt_ini = self.data_inicio_var.get().strip()
        dt_fim = self.data_fim_var.get().strip()
        usuario_pub = self.admin_usuario.get('nome', 'Admin') if self.admin_usuario else 'Admin'

        ok, msg = database.salvar_campanha_servidor(
            nome_campanha=nome,
            cor_borda=cor,
            cor_badge_x=cor_x,
            parcelas=parcs,
            data_inicio=dt_ini,
            data_fim=dt_fim,
            caminho_logo_grande=self.logo_grande_path,
            caminho_logo_pequena=self.logo_pequena_path,
            usuario=usuario_pub
        )
        if ok:
            self._atualizar_status_vigencia()
            messagebox.showinfo(
                "Campanha Sincronizada", 
                f"✅ Campanha publicada com sucesso por {usuario_pub}!\n\n"
                f"Vigência: {dt_ini or 'Livre'} até {dt_fim or 'Livre'}\n\n"
                "Todas as filiais receberão a identidade e as cores atualizadas automaticamente ao abrir o aplicativo."
            )
        else:
            messagebox.showerror("Erro na Publicação", f"Não foi possível salvar no servidor:\n{msg}")

    def _obter_filial_atual(self) -> Dict[str, Any]:
        nome = self.filial_selecionada_var.get()
        for f in config.FILIAIS:
            if f['nome'] == nome:
                return f
        return config.FILIAIS[0]

    def _ao_trocar_filial(self, escolha=None):
        self._carregar_produtos()

    def _carregar_produtos(self):
        filial = self._obter_filial_atual()
        termo = self.termo_busca_var.get()
        apenas_com_estoque = self.apenas_estoque_var.get()

        self.lbl_contagem.configure(text="⏳ Carregando produtos...")

        def worker():
            try:
                produtos = database.buscar_produtos_estoque(
                    filial_id=filial['id'],
                    termo_busca=termo,
                    apenas_com_estoque=apenas_com_estoque,
                    limit=600
                )
                if self.winfo_exists():
                    self.after(0, lambda: self._atualizar_tabela_produtos(produtos))
            except Exception as e:
                if self.winfo_exists():
                    self.after(0, lambda: messagebox.showerror("Erro na Busca", f"Erro ao consultar estoque:\n{e}"))

        threading.Thread(target=worker, daemon=True).start()

    def _atualizar_tabela_produtos(self, produtos: List[Dict[str, Any]]):
        self.produtos_carregados = produtos
        for row in self.tree_produtos.get_children():
            self.tree_produtos.delete(row)

        for p in produtos:
            preco_vista_str = formatar_moeda(p['preco_vista'])
            preco_promo_str = formatar_moeda(p['preco_promo'])
            self.tree_produtos.insert(
                "",
                "end",
                iid=p['codigo'],
                values=(
                    p['codigo'],
                    p['descricao'],
                    f"{p['estoque_loja']:.0f}",
                    f"{p['estoque_dep']:.0f}",
                    f"{p['estoque_total']:.0f}",
                    preco_vista_str,
                    preco_promo_str
                )
            )

        total = len(produtos)
        self.lbl_contagem.configure(text=f"Total: {total} produtos carregados")

    # --- FILA ---

    def _adicionar_selecionados_fila(self):
        selecionados = self.tree_produtos.selection()
        if not selecionados:
            messagebox.showinfo("Aviso", "Selecione um ou mais produtos na tabela acima para adicionar.")
            return

        for cod in selecionados:
            prod = next((p for p in self.produtos_carregados if p['codigo'] == cod), None)
            if not prod:
                continue

            preco_vista = prod['preco_vista']
            preco_promo = prod['preco_promo'] if prod['preco_promo'] > 0 else preco_vista

            item_fila = {
                'id_fila': f"{cod}_{len(self.fila_etiquetas)+1}",
                'codigo': prod['codigo'],
                'descricao': prod['descricao'],
                'modelo': 'COMPLETA',
                'preco_de': preco_vista,
                'preco_por': preco_promo,
                'preco_total': preco_promo if preco_promo > 0 else preco_vista,
                'quantidade': 1
            }
            self.fila_etiquetas.append(item_fila)

        self._atualizar_tabela_fila()

    def _atualizar_tabela_fila(self):
        for row in self.tree_fila.get_children():
            self.tree_fila.delete(row)

        for it in self.fila_etiquetas:
            self.tree_fila.insert(
                "",
                "end",
                iid=it['id_fila'],
                values=(
                    it['modelo'],
                    it['codigo'],
                    it['descricao'],
                    formatar_moeda(it['preco_de']),
                    formatar_moeda(it['preco_por']),
                    it['quantidade']
                )
            )

    def _ao_selecionar_item_fila(self, event=None):
        sel = self.tree_fila.selection()
        if not sel:
            return
        id_fila = sel[0]
        it = next((i for i in self.fila_etiquetas if i['id_fila'] == id_fila), None)
        if not it:
            return

        self.combo_modelo_item.set(it['modelo'])
        self.entry_qtd_copias.delete(0, "end")
        self.entry_qtd_copias.insert(0, str(it['quantidade']))

        self.entry_preco_de.delete(0, "end")
        self.entry_preco_de.insert(0, f"{it['preco_de']:.2f}")

        self.entry_preco_por.delete(0, "end")
        self.entry_preco_por.insert(0, f"{it['preco_por']:.2f}")

    def _ao_alterar_modelo_item(self, novo_modelo):
        sel = self.tree_fila.selection()
        if not sel:
            return
        id_fila = sel[0]
        it = next((i for i in self.fila_etiquetas if i['id_fila'] == id_fila), None)
        if it:
            it['modelo'] = novo_modelo
            self._atualizar_tabela_fila()
            self.tree_fila.selection_set(id_fila)

    def _aplicar_desconto_avaria(self, percentual: float):
        try:
            val_de = float(self.entry_preco_de.get().replace(",", "."))
            novo_por = val_de * (1.0 - (percentual / 100.0))
            self.entry_preco_por.delete(0, "end")
            self.entry_preco_por.insert(0, f"{novo_por:.2f}")
            self.combo_modelo_item.set("DE_POR")
            self._aplicar_edicao_item()
        except ValueError:
            messagebox.showwarning("Aviso", "Preço DE inválido para calcular desconto.")

    def _aplicar_edicao_item(self):
        sel = self.tree_fila.selection()
        if not sel:
            return
        id_fila = sel[0]
        it = next((i for i in self.fila_etiquetas if i['id_fila'] == id_fila), None)
        if not it:
            return

        try:
            p_de = float(self.entry_preco_de.get().replace(",", "."))
            p_por = float(self.entry_preco_por.get().replace(",", "."))
            qtd = int(self.entry_qtd_copias.get())

            it['modelo'] = self.combo_modelo_item.get()
            it['preco_de'] = p_de
            it['preco_por'] = p_por
            it['preco_total'] = p_por if it['modelo'] == 'DE_POR' else p_de
            it['quantidade'] = max(1, qtd)

            self._atualizar_tabela_fila()
            self.tree_fila.selection_set(id_fila)
        except ValueError:
            messagebox.showerror("Erro", "Valores numéricos de preço ou quantidade inválidos.")

    def _remover_item_fila(self):
        sel = self.tree_fila.selection()
        if not sel:
            return
        id_fila = sel[0]
        self.fila_etiquetas = [i for i in self.fila_etiquetas if i['id_fila'] != id_fila]
        self._atualizar_tabela_fila()

    def _limpar_fila(self):
        if not self.fila_etiquetas:
            return
        if messagebox.askyesno("Confirmar", "Deseja remover todos os itens da fila de impressão?"):
            self.fila_etiquetas.clear()
            self._atualizar_tabela_fila()

    # --- CAMPANHA VISUAL ---

    def _escolher_cor_borda(self):
        if not self.admin_logado:
            self._abrir_login_admin()
            return
        cor = colorchooser.askcolor(initialcolor=self.cor_borda_var.get(), title="Escolha a Cor da Borda da Campanha")
        if cor and cor[1]:
            self._definir_cor_borda(cor[1])

    def _definir_cor_borda(self, hex_cor: str):
        self.cor_borda_var.set(hex_cor)
        self.cor_preview_btn.config(bg=hex_cor)

    def _escolher_cor_badge_x(self):
        if not self.admin_logado:
            self._abrir_login_admin()
            return
        cor = colorchooser.askcolor(initialcolor=self.cor_badge_x_var.get(), title="Escolha a Cor do Badge X")
        if cor and cor[1]:
            self._definir_cor_badge_x(cor[1])

    def _definir_cor_badge_x(self, hex_cor: str):
        self.cor_badge_x_var.set(hex_cor)
        self.cor_badge_btn.config(bg=hex_cor)

    def _selecionar_logo(self):
        if not self.admin_logado:
            self._abrir_login_admin()
            return
        caminho = filedialog.askopenfilename(
            title="Selecione o Logo da Campanha (PNG ou JPG)",
            filetypes=[("Imagens PNG/JPG", "*.png;*.jpg;*.jpeg"), ("Todos os arquivos", "*.*")]
        )
        if caminho and os.path.exists(caminho):
            self.logo_grande_path = caminho
            self.logo_pequena_path = caminho
            messagebox.showinfo("Logo Carregado", f"Logotipo carregado com sucesso:\n{os.path.basename(caminho)}\n\nClique em '☁️ Publicar no Servidor' para sincronizar para todas as filiais.")

    def _obter_parcelas_configuradas(self) -> List[int]:
        try:
            p1 = int(self.parc1_var.get())
            p2 = int(self.parc2_var.get())
            p3 = int(self.parc3_var.get())
            return [p1, p2, p3]
        except Exception:
            return [10, 8, 6]

    def _obter_config_campanha_atual(self) -> Dict[str, Any]:
        return {
            'nome': self.campanha_nome_var.get(),
            'cor_borda': self.cor_borda_var.get(),
            'cor_badge_x': self.cor_badge_x_var.get(),
            'cor_preco': "#D32F2F",
            'parcelas': self._obter_parcelas_configuradas(),
            'data_inicio': self.data_inicio_var.get(),
            'data_fim': self.data_fim_var.get(),
            'logo_grande': self.logo_grande_path,
            'logo_pequena': self.logo_pequena_path
        }

    # --- AÇÕES DE IMPRESSÃO, PDF E EXCEL ---

    def _verificar_aviso_campanha_expirada(self) -> bool:
        dt_fim_str = self.data_fim_var.get().strip() if hasattr(self, 'data_fim_var') else ""
        if not dt_fim_str:
            return True
        hoje = datetime.now().date()
        for fmt in ("%d/%m/%Y", "%Y-%m-%d"):
            try:
                d_fim = datetime.strptime(dt_fim_str, fmt).date()
                if hoje > d_fim:
                    return messagebox.askyesno(
                        "Campanha Expirada",
                        f"⚠️ Atenção:\nA vigência da campanha '{self.campanha_nome_var.get()}' encerrou em {d_fim.strftime('%d/%m/%Y')}.\n\n"
                        "Deseja prosseguir com a impressão com os dados desta campanha mesmo assim?"
                    )
            except Exception:
                pass
        return True

    def _abrir_janela_previa(self):
        if not self.fila_etiquetas:
            messagebox.showwarning("Fila Vazia", "Adicione ao menos um produto na fila de impressão para visualizar.")
            return

        if not self._verificar_aviso_campanha_expirada():
            return

        modelo = self.fila_etiquetas[0]['modelo']
        JanelaPrevia(self, self.fila_etiquetas, modelo, self._obter_config_campanha_atual())

    def _imprimir_direto_atalho(self):
        if not self.fila_etiquetas:
            messagebox.showwarning("Fila Vazia", "Adicione ao menos um produto na fila para imprimir.")
            return

        if not self._verificar_aviso_campanha_expirada():
            return

        caminho_temp = os.path.join(tempfile.gettempdir(), f"print_etiquetas_{os.getpid()}.pdf")
        try:
            cfg = self._obter_config_campanha_atual()
            gerador = GeradorEtiquetasPDF(
                caminho_saida=caminho_temp,
                campanha_nome=cfg['nome'],
                logo_grande_path=cfg['logo_grande'],
                logo_pequena_path=cfg['logo_pequena'],
                cor_borda_hex=cfg['cor_borda'],
                cor_badge_x_hex=cfg['cor_badge_x'],
                cor_preco_hex=cfg['cor_preco'],
                parcelas=cfg['parcelas']
            )
            gerador.gerar_pdf(self.fila_etiquetas, modelo=self.fila_etiquetas[0]['modelo'])
            os.startfile(caminho_temp, "print")
            messagebox.showinfo("Impressão Enviada", "Documento enviado para a impressora padrão com sucesso!")
        except Exception as e:
            messagebox.showerror("Erro ao Imprimir", f"Não foi possível enviar para a impressora:\n{e}")

    def _gerar_e_abrir_pdf(self):
        if not self.fila_etiquetas:
            messagebox.showwarning("Fila Vazia", "Adicione ao menos um produto na fila de impressão.")
            return

        if not self._verificar_aviso_campanha_expirada():
            return

        nome_base = self.campanha_nome_var.get().replace(' ', '_')
        timestamp = datetime.now().strftime("%H%M%S")
        initial_name = f"Etiquetas_{nome_base}_{timestamp}.pdf"

        caminho_pdf = filedialog.asksaveasfilename(
            title="Salvar Etiquetas em PDF",
            defaultextension=".pdf",
            initialfile=initial_name,
            filetypes=[("Documento PDF", "*.pdf")]
        )
        if not caminho_pdf:
            return

        cfg = self._obter_config_campanha_atual()
        gerador = GeradorEtiquetasPDF(
            caminho_saida=caminho_pdf,
            campanha_nome=cfg['nome'],
            logo_grande_path=cfg['logo_grande'],
            logo_pequena_path=cfg['logo_pequena'],
            cor_borda_hex=cfg['cor_borda'],
            cor_badge_x_hex=cfg['cor_badge_x'],
            cor_preco_hex=cfg['cor_preco'],
            parcelas=cfg['parcelas']
        )

        try:
            gerador.gerar_pdf(self.fila_etiquetas, modelo=self.fila_etiquetas[0]['modelo'])
            os.startfile(caminho_pdf)
        except PermissionError:
            novo_caminho = caminho_pdf.replace(".pdf", f"_{timestamp}.pdf")
            try:
                gerador.caminho_saida = novo_caminho
                gerador.gerar_pdf(self.fila_etiquetas, modelo=self.fila_etiquetas[0]['modelo'])
                messagebox.showinfo("Arquivo Bloqueado", f"O arquivo original estava aberto em outro leitor.\n\nSalvamos automaticamente como:\n{os.path.basename(novo_caminho)}")
                os.startfile(novo_caminho)
            except Exception as e2:
                messagebox.showerror("Erro de Permissão", f"O arquivo PDF está aberto em outro programa (Acrobat/Edge).\nPor favor, feche-o e tente salvar novamente:\n{e2}")
        except Exception as e:
            messagebox.showerror("Erro ao Gerar PDF", f"Falha ao gerar etiquetas em PDF:\n{e}")

    def _exportar_excel(self):
        if not self.fila_etiquetas:
            messagebox.showwarning("Fila Vazia", "Adicione ao menos um produto na fila para exportar.")
            return

        nome_base = self.campanha_nome_var.get().replace(' ', '_')
        timestamp = datetime.now().strftime("%H%M%S")
        initial_name = f"Etiquetas_{nome_base}_{timestamp}.xlsx"

        caminho_xlsx = filedialog.asksaveasfilename(
            title="Exportar Etiquetas para Planilha Excel",
            defaultextension=".xlsx",
            initialfile=initial_name,
            filetypes=[("Planilha Excel", "*.xlsx")]
        )
        if not caminho_xlsx:
            return

        try:
            modelo = self.fila_etiquetas[0]['modelo']
            exportar_para_excel(
                itens=self.fila_etiquetas,
                modelo=modelo,
                caminho_saida=caminho_xlsx,
                parcelas=self._obter_parcelas_configuradas()
            )
            os.startfile(caminho_xlsx)
        except PermissionError:
            novo_caminho = caminho_xlsx.replace(".xlsx", f"_{timestamp}.xlsx")
            try:
                exportar_para_excel(
                    itens=self.fila_etiquetas,
                    modelo=self.fila_etiquetas[0]['modelo'],
                    caminho_saida=novo_caminho,
                    parcelas=self._obter_parcelas_configuradas()
                )
                messagebox.showinfo("Arquivo Bloqueado", f"A planilha original estava aberta no Excel.\n\nSalvamos automaticamente como:\n{os.path.basename(novo_caminho)}")
                os.startfile(novo_caminho)
            except Exception as e2:
                messagebox.showerror("Erro de Permissão", f"A planilha está aberta no Excel. Feche-a e tente novamente:\n{e2}")
        except Exception as e:
            messagebox.showerror("Erro ao Exportar Excel", f"Falha ao exportar para Excel:\n{e}")

if __name__ == "__main__":
    app = AppGeradorEtiquetas()
    app.mainloop()
