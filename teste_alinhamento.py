"""
Teste do novo layout ajustado conforme solicitação do usuário:
- Topo: Caixa branca com borda laranja (SEM barra preta), Código na linha de cima, Descrição na linha de baixo.
- Lado Direito: PREÇO TOTAL em VERMELHO GIGANTE, linha divisória, 3 parcelas com badge [X] na cor escolhida.
- Lado Esquerdo: Logo da campanha perfeitamente alinhada.
- Alinhamento milimétrico exato e harmonioso.
"""

import os
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib import colors
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm

FONTE_BOLD = "Helvetica-Bold"
FONTE_REGULAR = "Helvetica"

def formatar_moeda(valor: float) -> str:
    try:
        val_float = float(valor)
        return f"R$ {val_float:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    except Exception:
        return "R$ 0,00"

def gerar_teste():
    pdf_path = r"D:\PROGRAMACOES\ICOMPANY\GERADOR_ETIQUETAS_PROMOCIONAIS\teste_alinhamento_perfeito.pdf"
    page_w, page_h = A4
    half_h = page_h / 2.0  # 420.94 pt

    c = canvas.Canvas(pdf_path, pagesize=A4)

    itens = [
        {
            'codigo': '06714',
            'descricao': 'AP.JT.OXFORD 20PC MO.BRISA AW205903',
            'preco_total': 432.00,
            'parcelas': [10, 8, 6]
        },
        {
            'codigo': '06685',
            'descricao': 'AP.JT.OXFORD 30PC MO.TATTOO GX302414',
            'preco_total': 1080.00,
            'parcelas': [10, 8, 6]
        }
    ]

    cor_borda = colors.HexColor("#FF9900")
    cor_badge_x = colors.HexColor("#0070C0") # Azul oficial ou escolhida
    cor_preco = colors.HexColor("#D32F2F")   # Vermelho vivo do print

    for p_idx, it in enumerate(itens):
        y_offset = half_h if p_idx == 0 else 0.0

        # Margem de respiro
        m = 10
        bx = m
        by = y_offset + m
        bw = page_w - (2 * m)
        bh = half_h - (2 * m)

        # 1. Borda externa na cor da campanha
        c.setStrokeColor(cor_borda)
        c.setLineWidth(4.0)
        c.roundRect(bx, by, bw, bh, 8, stroke=1, fill=0)

        # 2. Header do Produto (Fundo Branco com Borda na cor da Campanha)
        hdr_h = 66
        hdr_y = by + bh - hdr_h - 10
        hdr_x = bx + 10
        hdr_w = bw - 20

        # Caixa com borda laranja e fundo branco
        c.setStrokeColor(cor_borda)
        c.setLineWidth(2.5)
        c.roundRect(hdr_x, hdr_y, hdr_w, hdr_h, 6, stroke=1, fill=0)

        # Linha 1: Código do Produto (em cima)
        c.setFillColor(colors.HexColor("#B45309")) # Âmbar/Laranja escuro
        c.setFont(FONTE_BOLD, 13)
        c.drawString(hdr_x + 16, hdr_y + 42, f"CÓDIGO: {it['codigo']}")

        # Linha 2: Descrição do Produto (em baixo, fonte grande preta)
        c.setFillColor(colors.HexColor("#0F172A"))
        descr = it['descricao']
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
        logo_path = r"D:\PROGRAMACOES\ICOMPANY\GERADOR_ETIQUETAS_PROMOCIONAIS\assets\image1.png"
        if os.path.exists(logo_path):
            logo_w = 215
            logo_h = 165
            logo_x = hdr_x + ((left_w - logo_w) / 2.0)
            logo_y = body_y + ((body_h - logo_h) / 2.0) + 8
            c.drawImage(logo_path, logo_x, logo_y, width=logo_w, height=logo_h, preserveAspectRatio=True, mask='auto')

        # Rodapé da Coluna Esquerda
        c.setFont(FONTE_BOLD, 8.5)
        c.setFillColor(colors.HexColor("#64748B"))
        c.drawCentredString(hdr_x + (left_w / 2.0), body_y + 8, "LOJAS NORDESTINA • SHOW DE PRÊMIOS DA VIRADA")

        # Coluna Direita: PREÇO TOTAL (VERMELHO) + 3 PARCELAS
        preco_y = hdr_y - 68
        c.setFont(FONTE_BOLD, 13)
        c.setFillColor(colors.HexColor("#1E293B"))
        c.drawString(right_x, preco_y + 42, "PREÇO TOTAL:")

        # Preço Total em Vermelho Gigante
        c.setFont(FONTE_BOLD, 46)
        c.setFillColor(cor_preco)
        c.drawString(right_x, preco_y - 4, formatar_moeda(it['preco_total']))

        # Linha divisória sutil abaixo do preço
        c.setStrokeColor(colors.HexColor("#E2E8F0"))
        c.setLineWidth(1.2)
        c.line(right_x, preco_y - 16, right_x + right_w - 6, preco_y - 16)

        # 3 Parcelas com Alinhamento Perfeito
        start_parc_y = preco_y - 28
        row_step = 54

        for idx, parc in enumerate(it['parcelas']):
            curr_y = start_parc_y - (idx * row_step)
            val_parc = it['preco_total'] / parc if parc > 0 else 0.0

            # Número da parcela (ex: 10, 8, 6)
            c.setFont(FONTE_BOLD, 34)
            c.setFillColor(colors.black)
            c.drawString(right_x + 4, curr_y - 18, f"{parc:2d}")

            # Badge [X] na cor escolhida
            badge_size = 28
            badge_x = right_x + 54
            badge_y = curr_y - 15
            c.setFillColor(cor_badge_x)
            c.roundRect(badge_x, badge_y, badge_size, badge_size, 4, stroke=0, fill=1)

            # Letra X branca centralizada no badge
            c.setFont(FONTE_BOLD, 17)
            c.setFillColor(colors.white)
            c.drawCentredString(badge_x + (badge_size / 2.0), badge_y + 7.5, "X")

            # Valor da parcela
            c.setFont(FONTE_BOLD, 28)
            c.setFillColor(colors.black)
            c.drawString(badge_x + badge_size + 14, curr_y - 16, formatar_moeda(val_parc))

    # Linha pontilhada no centro da folha A4 com guia de corte
    c.setStrokeColor(colors.HexColor("#CBD5E1"))
    c.setLineWidth(0.8)
    c.setDash(4, 4)
    c.line(10, half_h, page_w - 10, half_h)
    c.setDash()

    c.setFont("Helvetica", 8)
    c.setFillColor(colors.HexColor("#94A3B8"))
    c.drawString(15, half_h + 3, "✂ CORTE CENTRAL")
    c.drawRightString(page_w - 15, half_h + 3, "✂ CORTE CENTRAL")

    c.save()
    print("PDF teste_alinhamento_perfeito.pdf gerado com sucesso!")

gerar_teste()
