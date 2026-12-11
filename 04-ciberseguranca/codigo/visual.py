"""
Parte visual da página: cores da capa do relatório, CSS e pequenos componentes em HTML.
Fica separada do app.py para o layout da página continuar fácil de ler.
"""
from parauau_repiquete import COTA_ATENCAO, COTA_CRITICA, NIVEL_MAX

# Cores tiradas da capa do relatório de AICSS
CORES = {
    "fundo": "#0A1F23",       # verde-petróleo escuro (topo da capa)
    "fundo2": "#0F3135",      # meio da capa
    "fundo3": "#0D3F46",      # base da capa
    "areia": "#E3C48B",       # "Repiquete"
    "texto": "#EAF2EF",       # "Parauaú"
    "suave": "#B9D3D0",       # textos secundários
    "agua": "#2A8A93",        # linha e água
    "musgo": "#5A7E6D",       # onda do rio
    "NORMAL": "#22C55E",      # luz verde
    "ATENÇÃO": "#FACC15",     # luz amarela
    "CRÍTICO": "#EF4444",     # luz vermelha
}
ICONE = {"NORMAL": "✓", "ATENÇÃO": "!", "CRÍTICO": "‼"}

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"], .stApp, button, input, textarea { font-family: 'Inter', sans-serif; }
.stApp { background: linear-gradient(180deg, #0A1F23 0%, #0F3135 55%, #0D3F46 100%); }
.block-container { max-width: 1320px; padding: 1.6rem 2.2rem 4rem; }
footer, #MainMenu { visibility: hidden; }
section[data-testid="stSidebar"] { background: #0A1F23; border-right: 1px solid rgba(185,211,208,.12); }
section[data-testid="stSidebar"] .block-container { padding: 1rem; }

/* legenda do sinaleiro: cada linha é uma faixa com a luz à esquerda */
.pr-legenda { display: flex; align-items: center; gap: .7rem; padding: .55rem .7rem; margin-bottom: .4rem;
              border-radius: 12px; background: rgba(255,255,255,.04); border-left: 4px solid var(--cor); }
.pr-bolinha { width: 14px; height: 14px; border-radius: 50%; background: var(--cor); flex: 0 0 14px;
              box-shadow: 0 0 8px 1px var(--cor); }
.pr-legenda-nome { color: var(--cor); font-weight: 700; font-size: .82rem; letter-spacing: .04em; }
.pr-legenda-texto { color: #B9D3D0; font-size: .78rem; line-height: 1.25; }
.pr-tituloside { color: #E3C48B; font-size: .78rem; font-weight: 700; letter-spacing: .16em;
                 text-transform: uppercase; margin: 1.2rem 0 .5rem; }

.pr-overline { color: #B9D3D0; letter-spacing: .22em; font-size: .72rem; text-transform: uppercase; }
.pr-titulo { font-size: 2.6rem; font-weight: 800; line-height: 1.05; margin: .35rem 0 .25rem; color: #EAF2EF; }
.pr-titulo span { color: #E3C48B; }
.pr-sub { color: #B9D3D0; font-size: 1.02rem; }
.pr-local { color: #EAF2EF; font-size: .9rem; margin-top: .6rem; opacity: .85; }
.pr-linha { border: 0; border-top: 1px solid #2A8A93; opacity: .6; margin: 1rem 0 1.2rem; }

.pr-card { background: rgba(255,255,255,.04); border: 1px solid rgba(185,211,208,.16);
           border-radius: 18px; padding: 1.2rem 1.4rem; margin-bottom: 1rem; }
.pr-status { border-left: 6px solid var(--cor); background: linear-gradient(90deg, var(--fundo-cor), rgba(255,255,255,.03)); }
.pr-status-topo { display: flex; align-items: center; gap: 1.1rem; }
.pr-palavra { font-size: 2.1rem; font-weight: 800; color: var(--cor); line-height: 1; }
.pr-rotulo { color: #B9D3D0; font-size: .78rem; letter-spacing: .14em; text-transform: uppercase; }
.pr-orientacao { color: #EAF2EF; font-size: 1.12rem; font-weight: 600; margin: 1rem 0 .5rem; }
.pr-lista { margin: 0; padding-left: 1.2rem; color: #EAF2EF; }
.pr-lista li { margin: .3rem 0; }
.pr-motivo { color: #B9D3D0; font-size: .82rem; margin-top: .9rem; }

.pr-sinaleiro { display: inline-flex; gap: .45rem; background: #06161A; padding: .5rem .65rem; border-radius: 999px; }
.pr-luz { width: 22px; height: 22px; border-radius: 50%; opacity: .18; }
.pr-luz.acesa { opacity: 1; box-shadow: 0 0 14px 3px var(--brilho); }
.pr-sinaleiro.pequeno .pr-luz { width: 13px; height: 13px; }

.pr-medida { color: #B9D3D0; font-size: .8rem; text-transform: uppercase; letter-spacing: .12em; }
.pr-valor { color: #EAF2EF; font-size: 1.9rem; font-weight: 800; }
.pr-valor small { font-size: .95rem; font-weight: 500; color: #B9D3D0; }
.pr-descricao { color: #E3C48B; font-size: .9rem; font-weight: 600; }

.pr-sms { background: #E3C48B; color: #0A1F23; border-radius: 16px 16px 16px 4px; padding: .75rem 1rem;
          font-size: .92rem; margin: .5rem 0; max-width: 560px; }
.pr-chip { display: inline-block; border: 1px solid rgba(185,211,208,.3); color: #B9D3D0; border-radius: 999px;
           padding: .1rem .6rem; font-size: .78rem; margin: .15rem .25rem 0 0; font-family: monospace; }
.pr-selo { display: inline-block; border-radius: 999px; padding: .15rem .7rem; font-size: .8rem; font-weight: 700;
           color: #0A1F23; background: var(--cor); }
.pr-passos { counter-reset: passo; list-style: none; padding: 0; margin: 0; }
.pr-passos li { counter-increment: passo; color: #EAF2EF; font-size: .84rem; margin: .5rem 0; line-height: 1.3;
           display: flex; align-items: flex-start; gap: .55rem; }
.pr-passos li::before { content: counter(passo); flex: 0 0 1.4rem; height: 1.4rem;
           border-radius: 50%; background: #2A8A93; color: #EAF2EF; text-align: center; font-size: .75rem; line-height: 1.4rem; }

div[data-testid="stVerticalBlockBorderWrapper"] { border-color: rgba(185,211,208,.16) !important; border-radius: 18px !important;
           background: rgba(255,255,255,.03); }
.stTabs [data-baseweb="tab"] { font-weight: 600; }
.stButton button[kind="primary"] { background: #E3C48B; color: #0A1F23; border: 0; font-weight: 700; }
.stButton button[kind="primary"]:hover { background: #EBD2A3; color: #0A1F23; }
</style>
"""


def cabecalho(local):
    return (
        '<div class="pr-overline">Global Solution 2026.2 · CitizenTech · FIAP</div>'
        f'<div style="margin-top:.8rem">{sinaleiro(None)}</div>'
        '<div class="pr-titulo">Parauaú <span>Repiquete</span></div>'
        '<div class="pr-sub">O aviso que chega antes da água.</div>'
        f'<div class="pr-local">📍 {local} · Vale do Ribeira (SP)</div>'
        '<hr class="pr-linha">'
    )


def sinaleiro(status, pequeno=False):
    """Três luzes. Com status=None, as três aparecem acesas (como na capa)."""
    luzes = ""
    for nome in ("NORMAL", "ATENÇÃO", "CRÍTICO"):
        acesa = status is None or status == nome
        classe = "pr-luz acesa" if acesa else "pr-luz"
        brilho = CORES[nome] if status is not None else "transparent"
        luzes += f'<div class="{classe}" style="background:{CORES[nome]};--brilho:{brilho}"></div>'
    tamanho = " pequeno" if pequeno else ""
    return f'<div class="pr-sinaleiro{tamanho}" role="img" aria-label="sinaleiro {status or ""}">{luzes}</div>'


def cartao_situacao(leitura, orientacao, o_que_fazer):
    status = leitura["status"]
    cor = CORES[status]
    itens = "".join(f"<li>{item}</li>" for item in o_que_fazer)
    return (
        f'<div class="pr-card pr-status" style="--cor:{cor};--fundo-cor:{cor}22">'
        '<div class="pr-status-topo">'
        f'{sinaleiro(status)}'
        f'<div><div class="pr-rotulo">Situação do rio · {leitura["data_hora"]}</div>'
        f'<div class="pr-palavra">{ICONE[status]} {status}</div></div>'
        '</div>'
        f'<div class="pr-orientacao">{orientacao}</div>'
        f'<div class="pr-rotulo" style="margin-top:.6rem">O que fazer</div>'
        f'<ul class="pr-lista">{itens}</ul>'
        f'<div class="pr-motivo">Por quê: {leitura["motivo"]}.</div>'
        '</div>'
    )


def medida(rotulo, valor, unidade, descricao):
    return (
        f'<div class="pr-medida">{rotulo}</div>'
        f'<div class="pr-valor">{valor} <small>{unidade}</small></div>'
        f'<div class="pr-descricao">{descricao}</div>'
    )


def regua_rio(nivel, status):
    """Régua do rio de 0 a NIVEL_MAX metros, com as faixas do sinaleiro e a água até o nível atual."""
    altura, topo, base = 300, 16, 284          # área útil do desenho, em pixels
    def y(metros):
        return base - (base - topo) * metros / NIVEL_MAX
    x0, largura = 54, 70
    partes = [
        f'<svg viewBox="0 0 230 {altura}" width="100%" style="max-width:260px" role="img" '
        f'aria-label="régua do rio: {nivel:.2f} metros">',
        f'<rect x="{x0}" y="{y(COTA_ATENCAO)}" width="{largura}" height="{y(0) - y(COTA_ATENCAO)}" fill="{CORES["NORMAL"]}" opacity=".16"/>',
        f'<rect x="{x0}" y="{y(COTA_CRITICA)}" width="{largura}" height="{y(COTA_ATENCAO) - y(COTA_CRITICA)}" fill="{CORES["ATENÇÃO"]}" opacity=".18"/>',
        f'<rect x="{x0}" y="{y(NIVEL_MAX)}" width="{largura}" height="{y(COTA_CRITICA) - y(NIVEL_MAX)}" fill="{CORES["CRÍTICO"]}" opacity=".16"/>',
        f'<rect x="{x0}" y="{y(nivel)}" width="{largura}" height="{y(0) - y(nivel)}" fill="{CORES["agua"]}" opacity=".9"/>',
        f'<rect x="{x0}" y="{y(NIVEL_MAX)}" width="{largura}" height="{y(0) - y(NIVEL_MAX)}" fill="none" stroke="#B9D3D0" stroke-opacity=".35" rx="4"/>',
    ]
    for m in range(int(NIVEL_MAX) + 1):
        partes.append(f'<line x1="{x0 - 8}" x2="{x0}" y1="{y(m)}" y2="{y(m)}" stroke="#B9D3D0" stroke-opacity=".6"/>')
        partes.append(f'<text x="{x0 - 13}" y="{y(m) + 4}" fill="#B9D3D0" font-size="11" text-anchor="end">{m} m</text>')
    for cota, nome, cor in ((COTA_ATENCAO, "atenção", CORES["ATENÇÃO"]), (COTA_CRITICA, "crítico", CORES["CRÍTICO"])):
        # a linha entra antes da água (posição 4): quando o rio passa da cota, a água cobre a linha
        partes.insert(4, f'<line x1="{x0}" x2="{x0 + largura + 8}" y1="{y(cota)}" y2="{y(cota)}" stroke="{cor}" stroke-width="2" stroke-dasharray="5 3"/>')
        partes.append(f'<text x="{x0 + largura + 12}" y="{y(cota) + 4}" fill="{cor}" font-size="11">{nome} {cota:.0f} m</text>')
    # Linha da superfície da água e valor do nível escrito dentro da régua
    superficie = y(nivel)
    partes.append(f'<line x1="{x0}" x2="{x0 + largura}" y1="{superficie}" y2="{superficie}" stroke="{CORES[status]}" stroke-width="3"/>')
    texto_y = superficie + 20 if nivel > 0.7 else superficie - 8
    partes.append(f'<text x="{x0 + largura / 2}" y="{texto_y}" fill="#EAF2EF" font-size="15" font-weight="800" '
                  f'text-anchor="middle">{nivel:.2f} m</text>')
    partes.append('</svg>')
    return '<div class="pr-card" style="text-align:center"><div class="pr-rotulo">Régua do rio na ponte</div>' + "".join(partes) + '</div>'


def aviso_sms(quantidade, mensagem, telefones_mascarados):
    chips = "".join(f'<span class="pr-chip">{t}</span>' for t in telefones_mascarados)
    return (
        '<div class="pr-card">'
        f'<div class="pr-rotulo">📱 Aviso por SMS para {quantidade} famílias cadastradas</div>'
        f'<div class="pr-sms">{mensagem}</div>'
        f'<div>{chips}</div>'
        '<div class="pr-motivo">Os telefones aparecem mascarados e a mensagem não leva o nome de ninguém.</div>'
        '</div>'
    )


def selo(texto, cor):
    return f'<span class="pr-selo" style="--cor:{cor}">{texto}</span>'


def titulo_lateral(texto):
    return f'<div class="pr-tituloside">{texto}</div>'


def legenda():
    """Legenda do sinaleiro na barra lateral, em HTML puro (sem misturar com markdown)."""
    linhas = [("NORMAL", "rio na calha, siga a rotina"),
              ("ATENÇÃO", "prepare-se para sair"),
              ("CRÍTICO", "saia agora para um local alto")]
    html = ""
    for nome, texto in linhas:
        html += (f'<div class="pr-legenda" style="--cor:{CORES[nome]}">'
                 f'<div class="pr-bolinha"></div>'
                 f'<div><div class="pr-legenda-nome">{nome}</div>'
                 f'<div class="pr-legenda-texto">{texto}</div></div></div>')
    return html


def passos_como_funciona():
    passos = ["O sensor na ponte mede o nível do rio e a chuva.",
              "O sistema confere se a leitura faz sentido.",
              "As regras classificam a situação.",
              "A família recebe a orientação."]
    return '<ol class="pr-passos">' + "".join(f"<li>{p}</li>" for p in passos) + "</ol>"
