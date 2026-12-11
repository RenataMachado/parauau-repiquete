"""
Parauaú Repiquete, Global Solution 2026.2, CitizenTech
Statistical Computing With R & Python

Análise descritiva da série hidrológica do rio Jacupiranga, em Pariquera-Açu
(SP), usada para dimensionar um sistema de alerta de cheia para comunidades
ribeirinhas do Vale do Ribeira.

Aluna: Renata Karoline Ruela Machado
RM:    575149

Base de dados: base_parauau_repiquete_sibh.csv
    Dados reais e públicos, exportados do SIBH (Sistema de Informações
    Hidrológicas Básicas) da SP Águas / DAEE.
    Posto fluviométrico 4F-042 e posto pluviométrico F4-064, os dois em
    Pariquera-Açu, no rio Jacupiranga.
    Período: 11/05/2024 a 17/11/2026, uma linha por dia de calendário.
    Não há nenhum dado simulado ou fictício neste arquivo.

    Colunas:
        data            dia da medição, no formato AAAA-MM-DD
        nivel_m         nível do rio no dia, em metros, valor máximo das
                        leituras do dia, porque é o pico que decide se o rio
                        passou da cota; a média esconderia a cheia da madrugada
        chuva_local_mm  chuva acumulada no dia, em milímetros, soma das
                        leituras do dia

    Célula vazia significa dia sem leitura, e não medição igual a zero. Essa
    diferença é tratada no código e está explicada no relatório.

Como rodar:
    python analise_estatistica_parauau.py
    (o arquivo base_parauau_repiquete_sibh.csv precisa estar na mesma pasta)

Bibliotecas usadas: pandas, numpy e matplotlib.

O script responde, na ordem, aos itens 02, 03 e 04 do enunciado. Cada seção
está marcada com o número do item correspondente.
"""

import sys

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")           # salva os gráficos em arquivo, sem abrir janela
import matplotlib.pyplot as plt

# Garante que os acentos saiam corretos também no terminal do Windows.
try:
    sys.stdout.reconfigure(encoding="utf-8")
except (AttributeError, ValueError):
    pass

# ---------------------------------------------------------------------------
# Configuração
# ---------------------------------------------------------------------------
ARQUIVO = "base_parauau_repiquete_sibh.csv"

# Cotas oficiais publicadas pela SP Águas para o rio Jacupiranga, em metros.
COTA_ATENCAO = 2.29
COTA_ALERTA = 2.70
COTA_EMERGENCIA = 3.10
COTA_EXTRAVASAMENTO = 3.50

# Cores definidas uma vez só, para os gráficos do relatório ficarem coerentes.
COR_NIVEL = "#1F6F8B"
COR_CHUVA = "#2E8B74"
COR_DISCRETA = "#B5651D"
COR_LINHA = "#A4303F"

pd.set_option("display.width", 120)
pd.set_option("display.max_columns", 20)


def titulo(texto):
    """Imprime um cabeçalho para separar as saídas no terminal."""
    print("\n" + "=" * 78)
    print(texto)
    print("=" * 78)


# ===========================================================================
# ITEM 01: a base de dados
# ===========================================================================
titulo("ITEM 01   BASE DE DADOS")

dados = pd.read_csv(ARQUIVO, parse_dates=["data"])
dados = dados.sort_values("data").drop_duplicates("data").reset_index(drop=True)
dados = dados.set_index("data")

# As colunas de medição vêm como texto quando existe célula vazia. Converto
# para número, e o que não for número vira ausente (NaN), nunca zero.
for coluna in ["nivel_m", "chuva_local_mm"]:
    dados[coluna] = pd.to_numeric(dados[coluna], errors="coerce")

print(f"Arquivo lido: {ARQUIVO}")
print(f"Período: {dados.index.min():%d/%m/%Y} a {dados.index.max():%d/%m/%Y}")
print(f"Dias de calendário no arquivo: {len(dados)}")
print(f"Dias com nível medido:         {int(dados['nivel_m'].notna().sum())}")
print(f"Dias com chuva medida:         {int(dados['chuva_local_mm'].notna().sum())}")
print("\nPrimeiras linhas:")
print(dados.head())

# Dia sem leitura fica ausente, nunca zero. Na chuva isso importa muito: zero
# quer dizer "não choveu" e ausente quer dizer "ninguém mediu". Trocar um pelo
# outro inventaria um dado que não existe.
print("\nValores ausentes por coluna:")
print(dados[["nivel_m", "chuva_local_mm"]].isna().sum())

