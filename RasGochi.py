from openai import OpenAI
from dotenv import load_dotenv
from pydantic import BaseModel
import RPi.GPIO as GPIO
import time
import os
import threading


#OLED
import board
import busio
import digitalio
from PIL import Image, ImageDraw, ImageFont
import adafruit_ssd1306

#---설정 영역---------------------------------------
load_dotenv() #for API KEY
client = OpenAI()

#GPIO 핀 정의

# OLED 초기화(128x64)
i2c = board.I2C()
oled_reset = digitalio.DigitalInOut(board.D4)
oled = adafruit_ssd1306.SSD1306_I2C(128, 64, i2c, addr=0x3C, reset=oled_reset)
font = ImageFont.truetype('/usr/share/fonts/truetype/unifont/unifont_sample.ttf', 16)

# 감정별 사운드 매핑
Frq = [262, 294, 330, 349, 392, 440, 493, 523] # 4옥타브 도~시, 5옥타브 도 주파수
meow_speed = 1 #음과 음 사이 속도

SOUNDS = {
    "기쁨":    [330, 392, 523, 659],
    "행복":    [294, 349, 440, 554],
    "슬픔":    [330, 294, 262, 220],
    "화남":    [523, 440, 523, 440, 523],
    "놀람":    [784, 523],
    "혐오":    [262, 247, 233, 247],
    "공포":    [440, 438, 435, 433, 430],
    "평온":    [392],
    "사랑":    [349, 440, 523, 440],
    "실망":    [440, 392, 349, 330],
    "흥분":    [262, 330, 392, 523, 659],
    "지루함":  [262, 262, 262],
    "피곤":    [330, 262, 196],
    "당황":    [294, 523, 440],
    "자신감":  [392, 523, 659, 784],
}



#---하드웨어 초기화----------------------------------
BUZZER_PIN = 18

GPIO.setwarnings(False)
GPIO.setmode(GPIO.BCM)
GPIO.setup(BUZZER_PIN, GPIO.OUT)

meow_sound = GPIO.PWM(BUZZER_PIN, Frq[0])
meow_sound.start(0)

#---OpenAI 호출 -------------------------------------
class ResponseYourPet(BaseModel):
    expression: str
    emotion: str

#GENERATE GPT 쿼리
def query_gpt(user_prompt: str) -> dict:
    """
     GPT에 system/user 프롬프트를 보내고, JSON({expression, emotion})을 파싱하여 변환
    """
    system_prompt = (
        "instruction: 너는 귀여운 이모티콘 고양이야. 표정은 풍부하고 다채롭게 표현해줘. 웬만하면 같은 표정이 안나오게 말이야. 대신 반드시 고양이 모양의 이모티콘이어야하고 format의 감정 표현에서 벗어나는 감정은 절대 안돼."
        "format: {\"expression\":\"(일본어없는 일본식 고양이 이모티콘)\", \"emotion\":\"기쁨|행복|슬픔|화남|놀람|혐오|공포|평온|사랑|실망|흥분|지루함|피곤|당황|자신감\"}"
    )
    
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user",   "content": user_prompt}
    ]
    res = client.responses.parse(
        model="gpt-4o-2024-08-06",
        input=messages,
        temperature=0.9,
        text_format=ResponseYourPet,
    )
    res_jsn = res.output_parsed
    try:
        return res_jsn
    except ValueError:
        print("JSON 파싱 실패:", res_jsn)
        return {"expression": "?ㅅ? ERROR", "emotion": "에러"}

