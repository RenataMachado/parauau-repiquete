"""
Parauaú Repiquete - orientação ao cidadão em caso de cheia
Global Solution 2026.2 - Computational Thinking with Python e Cognitive Cyber Security
Renata Karoline Ruela Machado - RM 575149

Fluxo:
  leitura do sensor (nível do rio + chuva) -> validação (Cyber) -> classificação -> orientação

As duas medições são as mesmas do ESP32 de AICSS:
  - nível do rio na ponte, em metros (sensor HC-SR04)
  - chuva, em mm/h (pluviômetro, simulado no Wokwi por um potenciômetro)

Regras (iguais às do ESP32):
  CRÍTICO : nível >= 2,70 m, ou nível >= 2,29 m com chuva forte (>= 10 mm/h)
  ATENÇÃO : nível >= 2,29 m, ou chuva forte, ou leitura suspeita do sensor
  NORMAL  : nível < 2,29 m e chuva < 10 mm/h
  (cotas oficiais do posto de Jacupiranga, SP Águas / SIBH)

Como executar:
  python parauau_repiquete.py           -> menu interativo
  python parauau_repiquete.py --demo    -> roda os 3 cenários e os testes de segurança
"""
import hashlib
import hmac
import os
import sys
from datetime import datetime

# ---------------------------------------------------------------- regras
#
# COTAS OFICIAIS do posto 372 / 4F-042 (Jacupiranga, em Pariquera-Açu), publicadas
# pela SP Águas no SIBH. Não são valores didáticos:
#     atenção 2,29 m · alerta 2,70 m · emergência 3,10 m · extravasamento 3,50 m
#
# O sistema trabalha com três níveis. CRÍTICO dispara na cota de ALERTA (2,70 m) e
# não na de extravasamento (3,50 m), porque entre uma e outra a família ainda tem
# tempo de tirar documentos, animais e ferramentas. Avisar depois que o rio
# transbordou seria tarde.
COTA_ATENCAO = 2.29         # m: cota de atenção oficial
COTA_CRITICA = 2.70         # m: cota de alerta oficial
COTA_EMERGENCIA = 3.10      # m: referência (saída de casa)
COTA_EXTRAVASAMENTO = 3.50  # m: referência (o rio sai do leito)
CHUVA_FORTE = 10.0          # mm/h: classificação usual de chuva forte

# Limites físicos para aceitar uma leitura (proteção contra dado impossível)
NIVEL_MIN, NIVEL_MAX = 0.0, 6.0     # m: faixa que o sensor da ponte consegue medir
CHUVA_MIN, CHUVA_MAX = 0.0, 150.0   # mm/h: acima disso é erro de sensor ou digitação
SALTO_MAX = 0.5                     # m: o rio não sobe mais que isso em 10 minutos
FORMATO_DATA = "%d/%m/%Y %H:%M"

ORIENTACOES = {
    "NORMAL": "Sem risco no momento. Acompanhe o sinaleiro verde da ponte.",
    "ATENÇÃO": "Prepare-se: separe documentos e remédios, e planeje a retirada de animais e equipamentos.",
    "CRÍTICO": "Vá agora para um local alto, com sua família e animais. Em emergência, ligue 199 (Defesa Civil).",
}
LUZ = {"NORMAL": "verde", "ATENÇÃO": "amarela", "CRÍTICO": "vermelha + buzzer"}

# Arquivo gravado do Monitor Serial do ESP32 (entrega de AICSS)
ARQUIVO_ESP32 = "leituras_esp32.csv"

# Chave do "lacre digital" das leituras. Fica fora do código, numa variável de ambiente.
# O valor padrão existe só para a demonstração.
CHAVE_LACRE = os.environ.get("CHAVE_LACRE", "chave-de-demonstracao").encode()


