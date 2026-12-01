"""
Exportador de Etiquetas para Excel (.xlsx)
Preenche o modelo oficial de impressão com fórmulas, valores e produtos selecionados.
Lojas Nordestina
"""

import os
import shutil
import zipfile
import xml.etree.ElementTree as ET
from typing import List, Dict, Any, Optional
import openpyxl

import config

TEMPLATE_PATH = os.path.join(config.ASSETS_DIR, "modelo_etiquetas_base.xlsx")

def exportar_para_excel(
    itens: List[Dict[str, Any]],
    modelo: str,
    caminho_saida: str,
    parcelas: Optional[List[int]] = None
) -> str:
    """
    Exporta os itens selecionados para a planilha Excel baseada no template original.
    """
    if not os.path.exists(TEMPLATE_PATH):
        raise FileNotFoundError(f"Arquivo modelo base não encontrado em {TEMPLATE_PATH}")

    p_list = parcelas or [10, 8, 6]
    shutil.copyfile(TEMPLATE_PATH, caminho_saida)
    
    wb = openpyxl.load_workbook(caminho_saida)

    # Identifica a aba correspondente
    if modelo == 'DE_POR':
        sheet_name = 'DE POR'
        if sheet_name in wb.sheetnames:
            ws = wb[sheet_name]
            # Preenche até 2 etiquetas no template
            if len(itens) >= 1:
                it1 = itens[0]
                ws['C8'] = float(it1.get('preco_de') or it1.get('preco_vista') or 0.0)
                ws['F9'] = float(it1.get('preco_por') or it1.get('preco_promo') or 0.0)
                ws['F14'] = p_list[0]
                ws['F19'] = p_list[1]
                ws['F24'] = p_list[2]

            if len(itens) >= 2:
                it2 = itens[1]
                ws['C36'] = float(it2.get('preco_de') or it2.get('preco_vista') or 0.0)
                ws['F37'] = float(it2.get('preco_por') or it2.get('preco_promo') or 0.0)
                ws['F42'] = p_list[0]
                ws['F47'] = p_list[1]
                ws['F52'] = p_list[2]

    elif modelo == 'ELETROS_PEQ':
        sheet_name = 'ETIQUETAS ELETROS PEQ'
        if sheet_name in wb.sheetnames:
            ws = wb[sheet_name]
            # Grade 2x2
            # 1: Topo-Esquerda
            if len(itens) >= 1:
                it1 = itens[0]
                ws['C6'] = float(it1.get('preco_total') or it1.get('preco_vista') or 0.0)
                ws['C9'] = p_list[0]
                ws['C11'] = p_list[1]
                ws['C13'] = p_list[2]

            # 2: Topo-Direita
            if len(itens) >= 2:
                it2 = itens[1]
                ws['I6'] = float(it2.get('preco_total') or it2.get('preco_vista') or 0.0)
                ws['I9'] = p_list[0]
                ws['I11'] = p_list[1]
                ws['I13'] = p_list[2]

            # 3: Fundo-Esquerda
            if len(itens) >= 3:
                it3 = itens[2]
                ws['C21'] = float(it3.get('preco_total') or it3.get('preco_vista') or 0.0)
                ws['C24'] = p_list[0]
                ws['C26'] = p_list[1]
                ws['C28'] = p_list[2]

            # 4: Fundo-Direita
            if len(itens) >= 4:
                it4 = itens[3]
                ws['I21'] = float(it4.get('preco_total') or it4.get('preco_vista') or 0.0)
                ws['I24'] = p_list[0]
                ws['I26'] = p_list[1]
                ws['I28'] = p_list[2]

    else: # COMPLETA
        sheet_name = 'COMPLETA'
        if sheet_name in wb.sheetnames:
            ws = wb[sheet_name]
            if len(itens) >= 1:
                it1 = itens[0]
                ws['F9'] = float(it1.get('preco_total') or it1.get('preco_vista') or 0.0)
                ws['F14'] = p_list[0]
                ws['F19'] = p_list[1]
                ws['F24'] = p_list[2]

            if len(itens) >= 2:
                it2 = itens[1]
                ws['F37'] = float(it2.get('preco_total') or it2.get('preco_vista') or 0.0)
                ws['F43'] = p_list[0]
                ws['F48'] = p_list[1]
                ws['F53'] = p_list[2]

    wb.save(caminho_saida)
    return caminho_saida
