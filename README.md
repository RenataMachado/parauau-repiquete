# Parauaú Repiquete

**Sistema de alerta antecipado de cheia para comunidades ribeirinhas do Vale do Ribeira (SP)**

Global Solution 2026.2 · CitizenTech · FIAP · Tecnólogo em Inteligência Artificial
Renata Karoline Ruela Machado · RM 575149 · Turma 1TIAPR2026 · entrega individual

> **re·pi·que·te** s.m. (Amazônia)
> subida repentina do nível de um rio.
> Aqui, o aviso que chega antes da água.

Vídeo integrador (7 min): https://youtu.be/oDeQlmFog1Y

---

## 1. Resumo

O Parauaú Repiquete mede o nível de um rio e a chuva, prevê o nível do dia seguinte e
transforma essa previsão em uma frase que uma família ribeirinha consegue agir em cima:
*tire os documentos, os animais e as ferramentas do alcance da água hoje*.

O sistema apoia **uma decisão só, de 24 horas de antecedência**. Não resolve a cheia.
Compra uma noite, e para quem mora na beira do rio essa noite é a diferença entre tirar
os documentos do armário e perdê-los.

Três características definem o projeto:

**O aviso não depende de internet.** A decisão é tomada no próprio dispositivo, na ponte,
e sai como luz e som no local. Conectividade é melhoria, nunca dependência.

**Os dados são reais e públicos.** Vêm do SIBH da SP Águas, dos postos 4F-042
(fluviométrico) e F4-064 (pluviométrico), em Pariquera-Açu, no rio Jacupiranga, bacia do
Ribeira de Iguape. Nada é inventado, e os defeitos do dado real estão documentados em vez
de escondidos.

**O achado técnico é um erro no dado oficial.** Analisando 620 dias medidos, as cotas de
alerta publicadas colocariam o rio fora do leito em 6,3% dos dias, um dia a cada
dezesseis, o que não acontece. E o pluviômetro do mesmo endereço mediu cerca de metade da
chuva esperada para a região em dois anos seguidos. Esses dois achados redesenharam o
projeto inteiro.

### O problema

A porção paulista da bacia do Ribeira de Iguape reúne **23 municípios** e é a região de
**menor IDH do estado de São Paulo**. As comunidades ribeirinhas convivem com cheias
rápidas, e o aviso, quando existe, é a própria água entrando no quintal.

O que se perde primeiro é o que não se recupera: documento, remédio, ferramenta de
trabalho, criação. Documento perdido vira meses de fila para refazer, e quem perde
documento perde benefício, perde matrícula, perde atendimento.

### Objetivos de Desenvolvimento Sustentável

| ODS | Como o projeto contribui |
|---|---|
| **11** | Meta 11.5: reduzir perdas humanas e econômicas causadas por desastres |
| **13** | Meta 13.1: reforçar a capacidade de adaptação a riscos climáticos |
| **10** | O alerta chega a quem não tem internet estável, por som e luz no local |
| **9** | Usa dado público já existente, sem exigir nova rede de monitoramento |

---

## 2. Especificação de requisitos (SRS)

### 2.1 Escopo

**Está no escopo:** medição de nível e chuva num ponto; classificação em três faixas;
aviso local por luz e som; previsão do nível com 24 h de antecedência; registro histórico;
consulta do histórico.

**Não está no escopo:** evacuação, logística de abrigo, previsão meteorológica própria,
cobertura de bacia inteira, e qualquer decisão que substitua a Defesa Civil. O sistema
informa; a decisão de sair de casa é da família e da autoridade competente.

### 2.2 Atores

| Ator | O que faz |
|---|---|
| **Morador ribeirinho** | Lê o sinaleiro, ouve a sirene, pede leitura imediata pelo botão |
| **Dispositivo de borda** | Mede, valida, classifica e aciona o aviso, sem rede |
| **Operador / Defesa Civil** | Consulta histórico e tendência para decisões de alcance maior |
| **SIBH / SP Águas** | Fonte dos dados históricos públicos usados no treinamento |

### 2.3 Requisitos funcionais

