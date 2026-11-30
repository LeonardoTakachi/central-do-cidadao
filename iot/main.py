# main.py - Monitor de vagas de estacionamento (Computer Organization and Architecture)
# Raspberry Pi Pico + MicroPython, simulado no Wokwi.
# Entrada -> processamento -> saída:
#   3 sensores HC-SR04  ->  média de 3 leituras, ocupada se < 50 cm  ->  LEDs, LCD, cancela, buzzer, Serial
#
# No Wokwi, adicione também o arquivo logica.py ao projeto (botão "+" ao lado das abas).

from machine import Pin, PWM, I2C, time_pulse_us
import time

import logica

# ---------------------------------------------------------------- pinos (mapa de 10/11/2026)
SENSORES = [(2, 3), (6, 7), (8, 9)]            # (TRIG, ECHO) das vagas 1, 2 e 3 (PCD)
LEDS = [(10, 11), (12, 13), (14, 15)]          # (verde, vermelho) de cada vaga
PINO_SERVO = 16
PINO_BUZZER = 17
I2C_SDA, I2C_SCL, LCD_ENDERECO = 4, 5, 0x27


# ---------------------------------------------------------------- driver do LCD 16x2 I2C (PCF8574)
class LCD:
    """Driver mínimo do HD44780 via expansor PCF8574, sem bibliotecas externas."""
    LUZ, EN, RS = 0x08, 0x04, 0x01

    def __init__(self, i2c, endereco):
        self.i2c, self.end = i2c, endereco
        time.sleep_ms(50)
        for _ in range(3):
            self._nibble(0x30)
            time.sleep_ms(5)
        self._nibble(0x20)                     # modo 4 bits
        for cmd in (0x28, 0x0C, 0x06, 0x01):   # 2 linhas, display ligado, cursor avança, limpa
            self._cmd(cmd)
        time.sleep_ms(2)

    def _escrever(self, byte):
        self.i2c.writeto(self.end, bytes([byte | self.LUZ]))

    def _nibble(self, dado):
        self._escrever(dado | self.EN)
        self._escrever(dado & ~self.EN)

    def _byte(self, valor, rs):
        self._nibble((valor & 0xF0) | rs)
        self._nibble(((valor << 4) & 0xF0) | rs)

    def _cmd(self, cmd):
        self._byte(cmd, 0)

    def linha(self, numero, texto):
        self._cmd(0x80 | (0x40 if numero else 0x00))
        for c in "{:<16}".format(texto)[:16]:
            self._byte(ord(c), self.RS)


# ---------------------------------------------------------------- hardware
trigs = [Pin(t, Pin.OUT) for t, _ in SENSORES]
echos = [Pin(e, Pin.IN) for _, e in SENSORES]
leds = [(Pin(v, Pin.OUT), Pin(r, Pin.OUT)) for v, r in LEDS]
servo = PWM(Pin(PINO_SERVO))
servo.freq(50)
buzzer = Pin(PINO_BUZZER, Pin.OUT)
lcd = LCD(I2C(0, sda=Pin(I2C_SDA), scl=Pin(I2C_SCL), freq=400000), LCD_ENDERECO)


def medir_distancia(i):
    """Uma leitura do HC-SR04 em cm (None se não houver eco)."""
    trigs[i].low()
    time.sleep_us(2)
    trigs[i].high()
    time.sleep_us(10)
    trigs[i].low()
    duracao = time_pulse_us(echos[i], 1, 30000)
    if duracao < 0:
        return None
    return duracao * 0.0343 / 2


def distancia_media(i):
    leituras = []
    for _ in range(logica.LEITURAS_MEDIA):
        leituras.append(medir_distancia(i))
        time.sleep_ms(10)
    return logica.media(leituras)


def atualizar_led(i, ocupada):
    verde, vermelho = leds[i]
    verde.value(0 if ocupada else 1)
    vermelho.value(1 if ocupada else 0)


def mover_cancela(graus):
    # 0° = pulso de 0,5 ms; 180° = 2,5 ms; período de 20 ms
    pulso_us = 500 + graus * 2000 // 180
    servo.duty_u16(pulso_us * 65535 // 20000)


def alerta_pcd():
    for _ in range(3):
        buzzer.on()
        time.sleep_ms(150)
        buzzer.off()
        time.sleep_ms(150)


def atualizar_display(livres):
    l1, l2 = logica.textos_display(livres)
    lcd.linha(0, l1)
    lcd.linha(1, l2)


def enviar_status(ocupadas):
    print(logica.status_json(ocupadas))   # a ponte da Fase 4 lê esta linha


# ---------------------------------------------------------------- loop principal
anterior = None
while True:
    ocupadas = [logica.vaga_ocupada(distancia_media(i)) for i in range(len(SENSORES))]
    if ocupadas != anterior:                  # só atualiza quando algo muda
        for i, ocupada in enumerate(ocupadas):
            atualizar_led(i, ocupada)
        livres = logica.contar_livres(ocupadas)
        mover_cancela(logica.angulo_cancela(livres))
        atualizar_display(livres)
        if anterior is not None and logica.alerta_pcd(anterior, ocupadas):
            alerta_pcd()
        enviar_status(ocupadas)
        anterior = ocupadas
    time.sleep_ms(300)
