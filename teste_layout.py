"""
Teste de refinamento milimétrico do layout PDF
Gera etiqueta COMPLETA idêntica ao Excel, preenchendo os 420pt de altura.
"""

import sys
sys.path.append(r"D:\PROGRAMACOES\ICOMPANY\GERADOR_ETIQUETAS_PROMOCIONAIS")

from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.pdfgen import canvas
import os
import config

def formatar_moeda(val):
    return f"R$ {float(val):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")

def gerar_teste_layout():
    pdf_path = r"D:\PROGRAMACOES\ICOMPANY\GERADOR_ETIQUETAS_PROMOCIONAIS\teste_excel_match.pdf"
    page_w, page_h = A4
    half_h = page_h / 2.0  # 420.94 pt

    c = canvas.Canvas(pdf_path, pagesize=A4)

    itens = [
        {
            'codigo': '07908',
            'descricao': 'ABRIDOR TRAMONTINA DE GARRAFA HARMONIZ',
            'preco_total': 152.00,
            'parcelas': [10, 8, 6]
        },
        {
            'codigo': '89813',
            'descricao': 'ANT.SKY PRE-PAGO FLEX HD',
            'preco_total': 399.92,
            'parcelas': [10, 8, 6]
        }
    ]

    for p_idx, it in enumerate(itens):
        y_offset = half_h if p_idx == 0 else 0.0

        # Margem de respiro externa
        m = 8
        bx = m
        by = y_offset + m
        bw = page_w - (2 * m)
        bh = half_h - (2 * m)

        # 1. Borda externa na cor da campanha
        cor_borda = colors.HexColor("#FF9900")
        c.setStrokeColor(cor_borda)
        c.setLineWidth(4.0)
        c.roundRect(bx, by, bw, bh, 8, stroke=1, fill=0)

        # 2. Header do Produto (Topo, largura total)
        # Altura: 70pt
        hdr_h = 68
        hdr_y = by + bh - hdr_h - 8
        hdr_x = bx + 8
        hdr_w = bw - 16

        c.setFillColor(colors.black)
        c.roundRect(hdr_x, hdr_y, hdr_w, hdr_h, 6, stroke=0, fill=1)

        # Texto do Produto
        c.setFillColor(colors.HexColor("#FBBF24")) # Amarelo ouro para o código
        c.setFont("Helvetica-Bold", 13)
        c.drawString(hdr_x + 14, hdr_y + 44, f"CÓDIGO: {it['codigo']}")

        c.setFillColor(colors.white)
        c.setFont("Helvetica-Bold", 17)
        descr = it['descricao']
        if len(descr) > 42:
            descr = descr[:40] + "..."
        c.drawString(hdr_x + 14, hdr_y + 18, descr)

        # 3. Área Inferior (Restante da altura = ~320 pt)
        body_y = by + 12
        body_h = hdr_y - body_y - 8
        left_w = 230
        right_w = bw - 24 - left_w
        right_x = hdr_x + left_w + 12

        # Coluna Esquerda: LOGO DA CAMPANHA (Grande, ocupando o bloco)
        logo_path = config.DEFAULT_LOGO_GRANDE
        if os.path.exists(logo_path):
            logo_w = 215
            logo_h = 165
            logo_x = hdr_x + ((left_w - logo_w) / 2)
            logo_y = body_y + ((body_h - logo_h) / 2) + 10
            c.drawImage(logo_path, logo_x, logo_y, width=logo_w, height=logo_h, preserveAspectRatio=True, mask='auto')

        # Caixa com nome da loja / campanha no rodapé da coluna esquerda
        c.setFont("Helvetica-Bold", 9)
        c.setFillColor(colors.HexColor("#555555"))
        c.drawCentredString(hdr_x + (left_w / 2), body_y + 10, "LOJAS NORDESTINA • SHOW DE PRÊMIOS")

        # Coluna Direita: PREÇO TOTAL + 3 PARCELAS
        # Preço Total
        preco_y = hdr_y - 65
        c.setFont("Helvetica-Bold", 13)
        c.setFillColor(colors.black)
        c.drawString(right_x, preco_y + 38, "PREÇO TOTAL:")

        c.setFont("Helvetica-Bold", 46)
        c.setFillColor(colors.HexColor("#E60000")) # Vermelho vivo
        c.drawString(right_x, preco_y - 6, formatar_moeda(it['preco_total']))

        # Linha divisória sutil
        c.setStrokeColor(colors.HexColor("#E2E8F0"))
        c.setLineWidth(1.0)
        c.line(right_x, preco_y - 18, right_x + right_w - 10, preco_y - 18)

        # As 3 Parcelas (10x, 8x, 6x)
        start_parc_y = preco_y - 30
        row_step = 54 # Cada parcela tem 54 pt de altura

        for idx, parc in enumerate(it['parcelas']):
            curr_y = start_parc_y - (idx * row_step)
            val_parc = it['preco_total'] / parc

            # Número da parcela
            c.setFont("Helvetica-Bold", 34)
            c.setFillColor(colors.black)
            c.drawString(right_x + 5, curr_y - 18, f"{parc:2d}")

            # Badge do X
            badge_size = 28
            badge_x = right_x + 54
            badge_y = curr_y - 15
            c.setFillColor(colors.HexColor("#0070C0")) # Azul da campanha
            c.roundRect(badge_x, badge_y, badge_size, badge_size, 4, stroke=0, fill=1)

            c.setFont("Helvetica-Bold", 17)
            c.setFillColor(colors.white)
            c.drawCentredString(badge_x + (badge_size / 2), badge_y + 7, "X")

            # Valor da Parcela
            c.setFont("Helvetica-Bold", 28)
            c.setFillColor(colors.black)
            c.drawString(badge_x + badge_size + 12, curr_y - 16, formatar_moeda(val_parc))

    # Linha pontilhada no centro da folha A4
    c.setStrokeColor(colors.HexColor("#999999"))
    c.setLineWidth(0.8)
    c.setDash(4, 4)
    c.line(0, half_h, page_w, half_h)

    c.save()
    print("PDF teste_excel_match.pdf gerado com sucesso!")

gerar_teste_layout()