| ID | Requisito | Critério de aceitação |
|---|---|---|
| RF01 | Medir o nível do rio por distância até a superfície | Mediana de 7 leituras; erro compensado pela temperatura |
| RF02 | Medir a intensidade da chuva | Pluviômetro de báscula por contagem de pulsos em campo |
| RF03 | Classificar a situação em NORMAL, ATENÇÃO ou CRÍTICO | Pelas cotas oficiais do posto, mais a regra de chuva forte |
| RF04 | Avisar no local, sem rede | LED da faixa aceso; buzzer apenas em CRÍTICO |
| RF05 | Atender pedido de leitura imediata | Botão responde em menos de 1 s, com antirrepique |
| RF06 | Prever o nível do dia seguinte | Erro menor que o da linha de base "amanhã igual a hoje" |
| RF07 | Emitir orientação em linguagem comum | Frase com ação concreta, não número solto |
| RF08 | Registrar o histórico das medições | Uma linha por medição, com data, hora e ponto |
| RF09 | Validar toda entrada antes de usar | Recusar texto, negativo e valor fora do alcance do sensor |
| RF10 | Detectar leitura suspeita | Salto fisicamente implausível vira ATENÇÃO, não CRÍTICO |
| RF11 | Consultar o histórico de um ponto | Listagem com faixa e orientação de cada leitura |
| RF12 | Enviar as medições à nuvem quando houver rede | Fila local; reenvio quando a conexão voltar |

### 2.4 Requisitos não funcionais

| ID | Categoria | Requisito |
|---|---|---|
| RNF01 | Disponibilidade | Operar sem internet por tempo indeterminado |
| RNF02 | Autonomia | Sono profundo entre medições; intervalo adaptativo por faixa de risco |
| RNF03 | Custo | Componentes de reposição no comércio comum, sem peça proprietária |
| RNF04 | Manutenibilidade | Montagem e troca por pessoa da própria comunidade |
| RNF05 | Acessibilidade | Aviso redundante: visual e sonoro, sem exigir leitura nem aplicativo |
| RNF06 | Integridade | Cada leitura selada por HMAC; leitura alterada é descartada |
| RNF07 | Privacidade | Nome e telefone mascarados; o aviso não identifica ninguém |
| RNF08 | Segurança de credenciais | Nenhuma credencial no código; somente variáveis de ambiente |
| RNF09 | Reprodutibilidade | Todo número de relatório sai de código e dado que acompanham a entrega |
| RNF10 | Rastreabilidade | Semente fixa nos modelos; divisão de dados declarada por data |

### 2.5 Restrições

- Energia e conectividade intermitentes no local de instalação.
- Celulares simples e planos pré-pagos: o aviso não pode depender de aplicativo.
- Somente dados **públicos** do SIBH. Nenhum dado interno da SP Águas foi utilizado.
- Orçamento do AWS Academy Learner Lab, com serviços e região limitados.
- O dispositivo é protótipo de laboratório, **não é equipamento homologado para
  proteção à vida**. Em risco real, a autoridade é a Defesa Civil (199).

### 2.6 Premissas

- O posto fluviométrico continua publicando leitura diária.
- A ponte ou o trapiche onde o sensor é fixado permanece acessível.
- Existe alguém na comunidade disposta a conferir o aparelho periodicamente.

---

## 3. Documentação técnica

### 3.1 Arquitetura

```
  rio e chuva
      |
      v
 [ ESP32 na ponte ]  mede, valida, classifica, avisa      <- funciona sem rede
      |  LED verde / amarelo / vermelho + buzzer
      |  botão de leitura imediata
      |
      |  CSV, quando há sinal
      v
 [ S3 ] -> [ Lambda ] -> [ RDS MySQL ] -> [ CloudWatch ]   <- histórico e auditoria
      |
      v
 [ modelo de previsão ]  nível de amanhã, 24 h de antecedência
      |
      v
 [ orientação em linguagem comum ]  "tire os documentos do chão hoje"
```

### 3.2 Fonte de dados