#---OLED 표시 함수---------------------------------------------
def show_oled(expression: str):
    oled.fill(0)
    img = Image.new("1", (oled.width, oled.height))
    draw = ImageDraw.Draw(img)
   
    #중앙에 이모티콘 그리기
    bbox = draw.textbbox((0, 0), expression, font=font)
    w = bbox[2] - bbox[0]
    h = bbox[3] - bbox[1]
    draw.text(((128-w)//2, (64-h)//2), expression, font=font, fill=255)
    oled.image(img)
    oled.show()

#---고양이 액션 함수-------------------------------------------
def react_emotion(emotion: str):
   
    #펫 울음 소리
    print(emotion)
   
    meow = SOUNDS[emotion]
   
    print(meow)
    for m in meow:
        meow_sound.ChangeFrequency(m)
        time.sleep(0.05)
        meow_sound.ChangeDutyCycle(50)          
        time.sleep(0.35)
        meow_sound.ChangeDutyCycle(0)
   
#---라즈고치 시작 애니메이션----------------------------------------
sleep_frames = ["(=^-ω-^=) z", "(=^-ω-^=) Z", "(=^-ω-^=) zz", "(=^-ω-^=) Z"]
sleep_event = threading.Event()

def animate_sleep():
    while not sleep_event.is_set():
        for frame in sleep_frames:
            if sleep_event.is_set():
                return
            show_oled(frame)
            time.sleep(0.5)
def sleeping_cat():
    t = threading.Thread(target=animate_sleep, daemon=True)
    t.start()
    user_text = input(">>>You: ")
    sleep_event.set()
    t.join()
    return user_text

#---라즈고치 5초동안 답 없으면 지루한 표정 애니메이션------------------------------
blink_frames = ["(=^･ω･^=)",  "(=^･ωｰ^=)",  "(=^･ω･^=)",  "(=^ｰωｰ^=)",  "(=^･ω･^=)", "(=^ｰωｰ^=)"]

idle_event = threading.Event()
 
def animate_idle(threshold=5):
    # 대기 시간 측정
    start = time.time()
    # threshold 초 동안 대기
    while not idle_event.is_set() and time.time() - start < threshold:
        time.sleep(0.1)

    if idle_event.is_set():
        return

    # 졸린 듯 깜빡깜빡
    for frame in blink_frames:
        if idle_event.is_set():
            return
        show_oled(frame)
        time.sleep(1)

    # 그다음 본격적으로 잠자는 애니메이션
    while not idle_event.is_set():
        for frame in sleep_frames:
            if idle_event.is_set():
                return
            show_oled(frame)
            time.sleep(0.5)    

#---사용자 입력 함수----------------------------------------------
def get_user_input() -> str:
    #필요시 마이크로 입력 받을 수도 있음.
    idle_event.clear()
    t = threading.Thread(target=animate_idle, daemon=True)
    t.start()
    user_text = input(">>>You: ")
    idle_event.set()
    t.join()
    return user_text

#---프로그램 종료 함수--------------------------------------------
def turn_off_sequence():
    isTurnOff = input("정말 라즈고치를 끄시겠습니까?\nY/N: ")
   
    if(isTurnOff == 'Y'):
        raise Exception('라즈고치 종료')
    else:
        return

#---프로그램 종료 확인 함수-----------------------------------------
exit_frames = [ "(=^･o･^=)!", "(=°□°=)", "(=ﾟДﾟ=)", "(=๑°口°๑=)", "(=°ロ°=)"]

def confirm_exit():
    for f in exit_frames:
        show_oled(f)
        time.sleep(0.5)
   
    answer = input("정말 끌까요? (y/n): ").strip().lower()
    return answer == 'y'


def main():
    #라즈고치 시작 애니메이션 - 잠든 고양이
    user_text = sleeping_cat()
   
    #라즈고치 시작 
    while True:
        try:
            if user_text:
                data = query_gpt(user_text)
                print(data.expression)
                show_oled(data.expression)
                react_emotion(data.emotion)
            user_text = get_user_input().strip()
        except KeyboardInterrupt:
            idle_event.set()
            if confirm_exit():
                break
            else:
                idle_event.clear()
                continue
   
    #종료 직전 작별인사
    print("종료 중...")
    show_oled("(=TㅅT=)")  # 마지막 슬픈 작별 인사
    react_emotion("슬픔")
    time.sleep(1)
   
    # 종료 직전 cleanup
    meow_sound.stop()
    GPIO.cleanup()
    oled.poweroff()

if __name__ == "__main__":  
    main()