# ---------------------------------------------------------------- funções
def classificar(nivel, chuva):
    """Devolve NORMAL, ATENÇÃO ou CRÍTICO a partir do nível (m) e da chuva (mm/h)."""
    chuva_forte = chuva >= CHUVA_FORTE
    if nivel >= COTA_CRITICA:
        return "CRÍTICO"
    if nivel >= COTA_ATENCAO and chuva_forte:
        return "CRÍTICO"      # o rio já está alto e ainda vai subir
    if nivel >= COTA_ATENCAO or chuva_forte:
        return "ATENÇÃO"
    return "NORMAL"


def converter_numero(texto):
    """Converte o texto digitado em número. Aceita vírgula. Devolve None se não for número."""
    try:
        return float(str(texto).strip().replace(",", "."))
    except ValueError:
        return None


def validar_valor(texto, minimo, maximo):
    """Proteção 1 (Cyber): só aceita número dentro da faixa física. Devolve (valor, erro)."""
    valor = converter_numero(texto)
    if valor is None:
        return None, "não é um número"
    if valor != valor or valor in (float("inf"), float("-inf")):   # NaN ou infinito
        return None, "valor inválido"
    if valor < minimo or valor > maximo:
        return None, f"fora da faixa permitida ({minimo} a {maximo})"
    return valor, None


def ler_valor(mensagem, minimo, maximo):
    """Pede um valor ao usuário até ele digitar um número válido."""
    while True:
        valor, erro = validar_valor(input(mensagem), minimo, maximo)
        if erro is None:
            return valor
        print(f"   Entrada recusada: {erro}. Tente de novo.")


def criar_lacre(ponto_id, nivel, chuva, data_hora):
    """Proteção 3 (Cyber): lacre digital (HMAC-SHA256) da leitura.
    Se alguém mudar um número depois, o lacre deixa de bater."""
    texto = f"{ponto_id}|{nivel:.2f}|{chuva:.1f}|{data_hora}"
    return hmac.new(CHAVE_LACRE, texto.encode(), hashlib.sha256).hexdigest()


def lacre_confere(leitura):
    """Confere se a leitura continua igual à que foi lacrada."""
    esperado = criar_lacre(leitura["ponto"], leitura["nivel"], leitura["chuva"], leitura["data_hora"])
    return hmac.compare_digest(esperado, leitura["lacre"])


def orientacao_confiavel(leitura):
    """Só orienta o cidadão se a leitura não foi alterada depois de registrada."""
    if not lacre_confere(leitura):
        return "Leitura DESCARTADA: o lacre não confere (dado alterado). Nenhuma orientação foi emitida."
    return f"{leitura['status']}: {ORIENTACOES[leitura['status']]}"


def minutos_entre(data_hora_1, data_hora_2):
    inicio = datetime.strptime(data_hora_1, FORMATO_DATA)
    fim = datetime.strptime(data_hora_2, FORMATO_DATA)
    return abs((fim - inicio).total_seconds()) / 60


def medir_salto(anterior, nivel, data_hora):
    """Compara com uma leitura anterior. Devolve (salto em m, minutos, limite aceitável em m)."""
    minutos = max(10, minutos_entre(anterior["data_hora"], data_hora))
    limite = SALTO_MAX * minutos / 10
    return abs(nivel - anterior["nivel"]), minutos, limite


# ------------------------------------------------- leitura do arquivo do ESP32 (AICSS)
CABECALHO_ESP32 = ["tempo_s", "nivel_m", "chuva_mmh", "status", "origem"]
# O ESP32 escreve ATENCAO e CRITICO sem acento no Monitor Serial
SEM_ACENTO = {"NORMAL": "NORMAL", "ATENCAO": "ATENÇÃO", "CRITICO": "CRÍTICO"}


