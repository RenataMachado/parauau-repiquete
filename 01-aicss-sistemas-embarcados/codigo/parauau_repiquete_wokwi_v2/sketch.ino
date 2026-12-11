// =====================================================================
// Parauau Repiquete - Sistema IoT de Alerta Antecipado de Cheias
// Global Solution 2026.2 - AI Computer Systems & Sensors (AICSS)
// Renata Karoline Ruela Machado - RM 575149 - Turma 1TIAPR2026
//
// Versao 2, revisada apos o parecer do professor. O que mudou:
//   1. Hibernacao (deep sleep) com intervalo adaptativo
//   2. Botao por interrupcao, com debounce por tempo e deteccao de travamento
//   3. Mediana no lugar da media, mais verificacao de variacao suspeita
//   4. Rotina de conectividade de fato implementada
//   5. Compensacao da velocidade do som pela temperatura medida
//   6. Leitura de chuva isolada atras de uma interface, analogica ou digital
//   7. Cotas corrigidas para as oficiais da SP Aguas (2,29 m e 2,70 m)
//
// ---------------------------------------------------------------------
// AVISO DE LIMITACAO DE USO
//
// Este e um PROTOTIPO ACADEMICO montado com componentes de prototipagem
// (ESP32 DevKit, HC-SR04, modulos de bancada). Ele NAO e um equipamento
// homologado para aplicacoes de seguranca da vida (Life-Safety) e NAO
// deve ser usado como unica fonte de alerta para evacuacao.
//
// Faltam, entre outros: redundancia de sensores e de alimentacao,
// certificacao de grau de protecao (IP) para exposicao a chuva e
// umidade, watchdog externo, tratamento completo de falhas, calibracao
// rastreavel e validacao em campo por orgao competente.
//
// O sistema e complementar aos canais oficiais da Defesa Civil, nunca
// substituto. Em emergencia, o numero e 199.
// =====================================================================

#include <driver/rtc_io.h>
#include <driver/gpio.h>
#include <esp_sleep.h>

// =====================================================================
// 0. MODO DE OPERACAO
// =====================================================================
// 0 = simulacao no Wokwi (tempos curtos, sem WiFi, para a demonstracao)
// 1 = campo (tempos reais, WiFi ligado)
#define MODO_CAMPO 0

// 0 = pluviometro simulado por potenciometro (sinal ANALOGICO)
// 1 = pluviometro real de bascula (sinal DIGITAL, por pulsos)
#define PLUVIOMETRO_DIGITAL 0

#if MODO_CAMPO
  #include <WiFi.h>
  #include <HTTPClient.h>
#endif

// ---------- Pinos ----------
const int PINO_TRIG    = 5;
const int PINO_ECHO    = 18;
const int PINO_CHUVA   = 34;   // ADC1, potenciometro do simulador
const int PINO_TEMP    = 35;   // ADC1, termistor NTC
// Pluviometro real de bascula entra num pino diferente, de proposito:
// os GPIO 34 a 39 do ESP32 sao somente de entrada e NAO possuem resistor
// de pull-up interno, que o contato seco da bascula exige.
const int PINO_CHUVA_PULSO = 13;
const int LED_VERDE    = 25;   // RTC GPIO, permite manter o nivel no sono
const int LED_AMARELO  = 26;   // RTC GPIO
const int LED_VERMELHO = 27;   // RTC GPIO
const int PINO_BUZZER  = 23;
const int PINO_BOTAO   = 4;    // RTC GPIO, permite acordar o ESP32

// ---------- Parametros do cenario ----------
const float ALTURA_SENSOR_M = 4.0;    // sensor na ponte, 4 m acima do leito

// Cotas oficiais publicadas pela SP Aguas para o rio Jacupiranga.
// Ver limitacao conhecida no relatorio: a serie do posto 4F-042 sugere
// que o zero da regua e diferente do posto que originou estas cotas.
const float COTA_ATENCAO_M  = 2.29;
const float COTA_CRITICA_M  = 2.70;

const float CHUVA_MAX_MMH   = 50.0;   // fundo de escala do pluviometro simulado
const float CHUVA_FORTE_MMH = 10.0;   // a partir daqui a chuva e considerada forte