# As variáveis contínuas do estudo.
nivel = dados["nivel_m"].dropna()
chuva = dados["chuva_local_mm"]

# A variável quantitativa DISCRETA é construída a partir da medição real:
# quantos dias de cada semana o rio esteve na cota de atenção ou acima dela.
# É uma contagem, então só assume valores inteiros de 0 a 7.
#
# Só entram as semanas com os sete dias medidos. Uma semana com três dias
# medidos poderia mostrar dois dias de alerta e parecer mais calma do que uma
# semana completa, o que seria um erro de comparação.
semana = pd.Grouper(freq="W-MON", label="left", closed="left")
dias_medidos = dados["nivel_m"].notna().groupby(semana).sum()
dias_em_atencao = (dados["nivel_m"] >= COTA_ATENCAO).groupby(semana).sum()
discreta = dias_em_atencao[dias_medidos == 7].astype(int)
discreta.name = "dias_acima_atencao_semana"

print(f"\nVariável discreta construída: dias por semana com o rio em "
      f"{COTA_ATENCAO:.2f} m ou acima")
print(f"Semanas completas, com os sete dias medidos: {len(discreta)} "
      f"de {len(dias_medidos)}")


# ===========================================================================
# ITEM 02: tabelas de distribuição de frequências
# ===========================================================================

def tabela_frequencias_discreta(serie, nome_valor):
    """Tabela de frequências de uma variável discreta, um valor por linha.

    fi      frequência absoluta        quantas vezes o valor aparece
    fr (%)  frequência relativa        fi dividido pelo total, em porcentagem
    Fi      frequência acumulada       soma dos fi até aquela linha
    Fr (%)  frequência relativa acum.  soma dos fr até aquela linha
    """
    fi = serie.value_counts().sort_index()
    # Garante que um valor possível que nunca ocorreu apareça com fi igual a 0.
    fi = fi.reindex(range(int(serie.min()), int(serie.max()) + 1), fill_value=0)
    total = int(fi.sum())
    tabela = pd.DataFrame({
        nome_valor: fi.index,
        "fi": fi.values,
        "fr (%)": (100 * fi.values / total).round(2),
        "Fi": np.cumsum(fi.values),
        "Fr (%)": np.cumsum(100 * fi.values / total).round(2),
    })
    return tabela, total


def tabela_frequencias_continua(serie):
    """Tabela de frequências de uma variável contínua, agrupada em classes.

    O número de classes vem da regra de Sturges:  k = 1 + 3,322 * log10(n)
    A amplitude de cada classe é a amplitude total dividida por k.
    O ponto médio de cada classe serve para interpretar a classe modal.
    """
    n = len(serie)
    k = int(round(1 + 3.322 * np.log10(n)))
    minimo, maximo = serie.min(), serie.max()
    amplitude_classe = (maximo - minimo) / k

    # right=False deixa o intervalo fechado à esquerda e aberto à direita,
    # que é a convenção [a, b) usada em aula.
    limites = [minimo + i * amplitude_classe for i in range(k + 1)]
    limites[-1] = maximo + 1e-9          # inclui o maior valor na última classe
    classes = pd.cut(serie, bins=limites, right=False)

    fi = classes.value_counts().sort_index()
    rotulos = [f"[{iv.left:.2f} ; {iv.right:.2f})" for iv in fi.index]
    pontos_medios = [(iv.left + iv.right) / 2 for iv in fi.index]

    tabela = pd.DataFrame({
        "classe (m)": rotulos,
        "ponto médio": np.round(pontos_medios, 3),
        "fi": fi.values,
        "fr (%)": (100 * fi.values / n).round(2),
        "Fi": np.cumsum(fi.values),
        "Fr (%)": np.cumsum(100 * fi.values / n).round(2),
    })
    return tabela, k, amplitude_classe


titulo("ITEM 02a   TABELA DE DISTRIBUIÇÃO DE FREQUÊNCIAS, VARIÁVEL DISCRETA")
print("Variável: dias por semana com o rio na cota de atenção (2,29 m) ou acima")
print("Tipo: quantitativa discreta, porque é uma contagem de dias, de 0 a 7")
print(f"Unidade de observação: a semana. n = {len(discreta)} semanas completas\n")

tab_disc, total_disc = tabela_frequencias_discreta(discreta, "dias na semana")
print(tab_disc.to_string(index=False))
print(f"\nTotal: {total_disc} semanas")