def conferir_linha_esp32(colunas):
    """Confere uma linha do CSV do ESP32. Devolve (registro, problema).
    Proteção 5 (Cyber): o arquivo vem de fora, então nada nele é aceito sem conferência."""
    if len(colunas) != len(CABECALHO_ESP32):
        return None, f"a linha tem {len(colunas)} colunas, e o esperado são {len(CABECALHO_ESP32)}"

    tempo, texto_nivel, texto_chuva, status_esp32, origem = colunas
    nivel, erro_nivel = validar_valor(texto_nivel, NIVEL_MIN, NIVEL_MAX)
    chuva, erro_chuva = validar_valor(texto_chuva, CHUVA_MIN, CHUVA_MAX)
    if erro_nivel:
        return None, f"nível '{texto_nivel}': {erro_nivel}"
    if erro_chuva:
        return None, f"chuva '{texto_chuva}': {erro_chuva}"

    status_python = classificar(nivel, chuva)
    registro = {"tempo_s": tempo, "nivel": nivel, "chuva": chuva, "origem": origem,
                "status_esp32": SEM_ACENTO.get(status_esp32.strip().upper(), status_esp32.strip()),
                "status_python": status_python}
    if registro["status_esp32"] != status_python:
        return registro, f"o arquivo diz {registro['status_esp32']}, mas as regras dão {status_python}"
    return registro, None


def ler_csv_esp32(linhas):
    """Lê as linhas do CSV gravado do Monitor Serial do ESP32 (entrega de AICSS).
    Devolve (registros aceitos, lista de problemas encontrados)."""
    registros, problemas = [], []
    for numero, linha in enumerate(linhas, start=1):
        linha = linha.strip()
        if not linha or linha.startswith("#"):          # comentários do firmware
            continue
        colunas = [c.strip() for c in linha.split(",")]
        if colunas[0] == CABECALHO_ESP32[0]:            # cabeçalho
            continue
        registro, problema = conferir_linha_esp32(colunas)
        if registro is not None:
            registros.append(registro)
        if problema:
            problemas.append({"linha": numero, "problema": problema, "aceita": registro is not None})
    return registros, problemas


def ler_arquivo_esp32(caminho):
    with open(caminho, encoding="utf-8") as arquivo:
        return ler_csv_esp32(arquivo.readlines())


def mascarar_telefone(telefone):
    """Proteção 2 (Cyber/privacidade): mostra só os 4 últimos dígitos."""
    digitos = "".join(c for c in telefone if c.isdigit())
    return "*" * (len(digitos) - 4) + digitos[-4:]


def mascarar_nome(nome):
    """Mostra só a inicial de cada parte do nome."""
    return " ".join(parte[0] + "." for parte in nome.split())