| | |
|---|---|
| Origem | SIBH, Sistema de Informações para o Gerenciamento de Recursos Hídricos (SP Águas) |
| Posto fluviométrico | **4F-042**, nível do rio, em metros |
| Posto pluviométrico | **F4-064**, chuva diária, em milímetros |
| Local | Pariquera-Açu (SP), rio Jacupiranga, bacia do Ribeira de Iguape |
| Período | 11/05/2024 a 17/11/2026 |
| Dias de calendário | 921 |
| Dias com nível medido | 620 (301 ausentes) |
| Dias com chuva medida | 843 (78 ausentes) |
| Arquivo | `serie_jacupiranga.csv` (`data`, `nivel_m`, `chuva_local_mm`, `chuva_montante_mm`) |

Regra de agregação: o nível do dia é o **máximo** das leituras, porque é o pico que decide
se passou da cota. A chuva é a **soma**, porque é grandeza acumulada. Dia sem leitura fica
**ausente, nunca zero**: se dia sem chuva virasse zero, o modelo aprenderia que o rio sobe
sem chover.

### 3.3 As cotas, e o achado

Cotas oficiais publicadas para o posto 372 / 4F-042:

| Faixa | Cota |
|---|---|
| Atenção | 2,29 m |
| Alerta | 2,70 m |
| Emergência | 3,10 m |
| Extravasamento | 3,50 m |

**O problema:** dos 620 dias medidos, **39 (6,3%)** estão acima de 3,50 m. Um rio fora do
leito em 6% dos dias não existe. A explicação é que as cotas publicadas vêm de outra
estação, com o zero da régua em outro lugar. Nível é sempre nível em relação a alguma
coisa, e a marca de um porto não serve para o porto do vizinho.

**Consequência de projeto:** o firmware, o programa Python e o notebook de Machine
Learning usam as cotas oficiais, porque é o que a comunidade e a Defesa Civil conhecem. O
notebook de Redes Neurais, que precisa de um limiar operacional honesto para medir
cobertura de alerta, deriva as cotas por percentil da própria série: **percentil 88 = 3,10
m** para atenção e **percentil 97 = 4,20 m** para crítico. O percentil 88 cair exatamente
na cota oficial de emergência é uma validação independente agradável.

### 3.4 O teste de qualidade do pluviômetro

Antes de treinar qualquer modelo, o pluviômetro foi verificado por **dois sinais
independentes**: o total anual comparado à climatologia da região (o Vale do Ribeira fica
entre 1.400 e 1.800 mm/ano) e a correlação entre a chuva acumulada em dois dias e a subida
do rio no dia seguinte.

| Ano | Dias medidos | Chuva | Equivale a | Correlação chuva 2d × subida | Veredito |
|---|---|---|---|---|---|
| 2024 | 184 | 422 mm | 838 mm/ano | 0,13 | **descartar** |
| 2025 | 365 | 974 mm | 975 mm/ano | 0,13 | **descartar** |
| 2026 | 294 | 1.248 mm | 1.550 mm/ano | 0,53 | usar |

*Valores como o notebook os imprime. A reprodução sai idêntica.*

**A prova está no próprio rio.** Em 20/04/2025 o nível subiu de 1,44 m para 4,18 m, uma
subida de **2,74 m em um dia**, e o aparelho havia registrado **6,0 mm nos três dias**
anteriores (0,0 + 5,6 + 0,4).

Um pluviômetro entupido continua gravando. As leituras passam a descrever o aparelho, não
a chuva. Dado oficial não é a mesma coisa que dado correto.

Por isso o treinamento usa **somente 2026**, o ano aprovado. Isso derrubou a amostra de 511
dias completos para **239**, e é a causa direta das limitações do item 4.

### 3.5 Camada de borda: ESP32 (AICSS)

| Componente | Função | Pinos |
|---|---|---|
| ESP32 DevKit C v4 | Controlador | esp32dev, framework Arduino |
| HC-SR04 | Distância até a água, de onde sai o nível | TRIG 5, ECHO 18 |
| Potenciômetro | Simula o pluviômetro na bancada | VCC 3V3, SIG 34, GND |
| Termistor NTC | Corrige a velocidade do som pela temperatura | OUT 35 |
| LED verde + 220 Ω | Situação NORMAL | GPIO 25 |
| LED amarelo + 220 Ω | Situação ATENÇÃO | GPIO 26 |
| LED vermelho + 220 Ω | Situação CRÍTICO | GPIO 27 |
| Buzzer | Alarme sonoro, só em CRÍTICO | GPIO 23 |
| Botão | Leitura imediata a pedido do morador | GPIO 4 |
| Pluviômetro de báscula | Chuva real em campo, por pulsos | GPIO 13 |