// ---------- Intervalo adaptativo entre leituras ----------
// O consumo e dominado pelo tempo acordado, entao o dispositivo dorme
// entre as leituras. O intervalo encurta quando o risco aumenta.
#if MODO_CAMPO
  const uint64_t SONO_NORMAL_S  = 300;   // 5 min
  const uint64_t SONO_ATENCAO_S = 150;   // 2,5 min, intervalo intermediario
#else
  const uint64_t SONO_NORMAL_S  = 5;
  const uint64_t SONO_ATENCAO_S = 3;
#endif

// ---------- Qualidade da medicao ----------
const int   AMOSTRAS          = 7;     // impar, para a mediana cair num valor real
const float VARIACAO_SUSPEITA = 0.10;  // 10 % em relacao a leitura anterior
const float TEMP_PADRAO_C     = 25.0;  // usada se o termistor falhar

// ---------- Botao ----------
const unsigned long DEBOUNCE_MS      = 250;
const unsigned long BOTAO_TRAVADO_MS = 5000;  // preso por 5 s = defeito

enum Status { NORMAL, ATENCAO, CRITICO };

// Variaveis que precisam sobreviver ao deep sleep ficam na memoria RTC.
RTC_DATA_ATTR int   ciclos          = 0;
RTC_DATA_ATTR float nivelAnterior   = -1.0;
RTC_DATA_ATTR int   statusAnteriorI = NORMAL;
RTC_DATA_ATTR bool  botaoComDefeito = false;
#if PLUVIOMETRO_DIGITAL
RTC_DATA_ATTR uint32_t basculadas   = 0;   // pulsos acumulados do pluviometro
#endif

Status statusAtual = NORMAL;

// Sinalizadores escritos pela interrupcao do botao.
volatile bool          botaoPedido = false;
volatile unsigned long botaoUltimo = 0;

// =====================================================================
// 1. BOTAO POR INTERRUPCAO
// =====================================================================
// O codigo antigo usava "while (digitalRead(BOTAO) == LOW) delay(10)",
// que prende o programa enquanto o botao estiver em nivel baixo. Se o
// botao oxidar, ficar preso ou entrar em curto, o sistema inteiro para
// e nenhum alerta e emitido. A rotina abaixo nunca espera: a interrupcao
// so anota que houve um pedido, e o descarte de repiques e feito por
// tempo (debounce), nao por espera.

void IRAM_ATTR aoApertarBotao() {
  unsigned long agora = millis();
  if (agora - botaoUltimo >= DEBOUNCE_MS) {
    botaoUltimo = agora;
    botaoPedido = true;
  }
}

// Botao presionado continuamente por muito tempo nao e uso, e defeito.
// Nesse caso ele e ignorado e o sistema segue funcionando normalmente.
void verificarBotaoTravado() {
  static unsigned long desdeQuandoBaixo = 0;

  if (digitalRead(PINO_BOTAO) == LOW) {
    if (desdeQuandoBaixo == 0) desdeQuandoBaixo = millis();
    if (!botaoComDefeito && millis() - desdeQuandoBaixo > BOTAO_TRAVADO_MS) {
      botaoComDefeito = true;
      botaoPedido = false;
      Serial.println("# ALERTA DE HARDWARE: botao preso em nivel baixo, entrada ignorada");
    }
  } else {
    desdeQuandoBaixo = 0;
    if (botaoComDefeito) {
      botaoComDefeito = false;
      Serial.println("# Botao normalizado, entrada reativada");
    }
  }
}

// =====================================================================
// 2. TEMPERATURA E VELOCIDADE DO SOM
// =====================================================================
// O codigo antigo usava 0,0343 cm/us, que vale para 20 graus. A
// velocidade do som no ar depende da temperatura:
//     v = 331,3 + 0,606 * T   (m/s)
// Entre 0 e 40 graus ela varia de 331 a 355 m/s, ou seja 7 %. Num
// sensor a 4 m da agua isso da ate 14 cm de erro, o suficiente para
// confundir a cota de atencao com a de alerta, que estao a 41 cm uma da
// outra. Por isso a temperatura e medida e a velocidade recalculada.