titulo("ITEM 02b   TABELA DE DISTRIBUIÇÃO DE FREQUÊNCIAS, VARIÁVEL CONTÍNUA")
print("Variável: nível diário do rio Jacupiranga, em metros")
print("Tipo: quantitativa contínua, porque pode assumir qualquer valor do intervalo")
print(f"Unidade de observação: o dia. n = {len(nivel)} dias medidos\n")

tab_cont, k_classes, amp_classe = tabela_frequencias_continua(nivel)
print(f"Regra de Sturges: k = 1 + 3,322 * log10({len(nivel)}) = {k_classes} classes")
print(f"Amplitude de cada classe: {amp_classe:.3f} m\n")
print(tab_cont.to_string(index=False))
print(f"\nTotal: {int(tab_cont['fi'].sum())} dias")


# ===========================================================================
# ITEM 03: dois gráficos, com variáveis diferentes
# ===========================================================================
titulo("ITEM 03   GRÁFICOS")

# --------------------------- Gráfico 1: histograma -------------------------
# Variável: nível do rio (contínua).
# Tipo: histograma, indicado para variável contínua agrupada em classes.
figura, eixo = plt.subplots(figsize=(10, 5.2))
eixo.hist(nivel, bins=k_classes, color=COR_NIVEL, edgecolor="white", linewidth=1.2)

for cota, nome, cor in [(COTA_ATENCAO, "Atenção 2,29 m", "#D98C00"),
                        (COTA_ALERTA, "Alerta 2,70 m", "#C0392B"),
                        (COTA_EXTRAVASAMENTO, "Extravasamento 3,50 m", "#6C3483")]:
    eixo.axvline(cota, color=cor, linestyle="--", linewidth=1.8, label=nome)

eixo.set_title("Gráfico 1   Distribuição do nível diário do rio Jacupiranga\n"
               "Pariquera-Açu (SP), 620 dias medidos entre 05/2024 e 11/2026",
               fontsize=12, fontweight="bold")
eixo.set_xlabel("Nível do rio (metros)", fontsize=11)
eixo.set_ylabel("Frequência absoluta (número de dias)", fontsize=11)
eixo.legend(title="Cotas oficiais SP Águas", fontsize=9, title_fontsize=9)
eixo.grid(axis="y", alpha=0.3)
eixo.set_axisbelow(True)
figura.text(0.99, 0.01, "Fonte: SIBH / SP Águas, posto 4F-042",
            ha="right", fontsize=8, color="#555555")
figura.tight_layout()
figura.savefig("grafico_1_histograma_nivel.png", dpi=150)
plt.close(figura)
print("Gráfico 1 salvo: grafico_1_histograma_nivel.png")
print("   variável: nível do rio (contínua)   |   tipo: histograma")

# --------------------- Gráfico 2: barras da chuva mensal -------------------
# Variável: chuva acumulada, diferente da do Gráfico 1.
# Tipo: barras verticais, indicado para comparar totais entre períodos.
chuva_mensal = chuva.resample("ME").sum(min_count=1).dropna()
rotulos_mes = [f"{d:%m/%y}" for d in chuva_mensal.index]

figura, eixo = plt.subplots(figsize=(10, 5.2))
eixo.bar(rotulos_mes, chuva_mensal.values, color=COR_CHUVA,
         edgecolor="white", linewidth=0.8)

media_mensal = chuva_mensal.mean()
eixo.axhline(media_mensal, color=COR_LINHA, linestyle="--", linewidth=1.8,
             label=f"Média do período: {media_mensal:.0f} mm")

eixo.set_title("Gráfico 2   Chuva mensal acumulada em Pariquera-Açu (SP)\n"
               "Posto pluviométrico F4-064, maio de 2024 a novembro de 2026",
               fontsize=12, fontweight="bold")
eixo.set_xlabel("Mês de referência (mês/ano)", fontsize=11)
eixo.set_ylabel("Chuva acumulada no mês (milímetros)", fontsize=11)
eixo.legend(fontsize=9)
eixo.grid(axis="y", alpha=0.3)
eixo.set_axisbelow(True)
plt.setp(eixo.get_xticklabels(), rotation=60, ha="right", fontsize=8)
figura.text(0.99, 0.01, "Fonte: SIBH / SP Águas, posto F4-064",
            ha="right", fontsize=8, color="#555555")