Compilação em PlatformIO: **6,6% da RAM** e **21,8% da flash**, programa leve, adequado a
dispositivo de baixo custo.

Decisões de firmware que valem registro:

- **Mediana de 7 leituras**, não média: um eco espúrio do ultrassom não desloca a mediana.
- **Velocidade do som corrigida pela temperatura**, `v = 331,3 + 0,606·T`: sem isso o erro
  de nível chega a centímetros ao longo do dia.
- **Leitura suspeita é reconfirmada, não descartada.** Variação acima de 10% dispara uma
  segunda leitura, porque um repiquete é uma subida rápida legítima e descartar seria
  perder justamente o evento de interesse.
- **Botão por interrupção com antirrepique por tempo**, mais detecção de botão preso após
  5 s.
- **Sono profundo com intervalo adaptativo:** 300 s em NORMAL, 150 s em ATENÇÃO, acordado
  em CRÍTICO. Os LEDs são mantidos pelo domínio RTC durante o sono.
- **GPIO 13 para o pluviômetro digital**, e não 34, porque os pinos 34 a 39 do ESP32 não
  têm resistor de pull-up interno.

### 3.6 Camada de aplicação: Python (Computational Thinking e Cibersegurança)

974 linhas em três arquivos: `parauau_repiquete.py` (regra e domínio, 452),
`app.py` (interface, 309), `visual.py` (apresentação, 213).

A classe `PontoDeMedicao` encapsula um ponto: guarda o próprio histórico e sabe quem
avisar. O projeto prevê três pontos, e é assim que cresce sem reescrever a regra.

A mesma regra de classificação que está no ESP32 está aqui, para que bancada e campo não
divirjam.

**As cinco proteções analisadas na disciplina de Cibersegurança:**

| ID | Risco | Mitigação |
|---|---|---|
| R1 | Sensor com defeito | Salto implausível vira ATENÇÃO e aguarda a próxima medição |
| R2 | Arquivo de leituras corrompido | Conferência de colunas e tipos linha a linha |
| R3 | Entrada inválida | Aceita vírgula ou ponto; recusa texto, negativo e fora de faixa |
| R4 | Histórico adulterado | HMAC por leitura; lacre que não confere invalida a orientação |
| R5 | Exposição de dado pessoal | Nome e telefone mascarados; o aviso não identifica ninguém |

Nenhuma credencial está escrita no código.

### 3.7 Camada de dados (Cognitive Data Science)

O enunciado pedia cenário de fazenda inteligente com sensores de umidade e irrigação
automática. O recorte adotado mantém o mesmo público: três sítios de agricultura familiar
do Vale do Ribeira, em **Eldorado, Registro e Iguape**, onde se planta banana, mandioca,
palmito pupunha, arroz e maracujá na beira do rio. Quando o rio não está subindo, o
problema é o inverso: o solo seca e a plantação sofre.

Modelo conceitual no brModelo com **6 entidades e 5 relacionamentos**, convertido em
**7 tabelas normalizadas até a 3FN**. O relacionamento N:N entre fazenda e cultivo virou a
tabela `fazenda_cultivo`, com chave primária composta.

### 3.8 Camada de nuvem (Plataformas Cognitivas)

AWS Academy Learner Lab, região `us-east-1`:

```
sensor -> CSV -> [ S3: smartfarm-medicoes-* ]
                      | evento de criação de objeto
                      v
              [ Lambda: processa-medicoes-*, Python 3.12 ]
                      | lê o CSV, conecta, grava
                      v
              [ RDS MySQL 8.4.11, db.t3.micro: smartfarm-db ]
                      |
                      +-> CloudWatch Logs: contagem de registros gravados
                      +-> MySQL Workbench: consulta e relatório por fazenda
```

O bucket **não** é público: quem lê o arquivo é a Lambda, por dentro da AWS. A biblioteca
`pymysql` é empacotada junto da função, e as credenciais ficam em variáveis de ambiente.

### 3.9 Camada de modelo

#### Machine Learning: comparação de algoritmos