float lerTemperaturaC() {
  const float R_SERIE = 10000.0;   // resistor do divisor
  const float R_NOMINAL = 10000.0; // NTC a 25 graus
  const float BETA = 3950.0;
  const float T_NOMINAL_K = 298.15;

  int bruto = analogRead(PINO_TEMP);
  if (bruto <= 0 || bruto >= 4095) return TEMP_PADRAO_C;   // leitura invalida

  float resistencia = R_SERIE * bruto / (4095.0 - bruto);
  float inv = 1.0 / T_NOMINAL_K + (1.0 / BETA) * log(resistencia / R_NOMINAL);
  float tempC = 1.0 / inv - 273.15;

  // Fora desta faixa a leitura nao e plausivel para o Vale do Ribeira.
  if (tempC < -10.0 || tempC > 60.0) return TEMP_PADRAO_C;
  return tempC;
}

// Retorna cm por microssegundo, ja considerando ida e volta do pulso.
float velocidadeSomCmUs(float tempC) {
  float v_ms = 331.3 + 0.606 * tempC;
  return v_ms / 10000.0;   // m/s para cm/us
}

// =====================================================================
// 3. MEDICAO DE NIVEL COM MEDIANA
// =====================================================================
// A media e sensivel a valores discrepantes: uma unica reflexao falsa
// no tronco que passa ou na crista de uma onda desloca o resultado. A
// mediana descarta naturalmente esses extremos, porque so olha o valor
// central das leituras ordenadas.

float medirDistanciaCm(float cmPorUs) {
  digitalWrite(PINO_TRIG, LOW);
  delayMicroseconds(2);
  digitalWrite(PINO_TRIG, HIGH);
  delayMicroseconds(10);
  digitalWrite(PINO_TRIG, LOW);

  unsigned long duracao = pulseIn(PINO_ECHO, HIGH, 30000);
  if (duracao == 0) return -1;
  return duracao * cmPorUs / 2.0;
}

void ordenar(float v[], int n) {
  for (int i = 1; i < n; i++) {
    float chave = v[i];
    int j = i - 1;
    while (j >= 0 && v[j] > chave) { v[j + 1] = v[j]; j--; }
    v[j + 1] = chave;
  }
}

// Nivel do rio em metros. Retorna -1 se nao houver leitura valida.
float lerNivelM(float tempC) {
  float cmPorUs = velocidadeSomCmUs(tempC);
  float amostras[AMOSTRAS];
  int validas = 0;

  for (int i = 0; i < AMOSTRAS; i++) {
    float d = medirDistanciaCm(cmPorUs);
    if (d >= 2 && d <= 400) amostras[validas++] = d;   // faixa do HC-SR04
    delay(30);
  }

  if (validas == 0) return -1;

  ordenar(amostras, validas);
  float mediana = amostras[validas / 2];

  float nivel = ALTURA_SENSOR_M - mediana / 100.0;
  return nivel < 0 ? 0 : nivel;
}

// Variacao grande entre duas leituras pode ser ruido, mas tambem pode
// ser o proprio repiquete, que e o evento que o sistema existe para
// detectar. Por isso a leitura suspeita NAO e descartada: ela e
// confirmada por uma segunda medicao imediata. Se as duas concordarem,
// a subida e real. Se nao, a leitura e considerada ruido.
float lerNivelConfirmado(float tempC, bool* suspeita) {
  *suspeita = false;
  float nivel = lerNivelM(tempC);
  if (nivel < 0 || nivelAnterior < 0) return nivel;

  float variacao = fabs(nivel - nivelAnterior) / max(nivelAnterior, 0.10f);
  if (variacao <= VARIACAO_SUSPEITA) return nivel;

  *suspeita = true;
  Serial.print("# Leitura suspeita: variacao de ");
  Serial.print(variacao * 100.0, 1);
  Serial.println(" % em relacao a anterior. Confirmando...");

  delay(200);
  float confirmacao = lerNivelM(tempC);
  if (confirmacao < 0) return nivelAnterior;

  if (fabs(confirmacao - nivel) <= 0.05) {
    Serial.println("# Confirmada: a variacao e real, nao e ruido.");
    return confirmacao;
  }

  Serial.println("# Nao confirmada: tratada como ruido, mantido o valor anterior.");
  return nivelAnterior;
}

