# 🐱 RasGochi 핵심 코드 설명

[← README로 돌아가기](../README.md)

## 1. 메인 로직

![메인 로직](slides/slide3.png)

`main()`은 크게 **시작 → 메인 → 종료** 세 부분으로 나뉩니다.

| 단계 | 하는 일 |
|---|---|
| 시작 | `sleeping_cat()`으로 잠든 고양이 애니메이션을 보여주며 첫 입력을 기다림 |
| 메인 | 입력 → `query_gpt()` → `show_oled()`(표정) + `react_emotion()`(소리) 반복. `Ctrl+C`가 들어오면 `confirm_exit()`로 종료 여부 확인 |
| 종료 | 슬픈 작별 표정 `(=TㅅT=)`와 "슬픔" 멜로디를 출력한 뒤 PWM·GPIO·OLED 정리 |

## 2. 시작과 종료 애니메이션

![시작과 종료](slides/slide4.png)

OpenAI로 애니메이션을 생성하는 것도 가능하지만 퀄리티가 낮아서, 시작과 종료에는 **미리 정해둔 프레임 애니메이션**을 사용합니다.

프로그램은 *애니메이션 재생*과 *사용자 입력 대기*를 동시에 처리해야 하므로 애니메이션을 **쓰레드**로 분리했습니다.

- `sleeping_cat()`: `animate_sleep`을 데몬 쓰레드로 돌리면서 메인 쓰레드는 `input()`에서 대기합니다. 입력이 들어오면 `sleep_event.set()`으로 애니메이션을 멈춥니다.
- `confirm_exit()`: 놀란 표정 프레임(`exit_frames`)을 차례로 보여준 뒤 `y/n`으로 종료 여부를 묻습니다.

## 3. Meow 파싱: GPT 호출과 감정→소리 매핑

![Meow 파싱 1](slides/slide5.png)

사용자가 말을 걸면 그 문장을 OpenAI API로 보냅니다. 이때 **system 프롬프트**에 고양이의 성격과 출력 형식을 정해 줍니다.

최근 OpenAI API는 Pydantic `BaseModel`을 넘기면 그 스키마에 맞는 **구조화된 출력(Structured Output)**을 돌려줍니다.

```python
class ResponseYourPet(BaseModel):
    expression: str   # 고양이 이모티콘
    emotion: str      # 15가지 감정 중 하나

res = client.responses.parse(..., text_format=ResponseYourPet)
```

덕분에 JSON 문자열을 직접 파싱하지 않고도 `expression`, `emotion` 값을 바로 꺼내 쓸 수 있습니다. `emotion`은 `SOUNDS` 딕셔너리의 키로 쓰여 감정별 멜로디(주파수 리스트)에 매핑됩니다.

## 4. Meow 파싱: 표정과 소리 출력

![Meow 파싱 2](slides/slide6.png)

메인 루프에서 GPT 결과를 두 함수로 나눠 넘겨, 사용자의 말에 고양이가 반응하게 합니다.

- **`expression` → `show_oled()`**: `textbbox`로 글자 크기를 잰 다음 128×64 화면 중앙에 이모티콘을 그립니다.
- **`emotion` → `react_emotion()`**: `SOUNDS[emotion]`의 주파수를 하나씩 `ChangeFrequency`로 바꾸고, 듀티비를 50% ↔ 0%로 토글해 부저를 울립니다.

## 5. 잠 많은 고양이: 대기 애니메이션

![잠 많은 고양이](slides/slide7.png)

메인 루프가 입력을 기다리는 동안 `animate_idle()` 쓰레드가 시간을 잽니다.

1. `threshold`(5초) 동안 0.1초 간격으로 `idle_event`를 확인합니다.
2. 그때까지 입력이 없으면 `blink_frames`로 **졸린 듯 눈을 깜빡**입니다.
3. 그래도 입력이 없으면 `sleep_frames`로 **잠드는** 애니메이션을 반복합니다.

입력이 들어오면 `get_user_input()`이 `idle_event.set()`을 호출해, 애니메이션의 어느 단계에서든 바로 빠져나옵니다.