Esta disciplina usa **série sintética**, modo que o enunciado permite desde que a origem,
as premissas e as limitações sejam declaradas. Gerador com semente **42**, **4.748 dias**
de 01/01/2013 a 31/12/2025.

A razão é metodológica: o objeto da disciplina é comparar três algoritmos em igualdade de
condições, e a série real tem apenas 458 dias de treino atravessando uma transição de seca
para cheia. O notebook traz a chave `USAR_DADOS_REAIS` e o CSV real acompanha a entrega,
com o resultado do experimento sobre dado real documentado como achado negativo.

Algoritmos comparados: Regressão Linear, Árvore de Decisão e KNN. Escolhido: **Regressão
Linear**.

#### Redes Neurais: previsão com dado real

| | |
|---|---|
| Alvo | **variação do nível em 24 h**, não o nível |
| Entradas | 9: `nivel_hoje`, `variacao_1d`, `variacao_2d`, `chuva_d0`, `chuva_2d`, `chuva_3d`, `chuva_7d`, `mes_sin`, `mes_cos` |
| Amostra | 239 dias de 2026, o ano aprovado no teste de qualidade |
| Divisão | cronológica, nunca sorteada |
| Pré-processamento | `Pipeline` com `StandardScaler` ajustado **só no treino** |

**Por que prever a variação e não o nível:** a autocorrelação do nível com um dia de
defasagem é **0,936**. Prevendo o nível, copiar a entrada já dá R² de 0,868, e o modelo
parece excelente sem ter aprendido nada. Prevendo a variação, a linha de base "amanhã
igual a hoje" vira prever zero, e o R² passa a medir o que o modelo acrescenta.

| Conjunto | Dias | Período | Nível máximo | Dias de risco |
|---|---|---|---|---|
| Treino | 167 | 13/01 a 05/09/2026 | 3,95 m | 8 |
| Validação | 36 | 06/09 a 11/10/2026 | 5,77 m | 27 |
| Teste | 36 | 12/10 a 16/11/2026 | 4,69 m | 21 |

A divisão caiu desequilibrada **de propósito**: o treino quase não tem cheia e o teste é
quase todo cheia. Foi mantida porque é o que acontece em operação, onde o modelo sempre
enfrenta cheias que não viu. Sortear deixaria o número bonito e a conclusão falsa.

**Validação** (o teste permaneceu fechado):

| Modelo | RMSE |
|---|---|
| Persistência | 0,295 m |
| MLP (64, 32), a do artigo de referência, alpha 0,01 | 0,476 m |
| **MLP (8, 4), alpha 1,0, escolhida** | **0,235 m** |

**Teste**, aberto uma única vez:

| Modelo | RMSE | Cobertura dos dias de risco | Perdidos | Falsos |
|---|---|---|---|---|
| Persistência | 0,274 m | | | |
| MLP (8, 4) | **0,224 m** | 90,5% | 2 | 7 |

Redução de **18,2%** no RMSE. A arquitetura maior perde para a linha de base: com 167 dias
de treino, 2.700 pesos ajustáveis decoram em vez de generalizar.

### 3.10 Estatística descritiva

Sobre os 620 dias com nível medido, dado real, sem simulação:

| Medida | Valor |
|---|---|
| Média | 1,8969 m |
| Mediana | 1,8750 m |
| Desvio padrão | 1,0497 m |
| Coeficiente de variação | 55,34% |
| Q1 / Q3 | 1,25 m / 2,3625 m |
| Assimetria (2º coef. de Pearson) | +0,0627 |
| Cauda superior / inferior | 3,4075 m / 1,1500 m |

A variável discreta escolhida é o **número de dias por semana acima da cota de atenção**,
restrita às semanas com sete dias medidos: 80 semanas, média 1,8625, mediana 0, moda 0,
CV 136,88%, assimetria +2,1916. **41 semanas (51,25%) com zero dias de atenção** e
**10 semanas (12,50%) com todos os sete**. A distribuição é bimodal na prática: ou a
semana é calma, ou é inteira de cheia.

---

## 4. Resultados e limitações

**O que funciona, com evidência:** a classificação em três faixas e o aviso local no
simulador Wokwi; a validação de entrada e as cinco proteções no programa Python; o banco
normalizado até a 3FN; o caminho S3 → Lambda → RDS com registro no CloudWatch; e a
previsão de 24 h batendo a persistência em 18,2% no conjunto de teste.