# ---------------------------------------------------------------- classe
class PontoDeMedicao:
    """Um ponto de leitura do rio (um ESP32). O projeto prevê três: ponte, 5 km acima e cabeceira."""

    def __init__(self, ponto_id, local, comunidade):
        self.ponto_id = ponto_id
        self.local = local
        self.comunidade = comunidade
        self.historico = []      # lista de leituras (dicionários)
        self.familias = []       # contatos para aviso; nunca aparecem completos na tela

    def cadastrar_familia(self, nome, telefone):
        self.familias.append({"nome": nome, "telefone": telefone})

    def ultima_leitura_valida(self):
        for leitura in reversed(self.historico):
            if not leitura["suspeita"]:
                return leitura
        return None

    def registrar_leitura(self, nivel, chuva, data_hora=None, verificar_salto=True):
        """Recebe uma leitura já validada, confere se faz sentido, classifica e guarda.
        verificar_salto=False é usado quando a pessoa digita um valor para simular uma situação."""
        data_hora = data_hora or datetime.now().strftime(FORMATO_DATA)
        status = classificar(nivel, chuva)
        motivo = "regras de nível e chuva"
        suspeita = False

        # Proteção 4 (Cyber): medição incorreta. O rio sobe no máximo SALTO_MAX a cada
        # 10 minutos. Um salto maior é quase sempre sensor com defeito (galho, onda, inseto):
        # o sistema não dispara CRÍTICO sem confirmação, mas também não ignora (fica em ATENÇÃO).
        # Se a leitura seguinte repetir o valor alto, o salto está confirmado e vale a regra normal.
        valida = self.ultima_leitura_valida()
        ultima = self.historico[-1] if self.historico else None
        if verificar_salto and valida is not None:
            salto, minutos, limite = medir_salto(valida, nivel, data_hora)
            if salto > limite:
                confirmou = ultima["suspeita"] and medir_salto(ultima, nivel, data_hora)[0] <= limite
                if confirmou:
                    motivo = "subida confirmada por duas medições seguidas; vale a regra de nível e chuva"
                else:
                    suspeita = True
                    status = "ATENÇÃO"
                    motivo = (f"salto de {salto:.2f} m em {minutos:.0f} min (limite {limite:.2f} m); "
                              "aguardando confirmação na próxima medição")

        leitura = {
            "ponto": self.ponto_id, "data_hora": data_hora, "nivel": nivel, "chuva": chuva,
            "status": status, "motivo": motivo, "suspeita": suspeita,
            "lacre": criar_lacre(self.ponto_id, nivel, chuva, data_hora),
        }
        self.historico.append(leitura)
        return leitura

    def avisar_familias(self, status):
        """Monta o aviso. A mensagem é a mesma para todos e não leva nome de ninguém."""
        if status == "NORMAL":
            return f"Nenhum aviso enviado ({len(self.familias)} famílias cadastradas)."
        mensagem = f"[Parauaú Repiquete] {self.local}: {status}. {ORIENTACOES[status]}"
        destinos = ", ".join(mascarar_telefone(f["telefone"]) for f in self.familias)
        return f"Aviso para {len(self.familias)} famílias ({destinos}):\n      \"{mensagem}\""

    def resumo(self):
        contagem = {"NORMAL": 0, "ATENÇÃO": 0, "CRÍTICO": 0}
        for leitura in self.historico:
            contagem[leitura["status"]] += 1
        niveis = [leitura["nivel"] for leitura in self.historico if not leitura["suspeita"]]
        return {
            "leituras": len(self.historico),
            "por_status": contagem,
            "nivel_max": max(niveis) if niveis else None,
            "suspeitas": sum(1 for leitura in self.historico if leitura["suspeita"]),
        }


# ---------------------------------------------------------------- telas
def mostrar_leitura(leitura, ponto):
    print(f"   {leitura['data_hora']} | nível {leitura['nivel']:.2f} m | chuva {leitura['chuva']:.1f} mm/h")
    print(f"   Situação: {leitura['status']} (luz {LUZ[leitura['status']]}) | motivo: {leitura['motivo']}")
    print(f"   Orientação: {ORIENTACOES[leitura['status']]}")
    print(f"   {ponto.avisar_familias(leitura['status'])}")


CENARIOS = [
    {"nome": "1. Dia comum, rio na calha", "nivel": 1.20, "chuva": 2.0, "data_hora": "10/11/2026 08:00"},
    {"nome": "2. Chuva forte na cabeceira, rio ainda baixo", "nivel": 1.60, "chuva": 18.0, "data_hora": "13/11/2026 18:00"},
    {"nome": "3. Rio alto e chuva forte", "nivel": 2.40, "chuva": 25.0, "data_hora": "14/11/2026 22:00"},
    {"nome": "4. Rio acima da cota crítica", "nivel": 3.05, "chuva": 4.0, "data_hora": "16/11/2026 08:30"},
]


def rodar_cenarios(ponto):
    print("\n=== CENÁRIOS DE DEMONSTRAÇÃO ===")
    for c in CENARIOS:
        print(f"\n{c['nome']}")
        mostrar_leitura(ponto.registrar_leitura(c["nivel"], c["chuva"], c["data_hora"]), ponto)


