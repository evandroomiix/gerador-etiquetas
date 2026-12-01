"""
Gerador de Etiquetas em PDF (Padrão A4 - 2 por folha ou 4 por folha)
Fidelidade visual e alinhamento milimétrico ao modelo solicitado:
- Topo: Caixa branca com borda na cor da campanha (SEM barra preta), Código na linha de cima e Nome do Produto na de baixo.
- Direita: PREÇO TOTAL em VERMELHO GIGANTE, divisória e 3 parcelas com badge [X] na cor escolhida.
- Esquerda: Logotipo oficial da campanha amplo e alinhado.
- 100% Econômico em tinta (fundo branco).
"""

import os
from typing import List, Dict, Any, Optional
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib import colors
from reportlab.pdfgen import canvas

import config

FONTE_BOLD = "Helvetica-Bold"
FONTE_REGULAR = "Helvetica"

def hex_to_color(hex_str: str, default: colors.Color = colors.black) -> colors.Color:
    try:
        if not hex_str:
            return default
        clean_hex = hex_str.strip()
        if not clean_hex.startswith('#'):
            clean_hex = '#' + clean_hex
        return colors.HexColor(clean_hex)
    except Exception:
        return default

def formatar_moeda(valor: float) -> str:
    try:
        val_float = float(valor)
        return f"R$ {val_float:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    except Exception:
        return "R$ 0,00"