figura.tight_layout()
figura.savefig("grafico_2_barras_chuva_mensal.png", dpi=150)
plt.close(figura)
print("Gráfico 2 salvo: grafico_2_barras_chuva_mensal.png")
print("   variável: chuva acumulada (contínua)   |   tipo: barras verticais")

# ------------------ Gráfico 3 (complementar): variável discreta ------------
figura, eixo = plt.subplots(figsize=(10, 5.2))
eixo.bar(tab_disc["dias na semana"], tab_disc["fi"], color=COR_DISCRETA,
         edgecolor="white", linewidth=1.2)
for x, y in zip(tab_disc["dias na semana"], tab_disc["fi"]):
    eixo.text(x, y + 0.6, str(int(y)), ha="center", fontsize=9, color="#333333")

eixo.set_title("Gráfico 3   Dias por semana com o rio na cota de atenção ou acima\n"
               "80 semanas com os sete dias medidos",
               fontsize=12, fontweight="bold")
eixo.set_xlabel("Número de dias na semana com o nível em 2,29 m ou acima",
                fontsize=11)
eixo.set_ylabel("Frequência absoluta (número de semanas)", fontsize=11)
eixo.set_xticks(range(0, 8))
eixo.grid(axis="y", alpha=0.3)
eixo.set_axisbelow(True)
figura.text(0.99, 0.01, "Fonte: SIBH / SP Águas, posto 4F-042",
            ha="right", fontsize=8, color="#555555")
figura.tight_layout()
figura.savefig("grafico_3_barras_dias_alerta.png", dpi=150)
plt.close(figura)
print("Gráfico 3 salvo: grafico_3_barras_dias_alerta.png   (complementar)")

# ------------------ Gráfico 4 (complementar): boxplot por ano --------------
anos = sorted(nivel.index.year.unique())
grupos = [nivel[nivel.index.year == ano].values for ano in anos]

figura, eixo = plt.subplots(figsize=(10, 5.4))
# O nome do parâmetro de rótulos mudou entre versões do matplotlib, por isso os
# rótulos são definidos depois, com set_xticklabels, que funciona em todas.
caixa = eixo.boxplot(grupos, patch_artist=True,
                     medianprops=dict(color=COR_LINHA, linewidth=2))
eixo.set_xticks(range(1, len(anos) + 1))
eixo.set_xticklabels([str(a) for a in anos])
for retangulo in caixa["boxes"]:
    retangulo.set_facecolor(COR_NIVEL)
    retangulo.set_alpha(0.75)

eixo.axhline(COTA_ATENCAO, color="#D98C00", linestyle="--", linewidth=1.6,
             label="Cota de atenção 2,29 m")
eixo.set_title("Gráfico 4   Nível do rio por ano de medição\n"
               "Atenção: cada ano cobre meses diferentes, veja a Tabela de cobertura",
               fontsize=12, fontweight="bold")
eixo.set_xlabel("Ano de medição", fontsize=11)
eixo.set_ylabel("Nível do rio (metros)", fontsize=11)
eixo.legend(fontsize=9)
eixo.grid(axis="y", alpha=0.3)
eixo.set_axisbelow(True)
figura.text(0.99, 0.01, "Fonte: SIBH / SP Águas, posto 4F-042",
            ha="right", fontsize=8, color="#555555")
figura.tight_layout()
figura.savefig("grafico_4_boxplot_nivel_ano.png", dpi=150)
plt.close(figura)
print("Gráfico 4 salvo: grafico_4_boxplot_nivel_ano.png   (complementar)")


# ===========================================================================
# ITEM 04: duas análises univariadas com estatística descritiva
# ===========================================================================