**O que é proposta, e não entrega:** a instalação em campo; a rede de três pontos com
comunicação entre eles; o envio de mensagem de texto; e a operação contínua na nuvem, que
hoje roda no Learner Lab e não no rio.

**Limitações honestas:**

1. **36 dias de teste.** O ganho de 18,2% tem incerteza grande. É um resultado real, não
   uma garantia.
2. **Um ano de chuva confiável.** O teste de qualidade reprovou 2024 e 2025, e sobraram
   239 dias. Mais anos mudariam o resultado, possivelmente para melhor.
3. **Um ponto de medição.** Sem estação a montante, o sistema não antecipa a onda de
   cheia que vem de cima; ele reage ao que já passa debaixo da ponte.
4. **Não é equipamento de proteção à vida.** Protótipo acadêmico. Em risco real, Defesa
   Civil, 199.

**O que o projeto demonstra, e vale mais que um número:** que conferir o dado oficial
antes de modelar mudou duas decisões de projeto, e que declarar um achado negativo, como
os modelos perdendo para a linha de base sobre a série real, é parte do trabalho e não uma
falha dele.

---

## 5. Estrutura do repositório

```
01-aicss-sistemas-embarcados/   firmware do ESP32
    codigo/parauau_repiquete_platformio_basico.zip
        platformio.ini, wokwi.toml, diagram.json, src/parauau_repiquete.ino
    codigo/parauau_repiquete_wokwi_v2/   firmware revisado, com NTC e sono profundo
    codigo/wokwi_simples/                versão de bancada
02-cds-banco-de-dados/          modelo conceitual, lógico e normalização
03-python/                      programa de regra e interface
    codigo/parauau_repiquete.py   domínio e regra de decisão
    codigo/app.py                 interface
    codigo/visual.py              apresentação
04-ciberseguranca/              o mesmo programa, analisado por risco
05-estatistica/                 script, base real, 4 gráficos e 3 tabelas
06-machine-learning/            ml_nivel_knn_arvore.ipynb + serie_jacupiranga.csv
07-redes-neurais/               rede_neural_mlp_nivel.ipynb + serie_jacupiranga.csv
08-plataformas-cognitivas/      arquitetura S3 -> Lambda -> RDS
09-aic-video/                   roteiro do vídeo integrador
```

Cada pasta traz o relatório em PDF da disciplina correspondente. Os notebooks estão
versionados **já executados**, com as saídas e os gráficos visíveis direto no GitHub.

## 6. Como reproduzir

**Notebooks (ML e Redes Neurais).** Abra o `.ipynb` no Jupyter ou no Colab, com o
`serie_jacupiranga.csv` na mesma pasta, e execute tudo. Os notebooks já vêm com as saídas
e os gráficos da última execução. Dependências: `pandas`, `numpy`, `scikit-learn`,
`matplotlib`, `joblib`.

**Estatística.** `python3 analise_estatistica_parauau.py`, com a base na mesma pasta.
Gera os quatro gráficos, as três tabelas e a saída completa.

**Programa Python.** `pip install -r requirements.txt` e depois `python3 app.py` para a
interface, ou `python3 parauau_repiquete.py` para o menu de terminal.

**Firmware.** Abra a pasta do PlatformIO no VS Code com a extensão Wokwi e rode a
simulação. Em bancada, `MODO_CAMPO 0` usa o potenciômetro no lugar do pluviômetro.

**Nuvem.** O relatório de Plataformas Cognitivas traz o passo a passo no Learner Lab.
Nenhuma credencial acompanha a entrega: as da Lambda ficam em variáveis de ambiente.

---

## 7. Dados e uso

Os dados hidrológicos são **públicos**, obtidos do SIBH da SP Águas. Nenhum dado interno
ou não público da agência foi utilizado.

Trabalho acadêmico, apresentado à FIAP como Global Solution 2026.2. O código serve estudo
e reprodução dos resultados, não operação real de alerta.

> O sistema não resolve a cheia. Ele compra uma noite de antecedência, e para uma família
> ribeirinha essa noite é a diferença entre tirar os documentos do armário e perdê-los.
