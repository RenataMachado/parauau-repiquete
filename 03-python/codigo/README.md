# Parauaú Repiquete: programa de Python e Cyber

Renata Karoline Ruela Machado, RM 575149. FIAP, Global Solution 2026.2.

Fluxo: **leitura do sensor → validação (Cyber) → classificação → orientação ao cidadão**

## Como executar

A versão de terminal precisa só do Python 3. A página web precisa de `streamlit` e `pandas`.

```bash
python parauau_repiquete.py           # menu interativo
python parauau_repiquete.py --demo    # 4 cenários + testes de segurança + histórico
```

### Página web (Streamlit)

```bash
pip install -r requirements.txt
streamlit run app.py
```

Abre no navegador com cinco abas: **Situação do rio**, **Exemplos**, **Dados do ESP32**, **Segurança dos dados** e **Histórico**. A página usa as mesmas regras, a mesma classe e as mesmas proteções do `parauau_repiquete.py`. Ela só muda a forma de mostrar.

| Arquivo | Papel |
|---|---|
| `parauau_repiquete.py` | regras, classe `PontoDeMedicao`, proteções e versão de terminal |
| `app.py` | organização da página: abas, controles e textos para o morador |
| `visual.py` | cores da capa do relatório, CSS, sinaleiro e régua do rio |
| `.streamlit/config.toml` | tema dos controles (sliders, abas, botões) com as mesmas cores |
| `leituras_esp32.csv` | exemplo do arquivo gravado do Monitor Serial do ESP32 (AICSS) |

### Terminal

No menu, a opção 1 pede o nível do rio (m) e a chuva (mm/h), como se fossem as medições do ESP32.

O arquivo `evidencias_execucao.txt` guarda a saída do `--demo`, para usar como evidência no relatório.

## Ligação com AICSS

O programa não se comunica automaticamente com o ESP32 (o enunciado não exige). A ligação é por **arquivo**: no Wokwi, copie o conteúdo do Monitor Serial e salve como `leituras_esp32.csv` nesta pasta. A opção 5 do menu, e a aba **Dados do ESP32** na página, leem esse arquivo, conferem linha a linha e reclassificam cada leitura pelas mesmas regras.

O que é igual nas duas entregas: as duas medições (nível pelo HC-SR04 e chuva pelo pluviômetro), as cotas de 2 m e 3 m, a chuva forte de 10 mm/h, os três níveis, as cores do sinaleiro e o mesmo público.

## Onde está cada exigência

| Exigência | Onde no código |
|---|---|
| 2 informações (nível e chuva) | `leitura_manual`, `ler_valor` |
| 3 níveis com regras justificadas | `classificar` e constantes no topo (as mesmas do ESP32) |
| Variáveis, operadores, condicionais | `classificar`, `validar_valor`, `registrar_leitura` |
| Repetições | `while` do menu e de `ler_valor`, `for` dos cenários e do histórico |
| Listas e dicionários | `historico`, `familias`, `ORIENTACOES`, `LUZ`, cada leitura |
| Funções | todas as funções do arquivo |
| Classe com atributos e métodos | `PontoDeMedicao` |
| 3 cenários | `rodar_cenarios` (4 cenários) |
| Dados simulados vindos do ESP32 | `ler_csv_esp32`, `relatorio_esp32`, arquivo `leituras_esp32.csv` |

## Proteções (Cyber)

| Risco | Proteção | Situação |
|---|---|---|
| Entrada inválida (texto, negativo, absurdo) | `validar_valor`: só aceita número dentro da faixa física | implementada, teste 1 |
| Medição incorreta do sensor | `registrar_leitura` e `medir_salto`: salto impossível vira ATENÇÃO, sem CRÍTICO falso; se a medição seguinte repetir o valor, a subida é confirmada | implementada, teste 2 |
| Alteração indevida de valores | `criar_lacre` / `lacre_confere`: lacre HMAC-SHA256 em cada leitura | implementada, teste 3 |
| Exposição de dados das famílias | `mascarar_telefone`, `mascarar_nome`, aviso sem nome | implementada, teste 4 |
| Credenciais e chaves no código | chave do lacre lida da variável de ambiente `CHAVE_LACRE` | implementada |
| Arquivo do ESP32 corrompido ou alterado | `ler_csv_esp32`: confere cada linha e avisa quando o status do arquivo discorda das regras | implementada, teste 5 |
| Interceptação no envio ESP32 → nuvem | HTTPS/TLS | proposta |
| Acesso indevido ao painel | login para a Defesa Civil, leitura pública sem login | proposta |

Os nomes e telefones das famílias são fictícios e servem só para demonstrar o mascaramento.

## Limitações

- O programa **não** se comunica sozinho com o ESP32: os dados chegam digitados ou por arquivo.
- O aviso por SMS é **simulado**: a mensagem é montada e exibida, mas não é enviada.
- As cotas de 2 m e 3 m são **didáticas**, iguais às do protótipo, e não são cotas oficiais de nenhum posto.
- O lacre digital protege contra alteração **depois** da medição. Se o próprio sensor estiver adulterado, o lacre não percebe.
- O histórico vive só enquanto o programa está aberto; não há banco de dados.

## ODS

- **ODS 11** (cidades e comunidades sustentáveis): reduzir perdas e pessoas afetadas por desastres.
- **ODS 13** (ação contra a mudança global do clima): fortalecer a capacidade de adaptação a eventos extremos.
