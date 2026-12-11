// =====================================================================
// Parauaú Repiquete - Sistema IoT de Alerta Antecipado de Cheias
// Global Solution 2026.2 - AI Computer Systems & Sensors (AICSS)
//
// ESP32 + HC-SR04 (nível do rio) + potenciômetro (pluviômetro simulado)
// + LEDs verde/amarelo/vermelho + buzzer + botão de leitura imediata
// =====================================================================

// ---------- Pinos ----------
const int PINO_TRIG    = 5;
const int PINO_ECHO    = 18;
const int PINO_CHUVA   = 34;   // entrada analógica (ADC1)
const int LED_VERDE    = 25;
const int LED_AMARELO  = 26;
const int LED_VERMELHO = 27;
const int PINO_BUZZER  = 23;
const int PINO_BOTAO   = 4;

// ---------- Parâmetros do cenário ----------
const float ALTURA_SENSOR_M = 4.0;   // sensor instalado numa ponte a 4 m do leito
const float COTA_ATENCAO_M  = 2.0;   // nível a partir do qual a família deve se preparar
const float COTA_CRITICA_M  = 3.0;   // nível a partir do qual a família deve sair
const float CHUVA_MAX_MMH   = 50.0;  // fundo de escala do pluviômetro simulado
const float CHUVA_FORTE_MMH = 10.0;  // a partir daqui a chuva é considerada forte

// Intervalo entre leituras automáticas.
// Na simulação: 2 s, para a demonstração ficar visível.
// Em campo: 5 min (300000 ms). A cheia do Ribeira sobe ao longo de horas,
// então 5 min detecta a subida a tempo e economiza energia do dispositivo.
const unsigned long INTERVALO_MS = 2000;

// Cada leitura de nível é a média de 5 medições, para reduzir o efeito
// de ondas e reflexos na superfície da água.
const int AMOSTRAS = 5;

enum Status { NORMAL, ATENCAO, CRITICO };

Status statusAtual = NORMAL;
unsigned long ultimaLeitura = 0;
unsigned long ultimoBip = 0;
bool buzzerLigado = false;

// ---------- Sensores ----------

// Mede a distância do sensor até a água, em cm. Retorna -1 se não houver eco.
float medirDistanciaCm() {
  digitalWrite(PINO_TRIG, LOW);
  delayMicroseconds(2);
  digitalWrite(PINO_TRIG, HIGH);
  delayMicroseconds(10);
  digitalWrite(PINO_TRIG, LOW);

  unsigned long duracao = pulseIn(PINO_ECHO, HIGH, 30000);  // timeout de 30 ms
  if (duracao == 0) return -1;
  return duracao * 0.0343 / 2.0;  // velocidade do som: 0,0343 cm/us (ida e volta)
}

// Nível do rio em metros = altura do sensor - distância até a água.
// Retorna -1 se todas as medições falharem (sensor com defeito).
float lerNivelM() {
  float soma = 0;
  int validas = 0;

  for (int i = 0; i < AMOSTRAS; i++) {
    float d = medirDistanciaCm();
    if (d >= 2 && d <= 400) {  // faixa de operação do HC-SR04
      soma += d;
      validas++;
    }
    delay(30);
  }

  if (validas == 0) return -1;

  float nivel = ALTURA_SENSOR_M - (soma / validas) / 100.0;
  if (nivel < 0) nivel = 0;
  return nivel;
}

// Converte a posição do potenciômetro (0 a 4095) em chuva de 0 a 50 mm/h.
float lerChuvaMmh() {
  int bruto = analogRead(PINO_CHUVA);
  return bruto * CHUVA_MAX_MMH / 4095.0;
}

// ---------- Regras de decisão ----------

Status classificar(float nivel, float chuva) {
  // Falha no sensor: o sistema não assume que está tudo bem.
  if (nivel < 0) return ATENCAO;

  bool chuvaForte = chuva >= CHUVA_FORTE_MMH;

  if (nivel >= COTA_CRITICA_M) return CRITICO;
  if (nivel >= COTA_ATENCAO_M && chuvaForte) return CRITICO;  // rio alto e ainda vai subir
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

// ---------- Atuadores ----------

void atualizarLeds(Status s) {
  digitalWrite(LED_VERDE,    s == NORMAL);
  digitalWrite(LED_AMARELO,  s == ATENCAO);
  digitalWrite(LED_VERMELHO, s == CRITICO);
}

// No nível CRÍTICO o buzzer bipa de forma intermitente (300 ms ligado / 300 ms desligado).
void atualizarBuzzer() {
  if (statusAtual != CRITICO) {
    noTone(PINO_BUZZER);
    buzzerLigado = false;
    return;
  }
  if (millis() - ultimoBip >= 300) {
    ultimoBip = millis();
    buzzerLigado = !buzzerLigado;
    if (buzzerLigado) tone(PINO_BUZZER, 1000);
    else noTone(PINO_BUZZER);
  }
}

// ---------- Leitura completa ----------

void fazerLeitura(const char* origem) {
  float nivel = lerNivelM();
  float chuva = lerChuvaMmh();
  bool falhaSensor = nivel < 0;

  statusAtual = classificar(nivel, chuva);
  atualizarLeds(statusAtual);

  // Linha de dados em CSV: tempo_s,nivel_m,chuva_mmh,status,origem
  Serial.print(millis() / 1000);
  Serial.print(',');
  if (falhaSensor) Serial.print("NA");
  else Serial.print(nivel, 2);
  Serial.print(',');
  Serial.print(chuva, 1);
  Serial.print(',');
  Serial.print(nomeStatus(statusAtual));
  Serial.print(',');
  Serial.println(origem);

  // Linha de orientação, começando com "#" para ser ignorada por quem ler o CSV
  Serial.print("# ");
  Serial.println(orientacao(statusAtual, falhaSensor));
}

// ---------- Programa principal ----------

void setup() {
  Serial.begin(115200);

  pinMode(PINO_TRIG, OUTPUT);
  pinMode(PINO_ECHO, INPUT);
  pinMode(LED_VERDE, OUTPUT);
  pinMode(LED_AMARELO, OUTPUT);
  pinMode(LED_VERMELHO, OUTPUT);
  pinMode(PINO_BUZZER, OUTPUT);
  pinMode(PINO_BOTAO, INPUT_PULLUP);

  Serial.println("# Parauau Repiquete - alerta de cheia");
  Serial.println("# Cotas: atencao 2.0 m | critico 3.0 m | chuva forte 10 mm/h");
  Serial.println("tempo_s,nivel_m,chuva_mmh,status,origem");

  fazerLeitura("inicio");
  ultimaLeitura = millis();
}

void loop() {
  // Pedido do morador: botão força uma leitura imediata
  if (digitalRead(PINO_BOTAO) == LOW) {
    fazerLeitura("botao");
    ultimaLeitura = millis();
    while (digitalRead(PINO_BOTAO) == LOW) delay(10);  // espera soltar o botão
  }

  // Leitura periódica automática
  if (millis() - ultimaLeitura >= INTERVALO_MS) {
    ultimaLeitura = millis();
    fazerLeitura("auto");
  }

  atualizarBuzzer();
}