def analise_univariada(serie, nome, unidade, e_continua, tabela_classes=None):
    """Calcula e imprime as medidas pedidas no item 04 do enunciado.

    a) tendência central: média, mediana e moda
    b) dispersão: máximo, mínimo, amplitude, variância, desvio padrão e
       coeficiente de variação
    c) separatrizes: quartis
    """
    s = serie.dropna()
    n = len(s)

    media = s.mean()
    mediana = s.median()
    moda = s.mode()                  # pode haver mais de uma moda

    maximo, minimo = s.max(), s.min()
    amplitude = maximo - minimo
    variancia = s.var(ddof=1)        # variância da amostra, divide por n - 1
    desvio = s.std(ddof=1)
    cv = 100 * desvio / media if media else np.nan

    q1 = s.quantile(0.25)
    q2 = s.quantile(0.50)
    q3 = s.quantile(0.75)
    diq = q3 - q1

    print(f"\nVariável: {nome}")
    print(f"Tipo: quantitativa {'contínua' if e_continua else 'discreta'}")
    print(f"n = {n} observações")

    print("\n   a) MEDIDAS DE TENDÊNCIA CENTRAL")
    print(f"      Média ................. {media:.4f} {unidade}")
    print(f"      Mediana ............... {mediana:.4f} {unidade}")
    if len(moda) == 1:
        print(f"      Moda .................. {moda.iloc[0]:.4f} {unidade}")
    else:
        valores = ", ".join(f"{m:.4f}" for m in moda)
        print(f"      Moda .................. {valores} {unidade} "
              f"({len(moda)} valores empatados)")

    if e_continua and tabela_classes is not None:
        linha = tabela_classes.loc[tabela_classes["fi"].idxmax()]
        print(f"      Classe modal .......... {linha['classe (m)']} {unidade}, "
              f"com fi = {int(linha['fi'])}")
        print("      Em variável contínua a classe modal informa mais do que a")
        print("      moda pontual, porque o valor exato quase não se repete.")

    print("\n   b) MEDIDAS DE DISPERSÃO")
    print(f"      Máximo ................ {maximo:.4f} {unidade}")
    print(f"      Mínimo ................ {minimo:.4f} {unidade}")
    print(f"      Amplitude total ....... {amplitude:.4f} {unidade}")
    print(f"      Variância ............. {variancia:.4f} {unidade}²")
    print(f"      Desvio padrão ......... {desvio:.4f} {unidade}")
    print(f"      Coef. de variação ..... {cv:.2f} %")
    if cv < 15:
        leitura = "baixa dispersão, série homogênea"
    elif cv <= 30:
        leitura = "dispersão média"
    else:
        leitura = "alta dispersão, série heterogênea"
    print(f"      Leitura do CV ......... {leitura}")

    print("\n   c) MEDIDAS SEPARATRIZES, QUARTIS")
    print(f"      Q1, primeiro quartil .. {q1:.4f} {unidade}   (25 % dos dados abaixo)")
    print(f"      Q2, segundo quartil ... {q2:.4f} {unidade}   (igual à mediana)")
    print(f"      Q3, terceiro quartil .. {q3:.4f} {unidade}   (75 % dos dados abaixo)")
    print(f"      Amplitude interquartil  {diq:.4f} {unidade}")

    # Assimetria pelo segundo coeficiente de Pearson:
    #     As = 3 * (média - mediana) / desvio padrão
    # Perto de zero indica distribuição equilibrada em torno do centro.
    pearson = 3 * (media - mediana) / desvio if desvio else np.nan
    if abs(pearson) < 0.15:
        forma = "aproximadamente simétrica"
    elif abs(pearson) < 1:
        forma = ("assimétrica moderada à direita" if pearson > 0
                 else "assimétrica moderada à esquerda")
    else:
        forma = ("assimétrica forte à direita" if pearson > 0
                 else "assimétrica forte à esquerda")

    print("\n   FORMA DA DISTRIBUIÇÃO")
    print(f"      Coef. de assimetria de Pearson   {pearson:+.4f}   ({forma})")
    # O coeficiente olha para o centro. A cauda é medida comparando as duas
    # pontas com os quartis, e é ela que importa num sistema de alerta.
    cauda_alta = maximo - q3
    cauda_baixa = q1 - minimo
    print(f"      Cauda superior (máx - Q3) ...... {cauda_alta:.4f} {unidade}")
    print(f"      Cauda inferior (Q1 - mín) ...... {cauda_baixa:.4f} {unidade}")
    if cauda_alta > 1.5 * cauda_baixa:
        print("      A cauda superior é bem mais longa: os valores extremos")
        print("      ficam todos do lado alto, que é o lado do risco.")

    return {
        "variável": nome, "n": n, "média": round(media, 4),
        "mediana": round(mediana, 4), "moda": "; ".join(f"{m:.2f}" for m in moda),
        "máximo": round(maximo, 4), "mínimo": round(minimo, 4),
        "amplitude": round(amplitude, 4), "variância": round(variancia, 4),
        "desvio padrão": round(desvio, 4), "CV (%)": round(cv, 2),
        "Q1": round(q1, 4), "Q2": round(q2, 4), "Q3": round(q3, 4),
        "DIQ": round(diq, 4), "assimetria de Pearson": round(pearson, 4),
    }


