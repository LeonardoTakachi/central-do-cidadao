# iot/ — Monitor de vagas (Computer Organization and Architecture)

Raspberry Pi Pico + MicroPython no Wokwi. Três sensores HC-SR04 medem as vagas (média de 3 leituras; ocupada abaixo de 50 cm). A Pico acende o LED verde ou vermelho de cada vaga, mostra "Vagas livres: X" ou "LOTADO!" no LCD 16x2 I2C, fecha a cancela (servo) quando lota e dá 3 bipes quando a vaga PCD (vaga 3) é ocupada.

| Arquivo | O que é |
|---|---|
| `main.py` | Programa da Pico (hardware), com driver do LCD embutido |
| `logica.py` | Regras sem hardware (ocupação, cancela, display, alerta PCD, status) |
| `diagram.json` | Circuito para o Wokwi, com o mapa de pinos de 10/11/2026 |
| `tests/` | Testes da `logica.py` no Python do computador |

**Na Central (Fase 4):** a cada mudança a Pico imprime na Serial uma linha `STATUS {"vagas":[1,0,1],"livres":2,"pcd_livre":true,"cancela":"aberta"}`. Uma ponte lê essa linha e manda para a rota `/vagas` da API.

## Mapa de pinos

| Componente | Pinos |
|---|---|
| HC-SR04 vagas 1, 2 e 3 (PCD) | TRIG/ECHO em GP2/GP3, GP6/GP7, GP8/GP9 |
| LCD 16x2 I2C (0x27) | SDA GP4, SCL GP5 |
| LEDs verde/vermelho | GP10/GP11, GP12/GP13, GP14/GP15 (resistor de 220 Ω) |
| Servo (cancela) | GP16 |
| Buzzer | GP17 |

## Como rodar

- **No Wokwi:** crie um projeto "Raspberry Pi Pico (MicroPython)", cole o `diagram.json`, o `main.py` e adicione o arquivo `logica.py`. Clique num sensor para mudar a distância.
- **Testes no computador:** `cd iot && python -m pytest tests -q`

> O código original foi feito pela dupla no Wokwi. Esta versão foi regenerada a partir do mapa de pinos e das funções documentadas, separando a lógica em `logica.py` para poder testar. O `diagram.json` foi gerado por script: confira as ligações na primeira vez que abrir no Wokwi.