def testes_seguranca(ponto):
    print("\n=== TESTES DE SEGURANÇA ===")

    print("\nTeste 1 - entrada inválida (proteção: validação e limite de valores)")
    print(f"   esperado: aceitar só número entre {NIVEL_MIN} e {NIVEL_MAX} m")
    for texto in ["abc", "-2", "15", "2,4"]:
        valor, erro = validar_valor(texto, NIVEL_MIN, NIVEL_MAX)
        resultado = f"RECUSADO ({erro})" if erro else f"aceito: {valor} m"
        print(f"   nível digitado '{texto}' -> {resultado}")

    print("\nTeste 2 - medição incorreta (proteção: detecção de salto impossível)")
    sensor = PontoDeMedicao("T-ponte", "Ponte (teste)", "teste")
    sensor.registrar_leitura(1.20, 0.0, "16/11/2026 09:00")
    leitura = sensor.registrar_leitura(4.80, 0.0, "16/11/2026 09:10")
    print("   anterior 1,20 m -> agora 4,80 m em 10 min, sem chuva")
    print(f"   esperado: não disparar CRÍTICO | obtido: {leitura['status']} | {leitura['motivo']}")
    leitura = sensor.registrar_leitura(1.22, 0.0, "16/11/2026 09:20")
    print(f"   caso A, próxima leitura 1,22 m -> {leitura['status']} (era defeito: o sensor voltou ao normal)")
    sensor = PontoDeMedicao("T-ponte", "Ponte (teste)", "teste")
    sensor.registrar_leitura(1.20, 0.0, "16/11/2026 09:00")
    sensor.registrar_leitura(4.80, 0.0, "16/11/2026 09:10")
    leitura = sensor.registrar_leitura(4.85, 0.0, "16/11/2026 09:20")
    print(f"   caso B, próxima leitura 4,85 m -> {leitura['status']} ({leitura['motivo']})")

    print("\nTeste 3 - alteração indevida de valores (proteção: lacre digital HMAC)")
    print("   esperado: a leitura alterada não confere no lacre e não gera orientação")
    leitura = ponto.historico[0]
    print(f"   leitura original: nível {leitura['nivel']} m | lacre confere? {lacre_confere(leitura)}")
    adulterada = dict(leitura, nivel=0.50)
    print(f"   alguém mudou o nível para 0,50 m | lacre confere? {lacre_confere(adulterada)}")
    print(f"   original  -> {orientacao_confiavel(leitura)}")
    print(f"   adulterada -> {orientacao_confiavel(adulterada)}")

    print("\nTeste 4 - exposição de dados do cidadão (proteção: mascaramento)")
    print("   esperado: nenhum nome ou telefone completo na tela")
    for familia in ponto.familias:
        print(f"   {mascarar_nome(familia['nome']):<8} telefone {mascarar_telefone(familia['telefone'])}")
    print("   a mensagem de aviso é igual para todos e não leva nome nem endereço")

    print("\nTeste 5 - arquivo vindo do ESP32 (proteção: conferência linha a linha)")
    print("   esperado: recusar linhas inválidas e avisar quando o status do arquivo discorda das regras")
    try:
        registros, problemas = ler_arquivo_esp32(ARQUIVO_ESP32)
    except FileNotFoundError:
        print(f"   arquivo {ARQUIVO_ESP32} não encontrado")
        return
    print(f"   {len(registros)} leituras aceitas, {len(problemas)} problemas encontrados")
    for p in problemas:
        destino = "aceita com aviso" if p["aceita"] else "RECUSADA"
        print(f"   linha {p['linha']}: {p['problema']} -> {destino}")


def relatorio_esp32(caminho=None):
    """Lê o arquivo gravado do Monitor Serial do ESP32 (AICSS) e reclassifica cada leitura."""
    caminho = caminho or ARQUIVO_ESP32
    print(f"\n=== LEITURAS DO ESP32: {caminho} ===")
    try:
        registros, problemas = ler_arquivo_esp32(caminho)
    except FileNotFoundError:
        print(f"   Arquivo não encontrado. Grave o Monitor Serial do Wokwi em {caminho}.")
        return
    print(f"   {'tempo':>6} | {'nível':>6} | {'chuva':>6} | {'ESP32':<8} | {'Python':<8} | confere")
    for r in registros:
        igual = "sim" if r["status_esp32"] == r["status_python"] else "NÃO"
        print(f"   {r['tempo_s']:>6} | {r['nivel']:>5.2f} m | {r['chuva']:>4.1f} | "
              f"{r['status_esp32']:<8} | {r['status_python']:<8} | {igual}")
    recusadas = [p for p in problemas if not p["aceita"]]
    divergentes = [p for p in problemas if p["aceita"]]
    print(f"   Aceitas: {len(registros)} | recusadas: {len(recusadas)} | divergências de status: {len(divergentes)}")
    for p in problemas:
        print(f"   linha {p['linha']}: {p['problema']}")
    if registros:
        pior = max(registros, key=lambda r: r["nivel"])
        print(f"   Maior nível válido no arquivo: {pior['nivel']:.2f} m -> {pior['status_python']}")
        print(f"   Orientação: {ORIENTACOES[pior['status_python']]}")