// =====================================================================
// 4. LEITURA DE CHUVA
// =====================================================================
// O potenciometro do simulador entrega um valor ANALOGICO proporcional
// a posicao do eixo. Um pluviometro real de bascula entrega PULSOS
// DIGITAIS: cada vez que a cacamba enche e vira, fecha um contato, e
// cada pulso equivale a um volume fixo de chuva (tipicamente 0,2 mm).
//
// Sao naturezas diferentes de sinal, e a troca exigiria reescrever a
// leitura. Para que isso nao contamine o resto do programa, as duas
// implementacoes ficam atras da mesma funcao lerChuvaMmh(). O codigo
// que decide o alerta nao sabe nem precisa saber qual sensor esta ligado.

#if PLUVIOMETRO_DIGITAL

const float MM_POR_BASCULADA = 0.2;

void IRAM_ATTR aoBascular() { basculadas++; }

// Taxa de chuva = volume acumulado na janela dividido pela duracao dela.
// Observacao honesta: durante o deep sleep o contador por interrupcao
// nao roda. Numa implementacao de campo, o pulso do pluviometro precisa
// acordar o ESP32 (wakeup ext1) ou ser contado por um circuito externo.
float lerChuvaMmh() {
  float janelaH = SONO_NORMAL_S / 3600.0;
  float mm = basculadas * MM_POR_BASCULADA;
  basculadas = 0;
  return janelaH > 0 ? mm / janelaH : 0;
}

#else

float lerChuvaMmh() {
  int bruto = analogRead(PINO_CHUVA);
  return bruto * CHUVA_MAX_MMH / 4095.0;
}

#endif

// =====================================================================
// 5. REGRA DE DECISAO
// =====================================================================

Status classificar(float nivel, float chuva) {
  if (nivel < 0) return ATENCAO;   // falha de sensor nao vira "tudo bem"

  bool chuvaForte = chuva >= CHUVA_FORTE_MMH;

  if (nivel >= COTA_CRITICA_M) return CRITICO;
  if (nivel >= COTA_ATENCAO_M && chuvaForte) return CRITICO;
  if (nivel >= COTA_ATENCAO_M || chuvaForte) return ATENCAO;
  return NORMAL;
}

const char* nomeStatus(Status s) {
  if (s == CRITICO) return "CRITICO";
  if (s == ATENCAO) return "ATENCAO";
  return "NORMAL";
}

const char* orientacao(Status s, bool falhaSensor) {
  if (falhaSensor) return "Falha no sensor de nivel: verifique o equipamento e acompanhe o rio.";
  if (s == CRITICO) return "Va agora para um local alto. Em emergencia, ligue 199 (Defesa Civil).";
  if (s == ATENCAO) return "Prepare-se: separe documentos e planeje a retirada de animais e equipamentos.";
  return "Sem risco no momento.";
}

// =====================================================================
// 6. ATUADORES
// =====================================================================

void atualizarLeds(Status s) {
  digitalWrite(LED_VERDE,    s == NORMAL);
  digitalWrite(LED_AMARELO,  s == ATENCAO);
  digitalWrite(LED_VERMELHO, s == CRITICO);
}

// Mantem o nivel dos LEDs durante o deep sleep. Sem isso o pino volta
// ao padrao e o morador veria o sinaleiro apagado entre as leituras.
void travarLedsParaSono() {
  gpio_hold_en((gpio_num_t)LED_VERDE);
  gpio_hold_en((gpio_num_t)LED_AMARELO);
  gpio_hold_en((gpio_num_t)LED_VERMELHO);
  gpio_deep_sleep_hold_en();
}

void destravarLeds() {
  gpio_hold_dis((gpio_num_t)LED_VERDE);
  gpio_hold_dis((gpio_num_t)LED_AMARELO);
  gpio_hold_dis((gpio_num_t)LED_VERMELHO);
}

