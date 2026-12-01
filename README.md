# Gerador de Etiquetas Promocionais - Lojas Nordestina (iCompany ERP)

Sistema desktop desenvolvido especialmente para a gestão, coleta de estoque e geração automatizada de etiquetas de preço promocionais para as **Lojas Nordestina**, integrado ao banco de dados PostgreSQL do **iCompany ERP**.

---

## 🎯 Principais Funcionalidades

1. **Coleta Inteligente de Estoque:**
   - **Regra Especial de Viana (00):** Permite filtrar especificamente entre **Viana - Loja** (`c_estloja > 0`), **Viana - Depósito** (`c_estdep > 0`) ou **Viana - Geral** (`(c_estloja + c_estdep) > 0`).
   - **Demais Filiais:** (Barra do Sol, Matinha, Olinda Nova, Pedro do Rosário, São Bento, Bequimão, Monção, Arari, Vitória do Mearim, Penalva) consultam todo o estoque da loja automaticamente.
   - Busca instantânea por Código, Descrição, Referência ou Código de Barras.
   - Filtro para exibir apenas produtos com saldo disponível ou catálogo completo.

2. **Suporte aos 3 Modelos Oficiais de Etiquetas:**
   - **COMPLETA (Produtos Maiores):** Formato A4 Retrato com 2 etiquetas grandes por folha, código/nome em tarja preta, preço total em destaque e parcelamento em 3 formas (10x, 8x, 6x).
   - **DE POR (Avaria / Descontos Especiais):** Formato A4 Retrato com 2 etiquetas por folha, exibindo o Preço original "DE: R$ ...", o Preço com desconto "POR: R$ ..." em destaque e as 3 formas de parcelamento calculadas sobre o valor com desconto.
   - **ETIQUETAS ELETROS PEQ (Menores):** Formato A4 Paisagem com 4 etiquetas por folha (grade 2x2), logotipo compacto, código/nome, preço total e 3 parcelas.

3. **Segurança e Níveis de Acesso (Filial vs. Administrador):**
   - **Modo Filial (Operacional):** O executável na área de trabalho das filiais abre diretamente pronto para consulta de estoque e impressão das etiquetas. Por segurança, todos os campos da identidade visual (logo, cores, parcelas, vigência e publicação) ficam em modo somente leitura para as filiais.
   - **Modo Administrador (Josiane & Evandro):** Apenas os usuários administradores **Josiane** e **Evandro** podem alterar logotipo, cores e vigência. A autenticação utiliza o usuário e senha cadastrados no próprio banco PostgreSQL do iCompany (`a_usuari`).
   - **Vigência da Campanha (Data Inicial e Final):** Permite definir o período de início e fim da campanha. O sistema exibe um badge visual em tempo real indicando se a campanha está **Vigente**, **Futura** ou **Expirada**. Caso uma filial tente imprimir fora da vigência, o sistema exibe um alerta preventivo.

4. **Customização Visual da Campanha (Admin):**
   - **Nome da Campanha:** Editável no topo (ex: *Show de Prêmios da Virada*, *Black Friday*, *Liquida Nordestina*).
   - **Logo da Campanha:** Carrega a arte oficial em alta resolução, permitindo alterar para qualquer imagem PNG/JPG e publicando centralizado no banco de dados para todas as filiais.
   - **Bordas Coloridas e Badge [X]:** Seletores de cores para a borda externa e para o badge do multiplicador de parcelas `[X]`.
   - **Parcelamento Flexível:** Configuração das quantidades de parcelas (padrão: 10x, 8x e 6x).
   - **Botões Rápidos de Avaria:** Permite aplicar descontos rápidos (-10%, -20%, -30%, -40%) com um único clique.

5. **Saídas de Impressão:**
   - **Pré-visualização 100% Fiel:** Renderiza a página real do PDF diretamente dentro do app com qualidade máxima e alinhamento milimétrico idêntico ao papel.
   - **Imprimir Agora:** Botão para disparo direto à impressora padrão do Windows.
   - **Gerar PDF (A4):** Arquivo PDF gerado via ReportLab com linhas guias pontilhadas para corte.
   - **Exportar Excel (.xlsx):** Gera a planilha Excel preenchida no modelo exato das 3 abas enviadas (`COMPLETA`, `DE POR`, `ETIQUETAS ELETROS PEQ`).

---

## 📁 Estrutura de Arquivos

```
D:\PROGRAMACOES\ICOMPANY\GERADOR_ETIQUETAS_PROMOCIONAIS\
├── app.py                         # Interface gráfica principal (CustomTkinter)
├── config.py                      # Configurações do banco, filiais e campanhas
├── database.py                    # Camada de dados e consultas PostgreSQL iCompany
├── etiquetas_pdf.py               # Motor de desenho e paginação PDF (A4 2x e 4x)
├── etiquetas_excel.py             # Exportador oficial para planilha Excel (.xlsx)
├── criar_atalho.py                # Script utilitário para criar atalho na Área de Trabalho
├── INICIAR_GERADOR_ETIQUETAS.bat  # Inicializador rápido para Windows
├── assets\
│   ├── image1.png                 # Logo da campanha em alta resolução (Grande)
│   ├── image2.png                 # Logo da campanha compacta (Pequena)
│   └── modelo_etiquetas_base.xlsx # Template base da planilha Excel
└── README.md                      # Documentação do projeto
```

---

## 🚀 Como Executar

Existem três maneiras simples de iniciar o aplicativo:

1. **Pelo Atalho na Área de Trabalho:**
   - Dê um duplo clique no atalho **`iCompany - Gerador de Etiquetas Promocionais`** na Área de Trabalho.

2. **Pelo arquivo executável (.bat):**
   - Acesse `D:\PROGRAMACOES\ICOMPANY\GERADOR_ETIQUETAS_PROMOCIONAIS` e clique duas vezes em `INICIAR_GERADOR_ETIQUETAS.bat`.

3. **Pelo Terminal / Prompt:**
   ```bash
   py -3.11 D:\PROGRAMACOES\ICOMPANY\GERADOR_ETIQUETAS_PROMOCIONAIS\app.py
   ```