titulo("ITEM 04   ANÁLISE UNIVARIADA 1 DE 2")
resumo_nivel = analise_univariada(nivel, "Nível diário do rio Jacupiranga", "m",
                                  e_continua=True, tabela_classes=tab_cont)

titulo("ITEM 04   ANÁLISE UNIVARIADA 2 DE 2")
resumo_disc = analise_univariada(discreta,
                                 "Dias por semana com o rio em 2,29 m ou acima",
                                 "dias", e_continua=False)


# ===========================================================================
# Resultados de apoio ao relatório do item 05
# ===========================================================================
titulo("APOIO AO RELATÓRIO   frequência de excedência das cotas oficiais")

print(f"{'cota':<20}{'metros':>8}{'dias':>7}{'% dos dias medidos':>22}")
for nome, cota in [("Atenção", COTA_ATENCAO), ("Alerta", COTA_ALERTA),
                   ("Emergência", COTA_EMERGENCIA),
                   ("Extravasamento", COTA_EXTRAVASAMENTO)]:
    dias_acima = int((nivel >= cota).sum())
    print(f"{nome:<20}{cota:>8.2f}{dias_acima:>7}"
          f"{100 * dias_acima / len(nivel):>21.2f}%")

print("\nUm rio acima da cota de extravasamento em mais do que uns poucos por")
print("cento dos dias não é plausível. O indício estatístico é de que as cotas")
print("publicadas pertencem a outro zero de régua, de uma estação anterior no")
print("mesmo local, e não ao posto 4F-042 que gerou esta série.")

titulo("APOIO AO RELATÓRIO   cobertura da medição, dias medidos por mês")
cobertura = (nivel.notna().groupby([nivel.index.year, nivel.index.month])
             .sum().unstack(fill_value=0))
cobertura.index.name = "ano"
cobertura.columns.name = "mês"
print(cobertura.to_string())
print("\nA cobertura é desigual: 2024 não tem janeiro a abril, que são os meses")
print("mais chuvosos, e 2025 praticamente só tem esses meses. Por isso o")
print("Gráfico 4 não pode ser lido como tendência de alta do rio ao longo dos")
print("anos: a diferença entre os anos é, em boa parte, diferença de cobertura.")

titulo("APOIO AO RELATÓRIO   variação do nível em 24 horas")
variacao = nivel.diff().dropna()
print(f"n = {len(variacao)} variações diárias")
print(f"Média ................. {variacao.mean():+.4f} m")
print(f"Desvio padrão ......... {variacao.std(ddof=1):.4f} m")
print(f"Maior queda ........... {variacao.min():+.2f} m")
print(f"Maior subida .......... {variacao.max():+.2f} m")
subidas = int((variacao >= 0.30).sum())
print(f"Subidas de 0,30 m ou mais em 24 h: {subidas} dias "
      f"({100 * subidas / len(variacao):.1f} % dos dias)")

titulo("APOIO AO RELATÓRIO   chuva medida por ano")
print(f"{'ano':<6}{'dias medidos':>14}{'total (mm)':>12}{'equivale a (mm/ano)':>22}")
for ano, grupo in chuva.groupby(chuva.index.year):
    medidos = int(grupo.notna().sum())
    if medidos < 30:
        continue
    total = float(grupo.sum())
    print(f"{ano:<6}{medidos:>14}{total:>12.0f}{total / (medidos / 365.25):>21.0f}")
print("\nA referência climatológica do Vale do Ribeira é de 1.500 a 2.000 mm por")
print("ano. Os anos de 2024 e 2025 ficam muito abaixo disso, o que aponta falha")
print("do pluviômetro e não seca. O assunto está discutido no relatório.")


# ---------------------------------------------------------------------------
# Salva as tabelas, para anexar ao relatório
# ---------------------------------------------------------------------------
tab_disc.to_csv("tabela_frequencias_discreta.csv", index=False, encoding="utf-8-sig")
tab_cont.to_csv("tabela_frequencias_continua.csv", index=False, encoding="utf-8-sig")
pd.DataFrame([resumo_nivel, resumo_disc]).to_csv(
    "medidas_descritivas.csv", index=False, encoding="utf-8-sig")

print("\n" + "=" * 78)
print("Tabelas salvas: tabela_frequencias_discreta.csv,")
print("                tabela_frequencias_continua.csv e medidas_descritivas.csv")
print("Gráficos salvos: grafico_1 a grafico_4, em PNG.")
print("=" * 78)