class GeradorEtiquetasPDF:
    def __init__(
        self,
        caminho_saida: str,
        campanha_nome: str = "SHOW DE PRÊMIOS DA VIRADA",
        logo_grande_path: Optional[str] = None,
        logo_pequena_path: Optional[str] = None,
        cor_borda_hex: str = "#FF9900",
        cor_badge_x_hex: str = "#0070C0",
        cor_preco_hex: str = "#D32F2F",
        parcelas: Optional[List[int]] = None
    ):
        self.caminho_saida = caminho_saida
        self.campanha_nome = campanha_nome
        self.logo_grande = logo_grande_path or config.DEFAULT_LOGO_GRANDE
        self.logo_pequena = logo_pequena_path or config.DEFAULT_LOGO_PEQUENA
        self.cor_borda = hex_to_color(cor_borda_hex, colors.HexColor("#FF9900"))
        self.cor_badge_x = hex_to_color(cor_badge_x_hex, colors.HexColor("#0070C0"))
        self.cor_preco = hex_to_color(cor_preco_hex, colors.HexColor("#D32F2F"))
        self.parcelas = parcelas or [10, 8, 6]

    def desenhar_etiqueta_completa(
        self,
        c: canvas.Canvas,
        x: float,
        y: float,
        w: float,
        h: float,
        item: Dict[str, Any]
    ):
        """
        Desenha 1 etiqueta COMPLETA (A4 Retrato - 2 por folha).
        """
        c.saveState()

        m = 10
        bx = x + m
        by = y + m
        bw = w - (2 * m)
        bh = h - (2 * m)

        # 1. Borda externa na cor da campanha
        c.setStrokeColor(self.cor_borda)
        c.setLineWidth(4.0)
        c.roundRect(bx, by, bw, bh, 8, stroke=1, fill=0)

        # 2. Header do Produto (Fundo Branco com Borda na cor da Campanha)
        # Altura: 66 pt - Código em cima, Nome em baixo
        hdr_h = 66
        hdr_y = by + bh - hdr_h - 10
        hdr_x = bx + 10
        hdr_w = bw - 20

        c.setStrokeColor(self.cor_borda)
        c.setLineWidth(2.5)
        c.roundRect(hdr_x, hdr_y, hdr_w, hdr_h, 6, stroke=1, fill=0)

        cod = str(item.get('codigo', '')).strip()
        descr = str(item.get('descricao', '')).strip().upper()

        # Linha 1: Código do Produto (em cima, cor âmbar elegante)
        c.setFillColor(colors.HexColor("#B45309"))
        c.setFont(FONTE_BOLD, 13)
        c.drawString(hdr_x + 16, hdr_y + 42, f"CÓDIGO: {cod}")

        # Linha 2: Descrição do Produto (em baixo, fonte grande preta)
        c.setFillColor(colors.HexColor("#0F172A"))
        f_size = 17 if len(descr) > 38 else 20
        c.setFont(FONTE_BOLD, f_size)
        c.drawString(hdr_x + 16, hdr_y + 16, descr[:46])

        # 3. Corpo da Etiqueta
        body_y = by + 12
        body_h = hdr_y - body_y - 8
        left_w = 235
        right_x = hdr_x + left_w + 14
        right_w = bw - 28 - left_w

        # Coluna Esquerda: LOGO DA CAMPANHA
        logo_usada = self.logo_grande if os.path.exists(self.logo_grande) else config.DEFAULT_LOGO_GRANDE
        if os.path.exists(logo_usada):
            logo_w = 215
            logo_h = 165
            logo_x = hdr_x + ((left_w - logo_w) / 2.0)
            logo_y = body_y + ((body_h - logo_h) / 2.0) + 8
            try:
                c.drawImage(logo_usada, logo_x, logo_y, width=logo_w, height=logo_h, preserveAspectRatio=True, mask='auto')
            except Exception:
                pass

        # Rodapé da Coluna Esquerda
        c.setFont(FONTE_BOLD, 8.5)
        c.setFillColor(colors.HexColor("#64748B"))
        c.drawCentredString(hdr_x + (left_w / 2.0), body_y + 8, f"LOJAS NORDESTINA • {self.campanha_nome}")

        # Coluna Direita: PREÇO TOTAL (VERMELHO VIVO) + 3 PARCELAS
        preco_total = float(item.get('preco_total') or item.get('preco_vista') or 0.0)

        preco_y = hdr_y - 68
        c.setFont(FONTE_BOLD, 13)
        c.setFillColor(colors.HexColor("#1E293B"))
        c.drawString(right_x, preco_y + 42, "PREÇO TOTAL:")

        # Preço Total em Vermelho Gigante
        c.setFont(FONTE_BOLD, 46)
        c.setFillColor(self.cor_preco)
        c.drawString(right_x, preco_y - 4, formatar_moeda(preco_total))

        # Divisória horizontal sutil
        c.setStrokeColor(colors.HexColor("#E2E8F0"))
        c.setLineWidth(1.2)
        c.line(right_x, preco_y - 16, right_x + right_w - 6, preco_y - 16)

        # 3 Parcelas com Alinhamento Perfeito
        start_parc_y = preco_y - 28
        row_step = 54

        for idx, parc in enumerate(self.parcelas[:3]):
            curr_y = start_parc_y - (idx * row_step)
            val_parc = preco_total / parc if parc > 0 else 0.0

            # Número da parcela (ex: 10, 8, 6)
            c.setFont(FONTE_BOLD, 34)
            c.setFillColor(colors.black)
            c.drawString(right_x + 4, curr_y - 18, f"{parc:2d}")

            # Badge [X] na cor escolhida
            badge_size = 28
            badge_x = right_x + 54
            badge_y = curr_y - 15
            c.setFillColor(self.cor_badge_x)
            c.roundRect(badge_x, badge_y, badge_size, badge_size, 4, stroke=0, fill=1)

            c.setFont(FONTE_BOLD, 17)
            c.setFillColor(colors.white)
            c.drawCentredString(badge_x + (badge_size / 2.0), badge_y + 7.5, "X")

            # Valor da parcela
            c.setFont(FONTE_BOLD, 28)
            c.setFillColor(colors.black)
            c.drawString(badge_x + badge_size + 14, curr_y - 16, formatar_moeda(val_parc))

        c.restoreState()

    def desenhar_etiqueta_de_por(
        self,
        c: canvas.Canvas,
        x: float,
        y: float,
        w: float,
        h: float,
        item: Dict[str, Any]
    ):
        """
        Desenha 1 etiqueta DE POR (A4 Retrato - 2 por folha).
        """
        c.saveState()

        m = 10
        bx = x + m
        by = y + m
        bw = w - (2 * m)
        bh = h - (2 * m)

        c.setStrokeColor(self.cor_borda)
        c.setLineWidth(4.0)
        c.roundRect(bx, by, bw, bh, 8, stroke=1, fill=0)

        # Header do Produto
        hdr_h = 66
        hdr_y = by + bh - hdr_h - 10
        hdr_x = bx + 10
        hdr_w = bw - 20

        c.setStrokeColor(self.cor_borda)
        c.setLineWidth(2.5)
        c.roundRect(hdr_x, hdr_y, hdr_w, hdr_h, 6, stroke=1, fill=0)

        cod = str(item.get('codigo', '')).strip()
        descr = str(item.get('descricao', '')).strip().upper()

        c.setFillColor(colors.HexColor("#B45309"))
        c.setFont(FONTE_BOLD, 13)
        c.drawString(hdr_x + 16, hdr_y + 42, f"CÓDIGO: {cod} • AVARIA / CONDIÇÃO ESPECIAL")

        c.setFillColor(colors.HexColor("#0F172A"))
        f_size = 17 if len(descr) > 38 else 20
        c.setFont(FONTE_BOLD, f_size)
        c.drawString(hdr_x + 16, hdr_y + 16, descr[:46])

        # Corpo
        body_y = by + 12
        body_h = hdr_y - body_y - 8
        left_w = 235
        right_x = hdr_x + left_w + 14
        right_w = bw - 28 - left_w

        # Logo
        logo_usada = self.logo_grande if os.path.exists(self.logo_grande) else config.DEFAULT_LOGO_GRANDE
        if os.path.exists(logo_usada):
            logo_w = 215
            logo_h = 165
            logo_x = hdr_x + ((left_w - logo_w) / 2.0)
            logo_y = body_y + ((body_h - logo_h) / 2.0) + 8
            try:
                c.drawImage(logo_usada, logo_x, logo_y, width=logo_w, height=logo_h, preserveAspectRatio=True, mask='auto')
            except Exception:
                pass

        c.setFont(FONTE_BOLD, 8.5)
        c.setFillColor(colors.HexColor("#64748B"))
        c.drawCentredString(hdr_x + (left_w / 2.0), body_y + 8, f"LOJAS NORDESTINA • {self.campanha_nome}")

        # Preços DE e POR
        preco_de = float(item.get('preco_de') or item.get('preco_vista') or 0.0)
        preco_por = float(item.get('preco_por') or item.get('preco_promo') or (preco_de * 0.8))

        preco_y = hdr_y - 50

        # Linha DE:
        c.setFont(FONTE_BOLD, 13)
        c.setFillColor(colors.HexColor("#64748B"))
        c.drawString(right_x, preco_y + 24, "DE:")
        c.setFont(FONTE_BOLD, 18)
        preco_de_str = formatar_moeda(preco_de)
        c.drawString(right_x + 28, preco_y + 24, preco_de_str)

        # Risco de corte sobre o preço DE
        de_w = c.stringWidth(preco_de_str, FONTE_BOLD, 18)
        c.setStrokeColor(colors.HexColor("#CC0000"))
        c.setLineWidth(2.0)
        c.line(right_x + 26, preco_y + 30, right_x + 30 + de_w, preco_y + 30)

        # Linha POR:
        c.setFont(FONTE_BOLD, 16)
        c.setFillColor(self.cor_preco)
        c.drawString(right_x, preco_y - 14, "POR:")
        c.setFont(FONTE_BOLD, 46)
        c.drawString(right_x + 44, preco_y - 18, formatar_moeda(preco_por))

        # Divisória
        c.setStrokeColor(colors.HexColor("#E2E8F0"))
        c.setLineWidth(1.2)
        c.line(right_x, preco_y - 28, right_x + right_w - 6, preco_y - 28)

        # 3 Parcelas sobre o POR
        start_parc_y = preco_y - 40
        row_step = 54

        for idx, parc in enumerate(self.parcelas[:3]):
            curr_y = start_parc_y - (idx * row_step)
            val_parc = preco_por / parc if parc > 0 else 0.0

            c.setFont(FONTE_BOLD, 34)
            c.setFillColor(colors.black)
            c.drawString(right_x + 4, curr_y - 18, f"{parc:2d}")

            badge_size = 28
            badge_x = right_x + 54
            badge_y = curr_y - 15
            c.setFillColor(self.cor_badge_x)
            c.roundRect(badge_x, badge_y, badge_size, badge_size, 4, stroke=0, fill=1)

            c.setFont(FONTE_BOLD, 17)
            c.setFillColor(colors.white)
            c.drawCentredString(badge_x + (badge_size / 2.0), badge_y + 7.5, "X")

            c.setFont(FONTE_BOLD, 28)
            c.setFillColor(colors.black)
            c.drawString(badge_x + badge_size + 14, curr_y - 16, formatar_moeda(val_parc))

        c.restoreState()

    def desenhar_etiqueta_eletros_peq(
        self,
        c: canvas.Canvas,
        x: float,
        y: float,
        w: float,
        h: float,
        item: Dict[str, Any]
    ):
        """
        Desenha 1 etiqueta ELETROS PEQ (A4 Paisagem - grade 2x2).
        """
        c.saveState()

        m = 8
        bx = x + m
        by = y + m
        bw = w - (2 * m)
        bh = h - (2 * m)

        c.setStrokeColor(self.cor_borda)
        c.setLineWidth(3.0)
        c.roundRect(bx, by, bw, bh, 6, stroke=1, fill=0)

        # Header do Produto
        hdr_h = 50
        hdr_y = by + bh - hdr_h - 6
        hdr_x = bx + 6
        hdr_w = bw - 12

        c.setStrokeColor(self.cor_borda)
        c.setLineWidth(2.0)
        c.roundRect(hdr_x, hdr_y, hdr_w, hdr_h, 5, stroke=1, fill=0)

        cod = str(item.get('codigo', '')).strip()
        descr = str(item.get('descricao', '')).strip().upper()

        c.setFillColor(colors.HexColor("#B45309"))
        c.setFont(FONTE_BOLD, 10.5)
        c.drawString(hdr_x + 10, hdr_y + 32, f"CÓDIGO: {cod}")

        c.setFillColor(colors.HexColor("#0F172A"))
        f_size = 12 if len(descr) > 34 else 14
        c.setFont(FONTE_BOLD, f_size)
        c.drawString(hdr_x + 10, hdr_y + 12, descr[:36])

        # Corpo
        body_y = by + 6
        body_h = hdr_y - body_y - 4
        left_w = 175
        right_x = hdr_x + left_w + 10
        right_w = bw - 16 - left_w

        # Logo
        logo_usada = self.logo_pequena if os.path.exists(self.logo_pequena) else config.DEFAULT_LOGO_PEQUENA
        if not os.path.exists(logo_usada):
            logo_usada = config.DEFAULT_LOGO_GRANDE

        if os.path.exists(logo_usada):
            logo_w = 160
            logo_h = 105
            logo_x = hdr_x + ((left_w - logo_w) / 2.0)
            logo_y = body_y + body_h - logo_h - 4
            try:
                c.drawImage(logo_usada, logo_x, logo_y, width=logo_w, height=logo_h, preserveAspectRatio=True, mask='auto')
            except Exception:
                pass

        preco_total = float(item.get('preco_total') or item.get('preco_por') or item.get('preco_vista') or 0.0)
        c.setFont(FONTE_BOLD, 10)
        c.setFillColor(colors.HexColor("#1E293B"))
        c.drawString(hdr_x + 10, body_y + 60, "PREÇO TOTAL:")

        c.setFont(FONTE_BOLD, 32)
        c.setFillColor(self.cor_preco)
        c.drawString(hdr_x + 10, body_y + 26, formatar_moeda(preco_total))

        # Parcelas à Direita
        start_parc_y = hdr_y - 24
        row_step = 62

        for idx, parc in enumerate(self.parcelas[:3]):
            curr_y = start_parc_y - (idx * row_step)
            val_parc = preco_total / parc if parc > 0 else 0.0

            c.setFont(FONTE_BOLD, 26)
            c.setFillColor(colors.black)
            c.drawString(right_x + 2, curr_y - 16, f"{parc:2d}")

            badge_size = 22
            badge_x = right_x + 38
            badge_y = curr_y - 14
            c.setFillColor(self.cor_badge_x)
            c.roundRect(badge_x, badge_y, badge_size, badge_size, 3, stroke=0, fill=1)

            c.setFont(FONTE_BOLD, 13)
            c.setFillColor(colors.white)
            c.drawCentredString(badge_x + (badge_size / 2.0), badge_y + 5.5, "X")

            c.setFont(FONTE_BOLD, 22)
            c.setFillColor(colors.black)
            c.drawString(badge_x + badge_size + 8, curr_y - 14, formatar_moeda(val_parc))

        c.restoreState()

    def gerar_pdf(self, itens: List[Dict[str, Any]], modelo: str = 'COMPLETA') -> str:
        if not itens:
            raise ValueError("Nenhum item informado para geração das etiquetas.")

        lista_expandida = []
        for it in itens:
            qtd = int(it.get('quantidade', 1))
            for _ in range(max(1, qtd)):
                lista_expandida.append(it)

        if modelo == 'ELETROS_PEQ':
            page_w, page_h = landscape(A4)
            c = canvas.Canvas(self.caminho_saida, pagesize=(page_w, page_h))
            half_w = page_w / 2.0
            half_h = page_h / 2.0

            total_itens = len(lista_expandida)
            for idx in range(0, total_itens, 4):
                chunk = lista_expandida[idx:idx+4]
                posicoes = [
                    (0, half_h), (half_w, half_h),
                    (0, 0), (half_w, 0)
                ]
                for p_idx, item in enumerate(chunk):
                    px, py = posicoes[p_idx]
                    self.desenhar_etiqueta_eletros_peq(c, px, py, half_w, half_h, item)
                c.showPage()
            c.save()
            return self.caminho_saida
        else:
            page_w, page_h = A4
            c = canvas.Canvas(self.caminho_saida, pagesize=(page_w, page_h))
            half_h = page_h / 2.0

            total_itens = len(lista_expandida)
            for idx in range(0, total_itens, 2):
                chunk = lista_expandida[idx:idx+2]

                c.setStrokeColor(colors.HexColor("#CBD5E1"))
                c.setLineWidth(0.8)
                c.setDash(4, 4)
                c.line(10, half_h, page_w - 10, half_h)
                c.setDash()

                if len(chunk) >= 1:
                    if modelo == 'DE_POR':
                        self.desenhar_etiqueta_de_por(c, 0, half_h, page_w, half_h, chunk[0])
                    else:
                        self.desenhar_etiqueta_completa(c, 0, half_h, page_w, half_h, chunk[0])

                if len(chunk) >= 2:
                    if modelo == 'DE_POR':
                        self.desenhar_etiqueta_de_por(c, 0, 0, page_w, half_h, chunk[1])
                    else:
                        self.desenhar_etiqueta_completa(c, 0, 0, page_w, half_h, chunk[1])

                c.showPage()
            c.save()
            return self.caminho_saida
