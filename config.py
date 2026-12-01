"""
Configurações do Gerador de Etiquetas Promocionais - iCompany ERP
Lojas Nordestina
"""

import os

# Diretórios
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
DEFAULT_LOGO_GRANDE = os.path.join(ASSETS_DIR, "image1.png")
DEFAULT_LOGO_PEQUENA = os.path.join(ASSETS_DIR, "image2.png")

# Banco de Dados PostgreSQL (iCompany)
DB_CONFIG = {
    'host': os.getenv('DB_HOST', '192.168.94.2'),
    'port': int(os.getenv('DB_PORT', 5432)),
    'user': os.getenv('DB_USER', 'icomp'),
    'password': os.getenv('DB_PASSWORD', 'icompdbpw'),
    'database': os.getenv('DB_NAME', 'ln'),
    'connect_timeout': 5
}

# Mapeamento Oficial de Filiais e Regras de Estoque
# Viana (00) tem estoque separado de Loja e Depósito
FILIAIS = [
    {
        'id': '00-L',
        'c_fil': '00',
        'tipo': 'L',
        'nome': 'Viana - Loja',
        'descricao': 'Viana Matriz (Apenas Estoque Loja)',
        'filtro_sql': 'e.c_estloja > 0'
    },
    {
        'id': '00-D',
        'c_fil': '00',
        'tipo': 'D',
        'nome': 'Viana - Depósito',
        'descricao': 'Viana Fazenda São João (Apenas Estoque Depósito)',
        'filtro_sql': 'e.c_estdep > 0'
    },
    {
        'id': '00-T',
        'c_fil': '00',
        'tipo': 'T',
        'nome': 'Viana - Geral (Loja + Depósito)',
        'descricao': 'Viana Matriz (Todo o Estoque)',
        'filtro_sql': '(e.c_estloja + e.c_estdep) > 0'
    },
    {
        'id': '04',
        'c_fil': '04',
        'tipo': 'L',
        'nome': 'Barra do Sol',
        'descricao': 'Filial 04 - Barra do Sol',
        'filtro_sql': '(e.c_estloja + e.c_estdep) > 0'
    },
    {
        'id': '07',
        'c_fil': '07',
        'tipo': 'L',
        'nome': 'Matinha',
        'descricao': 'Filial 07 - Matinha',
        'filtro_sql': '(e.c_estloja + e.c_estdep) > 0'
    },
    {
        'id': '08',
        'c_fil': '08',
        'tipo': 'L',
        'nome': 'Olinda Nova',
        'descricao': 'Filial 08 - Olinda Nova',
        'filtro_sql': '(e.c_estloja + e.c_estdep) > 0'
    },
    {
        'id': '06',
        'c_fil': '06',
        'tipo': 'L',
        'nome': 'Pedro do Rosário',
        'descricao': 'Filial 06 - Pedro do Rosário',
        'filtro_sql': '(e.c_estloja + e.c_estdep) > 0'
    },
    {
        'id': '10',
        'c_fil': '10',
        'tipo': 'L',
        'nome': 'São Bento',
        'descricao': 'Filial 10 - São Bento',
        'filtro_sql': '(e.c_estloja + e.c_estdep) > 0'
    },
    {
        'id': '12',
        'c_fil': '12',
        'tipo': 'L',
        'nome': 'Bequimão',
        'descricao': 'Filial 12 - Bequimão',
        'filtro_sql': '(e.c_estloja + e.c_estdep) > 0'
    },
    {
        'id': '11',
        'c_fil': '11',
        'tipo': 'L',
        'nome': 'Monção',
        'descricao': 'Filial 11 - Monção',
        'filtro_sql': '(e.c_estloja + e.c_estdep) > 0'
    },
    {
        'id': '09',
        'c_fil': '09',
        'tipo': 'L',
        'nome': 'Arari',
        'descricao': 'Filial 09 - Arari',
        'filtro_sql': '(e.c_estloja + e.c_estdep) > 0'
    },
    {
        'id': '05',
        'c_fil': '05',
        'tipo': 'L',
        'nome': 'Vitória do Mearim',
        'descricao': 'Filial 05 - Vitória do Mearim',
        'filtro_sql': '(e.c_estloja + e.c_estdep) > 0'
    },
    {
        'id': '03',
        'c_fil': '03',
        'tipo': 'L',
        'nome': 'Penalva',
        'descricao': 'Filial 03 - Penalva',
        'filtro_sql': '(e.c_estloja + e.c_estdep) > 0'
    }
]

# Configurações Padrão de Campanha
CAMPANHA_PADRAO = {
    'nome': 'SHOW DE PRÊMIOS DA VIRADA',
    'cor_borda': '#FF9900',       # Cor da borda principal
    'cor_badge_vezes': '#0070C0',  # Cor do fundo da letra 'X' (vezes)
    'cor_preco_destaque': '#E60000', # Cor do preço total ou "POR:"
    'cor_tarja_codigo': '#000000', # Cor da barra de código/descrição
    'parcelas': [10, 8, 6],       # Padrão: 10x, 8x, 6x
    'data_inicio': '01/12/2026',  # Início da vigência
    'data_fim': '31/12/2026'      # Fim da vigência
}

# Paleta rápida de cores para campanhas
PALETA_CORES_CAMPANHA = [
    {'nome': 'Laranja Show de Prêmios', 'hex': '#FF9900'},
    {'nome': 'Amarelo Ouro', 'hex': '#FFC000'},
    {'nome': 'Vermelho Promoção', 'hex': '#D32F2F'},
    {'nome': 'Azul Nordestina', 'hex': '#0070C0'},
    {'nome': 'Verde Liquida', 'hex': '#2E7D32'},
    {'nome': 'Roxo Black Friday', 'hex': '#6A1B9A'},
    {'nome': 'Preto Elegance', 'hex': '#212121'}
]

# Modelos de Etiquetas Disponíveis
MODELOS_ETIQUETA = {
    'COMPLETA': {
        'nome': 'COMPLETA (Produtos Maiores)',
        'descricao': 'A4 Retrato - 2 etiquetas por folha com Preço Total e 3 parcelas',
        'por_pagina': 2,
        'orientacao': 'portrait'
    },
    'DE_POR': {
        'nome': 'DE POR (Avaria / Desconto)',
        'descricao': 'A4 Retrato - 2 etiquetas por folha com Preço DE e Preço POR',
        'por_pagina': 2,
        'orientacao': 'portrait'
    },
    'ELETROS_PEQ': {
        'nome': 'ETIQUETAS ELETROS PEQ (Menores)',
        'descricao': 'A4 Paisagem - 4 etiquetas por folha (grade 2x2) para eletros e itens menores',
        'por_pagina': 4,
        'orientacao': 'landscape'
    }
}