void biparCritico() {
  static unsigned long ultimoBip = 0;
  static bool ligado = false;
  if (millis() - ultimoBip < 300) return;
  ultimoBip = millis();
  ligado = !ligado;
  if (ligado) tone(PINO_BUZZER, 1000);
  else        noTone(PINO_BUZZER);
}

// =====================================================================
// 7. CONECTIVIDADE
// =====================================================================
// A versao anterior mencionava envio de dados sem ter rotina para isso,
// o que era uma inconsistencia. Agora o envio existe de fato.
//
// Regra de projeto: a conectividade e OPCIONAL. O alerta local (LED,
// buzzer) nunca espera pela rede, porque no Vale do Ribeira a conexao
// costuma cair exatamente durante a tempestade. O envio tem tempo
// limite curto e, se falhar, o sistema segue normalmente.

#if MODO_CAMPO
const char* WIFI_SSID  = "Wokwi-GUEST";
const char* WIFI_SENHA = "";
const char* URL_API    = "http://exemplo.invalido/telemetria";
const unsigned long WIFI_TIMEOUT_MS = 8000;

bool conectarWiFi() {
  if (WiFi.status() == WL_CONNECTED) return true;
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_SENHA);
  unsigned long inicio = millis();
  while (WiFi.status() != WL_CONNECTED && millis() - inicio < WIFI_TIMEOUT_MS) {
    delay(100);
  }
  return WiFi.status() == WL_CONNECTED;
}

void enviarTelemetria(float nivel, float chuva, float tempC, Status s) {
  if (!conectarWiFi()) {
    Serial.println("# Sem rede: leitura guardada apenas localmente.");
    return;
  }
  String corpo = String("{\"posto\":\"4F-042\",\"nivel_m\":") + String(nivel, 2) +
                 ",\"chuva_mmh\":" + String(chuva, 1) +
                 ",\"temp_c\":"    + String(tempC, 1) +
                 ",\"status\":\""  + nomeStatus(s) + "\"}";

  HTTPClient http;
  http.setConnectTimeout(5000);
  http.begin(URL_API);
  http.addHeader("Content-Type", "application/json");
  int codigo = http.POST(corpo);
  Serial.print("# Envio HTTP, codigo ");
  Serial.println(codigo);
  http.end();
  WiFi.disconnect(true);   // desliga o radio, que e o que mais consome
}
#else
void enviarTelemetria(float, float, float, Status) {
  Serial.println("# Modo simulacao: envio de telemetria desativado.");
}
#endif

// =====================================================================
// 8. CICLO DE MEDICAO
// =====================================================================

void fazerLeitura(const char* origem) {
  float tempC = lerTemperaturaC();
  bool suspeita = false;
  float nivel = lerNivelConfirmado(tempC, &suspeita);
  float chuva = lerChuvaMmh();
  bool falhaSensor = nivel < 0;

  statusAtual = classificar(nivel, chuva);
  atualizarLeds(statusAtual);

  if (!falhaSensor) nivelAnterior = nivel;

  if ((int)statusAtual != statusAnteriorI) {
    Serial.print("# MUDANCA DE FAIXA: ");
    Serial.print(nomeStatus((Status)statusAnteriorI));
    Serial.print(" -> ");
    Serial.println(nomeStatus(statusAtual));
    statusAnteriorI = (int)statusAtual;
  }

  // CSV: ciclo,nivel_m,chuva_mmh,temp_c,status,origem,suspeita
  Serial.print(ciclos);
  Serial.print(',');
  if (falhaSensor) Serial.print("NA"); else Serial.print(nivel, 2);
  Serial.print(',');
  Serial.print(chuva, 1);
  Serial.print(',');
  Serial.print(tempC, 1);
  Serial.print(',');
  Serial.print(nomeStatus(statusAtual));
  Serial.print(',');
  Serial.print(origem);
  Serial.print(',');
  Serial.println(suspeita ? "sim" : "nao");

  Serial.print("# ");
  Serial.println(orientacao(statusAtual, falhaSensor));

  enviarTelemetria(nivel, chuva, tempC, statusAtual);
}

