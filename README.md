# 🐱 RasGochi (라즈고치)

라즈베리파이로 만든 **GPT 기반 감정 반응 다마고치 고양이**입니다.
사용자가 말을 걸면 GPT가 고양이 이모티콘 표정과 감정을 생성하고, OLED에 표정을 띄우며 부저로 감정에 맞는 울음소리를 냅니다.

<p align="center"><img src="docs/demo.png" alt="RasGochi 시연" width="66%"></p>

```
>>>You: 오늘 시험 잘 봤어!
(=^▽^=)
기쁨
```

## 주요 기능

- **GPT 표정 생성**: OpenAI Structured Output으로 `{expression, emotion}`을 받아 응답 형식을 보장
- **OLED 표정 출력**: 128×64 SSD1306에 이모티콘을 중앙 정렬로 표시
- **감정별 사운드**: 15가지 감정(기쁨, 슬픔, 화남, 놀람 등)마다 다른 멜로디를 PWM 부저로 재생
- **대기 애니메이션**: 시작 시 잠든 고양이, 5초간 입력이 없으면 졸린 눈 깜빡임 → 잠들기
- **종료 연출**: `Ctrl+C` 시 놀란 표정 후 종료 확인, 종료 시 작별 인사

> 📖 핵심 코드 설명은 [docs/CODE.md](docs/CODE.md)를 참고하세요.

## 하드웨어

| 부품 | 연결 |
|---|---|
| Raspberry Pi (I2C 활성화) | - |
| SSD1306 OLED 128×64 (I2C, 주소 `0x3C`) | SDA → GPIO2 (3번 핀), SCL → GPIO3 (5번 핀), VCC → 3.3V, GND → GND |
| 패시브 부저 | + → GPIO18 (12번 핀), − → GND |

## 설치

```bash
# 1. I2C 활성화 (Interface Options → I2C → Enable) 후 재부팅
sudo raspi-config

# 2. 시스템 패키지
sudo apt install -y i2c-tools fonts-unifont python3-venv
i2cdetect -y 1   # 3c가 보이면 OLED 연결 OK

# 3. 파이썬 패키지
git clone https://github.com/<your-id>/RasGochi.git
cd RasGochi
python3 -m venv --system-site-packages venv
source venv/bin/activate
pip install -r requirements.txt
```

> Raspberry Pi 5는 `RPi.GPIO` 대신 `pip install rpi-lgpio`를 사용하세요.

## 설정

프로젝트 폴더에 `.env` 파일을 만들고 OpenAI API 키를 넣습니다.

```
OPENAI_API_KEY=sk-...
```

## 실행

```bash
python RasGochi.py
```

- `>>>You:` 프롬프트에 말을 입력하면 고양이가 반응합니다.
- `Ctrl+C` → `y` 입력 시 종료됩니다.

## 기술 스택

Python · OpenAI API (gpt-4o) · Pydantic · Adafruit CircuitPython SSD1306 · Pillow · RPi.GPIO