def leitura_manual(ponto):
    print("\nInforme a leitura do sensor (use vírgula ou ponto):")
    nivel = ler_valor(f"   Nível do rio em metros ({NIVEL_MIN} a {NIVEL_MAX}): ", NIVEL_MIN, NIVEL_MAX)
    chuva = ler_valor(f"   Chuva em mm/h ({CHUVA_MIN} a {CHUVA_MAX}): ", CHUVA_MIN, CHUVA_MAX)
    # Valor digitado pela pessoa para simular uma situação: não passa pela detecção de salto,
    # que é feita para as leituras automáticas do sensor (ver teste 2).
    mostrar_leitura(ponto.registrar_leitura(nivel, chuva, verificar_salto=False), ponto)


def mostrar_historico(ponto):
    print(f"\n=== HISTÓRICO: {ponto.local} ({ponto.comunidade}) ===")
    if not ponto.historico:
        print("   Nenhuma leitura ainda.")
        return
    for leitura in ponto.historico:
        lacre = "ok" if lacre_confere(leitura) else "ADULTERADA"
        marca = " (suspeita)" if leitura["suspeita"] else ""
        print(f"   {leitura['data_hora']} | {leitura['nivel']:.2f} m | {leitura['chuva']:5.1f} mm/h | "
              f"{leitura['status']:<8}{marca} | lacre {lacre}")
    r = ponto.resumo()
    print(f"   Total: {r['leituras']} leituras | {r['por_status']} | maior nível válido: {r['nivel_max']} m"
          f" | suspeitas: {r['suspeitas']}")


def criar_ponto():
    ponto = PontoDeMedicao("A-ponte", "Ponte da comunidade", "comunidade ribeirinha do Vale do Ribeira")
    # Contatos fictícios, só para demonstrar o mascaramento
    ponto.cadastrar_familia("Maria Aparecida", "(13) 99123-4567")
    ponto.cadastrar_familia("João Batista", "(13) 99765-0912")
    ponto.cadastrar_familia("Ana Paula", "(13) 98811-2233")
    return ponto


def main():
    ponto = criar_ponto()
    print("Parauaú Repiquete - alerta de cheia para comunidades ribeirinhas")

    if "--demo" in sys.argv:
        rodar_cenarios(ponto)
        relatorio_esp32()
        testes_seguranca(ponto)
        mostrar_historico(ponto)
        return

    opcoes = {"1": "Informar uma leitura", "2": "Rodar os cenários de demonstração",
              "3": "Rodar os testes de segurança", "4": "Ver histórico",
              "5": "Ler o arquivo de leituras do ESP32", "0": "Sair"}
    while True:
        print()
        for chave, texto in opcoes.items():
            print(f"  {chave} - {texto}")
        escolha = input("Escolha: ").strip()
        if escolha == "1":
            leitura_manual(ponto)
        elif escolha == "2":
            rodar_cenarios(ponto)
        elif escolha == "3":
            if not ponto.historico:
                rodar_cenarios(ponto)
            testes_seguranca(ponto)
        elif escolha == "4":
            mostrar_historico(ponto)
        elif escolha == "5":
            relatorio_esp32()
        elif escolha == "0":
            print("Até logo!")
            break
        else:
            print("Opção inválida.")


if __name__ == "__main__":
    main()