// =====================================================================
// 9. HIBERNACAO
// =====================================================================
// O dispositivo e alimentado por bateria com painel solar. Ficar
// acordado entre leituras desperdica a carga sem nenhum ganho, porque
// o rio nao muda de forma relevante em poucos segundos. O ESP32 entra
// em deep sleep e acorda por duas razoes: o tempo programado ou o
// morador apertando o botao.
//
// O intervalo e adaptativo: quanto maior o risco, mais curto o sono.
// No estado CRITICO o dispositivo nao dorme, porque precisa manter o
// buzzer e reavaliar continuamente.

void dormir(Status s) {
  uint64_t segundos = (s == ATENCAO) ? SONO_ATENCAO_S : SONO_NORMAL_S;

  Serial.print("# Hibernando por ");
  Serial.print((unsigned long)segundos);
  Serial.println(" s. Acorda por tempo ou pelo botao.");
  Serial.flush();

  travarLedsParaSono();

  esp_sleep_enable_timer_wakeup(segundos * 1000000ULL);
  rtc_gpio_pullup_en((gpio_num_t)PINO_BOTAO);
  rtc_gpio_pulldown_dis((gpio_num_t)PINO_BOTAO);
  esp_sleep_enable_ext0_wakeup((gpio_num_t)PINO_BOTAO, 0);   // acorda em nivel baixo

  esp_deep_sleep_start();
}

// =====================================================================
// 10. PROGRAMA PRINCIPAL
// =====================================================================

void setup() {
  Serial.begin(115200);
  delay(100);
  destravarLeds();

  pinMode(PINO_TRIG, OUTPUT);
  pinMode(PINO_ECHO, INPUT);
  pinMode(LED_VERDE, OUTPUT);
  pinMode(LED_AMARELO, OUTPUT);
  pinMode(LED_VERMELHO, OUTPUT);
  pinMode(PINO_BUZZER, OUTPUT);
  pinMode(PINO_BOTAO, INPUT_PULLUP);
  attachInterrupt(digitalPinToInterrupt(PINO_BOTAO), aoApertarBotao, FALLING);

#if PLUVIOMETRO_DIGITAL
  pinMode(PINO_CHUVA_PULSO, INPUT_PULLUP);
  attachInterrupt(digitalPinToInterrupt(PINO_CHUVA_PULSO), aoBascular, FALLING);
#endif

  esp_sleep_wakeup_cause_t causa = esp_sleep_get_wakeup_cause();
  const char* origem = "auto";
  if (ciclos == 0) {
    Serial.println("# Parauau Repiquete v2 - alerta de cheia");
    Serial.println("# PROTOTIPO ACADEMICO. Nao homologado para Life-Safety.");
    Serial.print("# Cotas oficiais SP Aguas: atencao ");
    Serial.print(COTA_ATENCAO_M, 2);
    Serial.print(" m | critico ");
    Serial.print(COTA_CRITICA_M, 2);
    Serial.println(" m | chuva forte 10 mm/h");
    Serial.println("ciclo,nivel_m,chuva_mmh,temp_c,status,origem,suspeita");
    origem = "inicio";
  } else if (causa == ESP_SLEEP_WAKEUP_EXT0) {
    origem = "botao";
  }

  ciclos++;
  fazerLeitura(origem);

  // So continua acordado se houver motivo. Caso contrario, hiberna.
  if (statusAtual != CRITICO) dormir(statusAtual);

  Serial.println("# Estado CRITICO: dispositivo permanece acordado.");
}

void loop() {
  // Este laco so roda no estado CRITICO.
  biparCritico();
  verificarBotaoTravado();

  if (botaoPedido && !botaoComDefeito) {
    botaoPedido = false;
    ciclos++;
    fazerLeitura("botao");
  }

  static unsigned long ultimaAuto = 0;
  if (millis() - ultimaAuto >= 10000) {   // reavalia a cada 10 s
    ultimaAuto = millis();
    ciclos++;
    fazerLeitura("auto");
    if (statusAtual != CRITICO) {
      noTone(PINO_BUZZER);
      dormir(statusAtual);   // risco passou, volta a hibernar
    }
  }
}
