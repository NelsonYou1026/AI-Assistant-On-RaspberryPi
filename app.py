#!/usr/bin/env python3
"""
離線智慧家居 AI 助手（終端機版）
- 使用 Ollama + Qwen2.5:1.5b（支援 function calling）
- 模擬 GPIO 控制（無硬體）
- 支援一句話多指令
"""

import requests
import json
import sys

# ======================
# 模擬 GPIO（無硬體也能運行）
# ======================
try:
    import RPi.GPIO as GPIO
    REAL_GPIO = True
except ImportError:
    REAL_GPIO = False

    class MockGPIO:
        BCM = "BCM"
        OUT = "OUT"
        HIGH = 1
        LOW = 0
        
        def __init__(self):
            self.pin_states = {}
            self.setup_pins = set()
        
        def setmode(self, mode):
            pass
        
        def setup(self, pin, direction):
            self.setup_pins.add(pin)
            self.pin_states[pin] = self.LOW
        
        def output(self, pin, value):
            if pin not in self.setup_pins:
                return
            self.pin_states[pin] = value
            state_str = "HIGH (開)" if value == self.HIGH else "LOW (關)"
            print(f"[GPIO] 設定 Pin {pin} → {state_str}")
        
        def cleanup(self):
            pass

    GPIO = MockGPIO()

# ======================
# 裝置設定
# ======================
DEVICE_PINS = {
    "客廳燈": 18,
    "臥室燈": 19,
    "廚房燈": 20,
    "風扇": 21,
}

devices = {device: False for device in DEVICE_PINS}

# 初始化 GPIO
GPIO.setmode(GPIO.BCM)
for pin in DEVICE_PINS.values():
    GPIO.setup(pin, GPIO.OUT)
    GPIO.output(pin, GPIO.LOW)

# ======================
# 工具定義（給 LLM 用）
# ======================
tools = [
    {
        "type": "function",
        "function": {
            "name": "turn_on_light",
            "description": "打開指定房間的燈",
            "parameters": {
                "type": "object",
                "properties": {
                    "room": {"type": "string", "enum": ["客廳", "臥室", "廚房"]}
                },
                "required": ["room"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "turn_off_light",
            "description": "關閉指定房間的燈",
            "parameters": {
                "type": "object",
                "properties": {
                    "room": {"type": "string", "enum": ["客廳", "臥室", "廚房"]}
                },
                "required": ["room"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "toggle_fan",
            "description": "切換風扇開關",
            "parameters": {"type": "object", "properties": {}}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_device_status",
            "description": "查詢所有裝置狀態",
            "parameters": {"type": "object", "properties": {}}
        }
    }
]

# ======================
# 執行函數
# ======================
def execute_function(func_name, arguments=None):
    arguments = arguments or {}
    if func_name == "turn_on_light":
        room = arguments.get("room", "客廳")
        dev = f"{room}燈"
        if dev in devices:
            devices[dev] = True
            GPIO.output(DEVICE_PINS[dev], GPIO.HIGH)
            return f"已打開{room}的燈（GPIO {DEVICE_PINS[dev]} → HIGH）"
        return f"不支援 {room} 的燈"

    elif func_name == "turn_off_light":
        room = arguments.get("room", "客廳")
        dev = f"{room}燈"
        if dev in devices:
            devices[dev] = False
            GPIO.output(DEVICE_PINS[dev], GPIO.LOW)
            return f" 已關閉{room}的燈（GPIO {DEVICE_PINS[dev]} → LOW）"
        return f"不支援 {room} 的燈"

    elif func_name == "toggle_fan":
        devices["風扇"] = not devices["風扇"]
        val = GPIO.HIGH if devices["風扇"] else GPIO.LOW
        GPIO.output(DEVICE_PINS["風扇"], val)
        state = "開啟" if devices["風扇"] else "關閉"
        return f"風扇已{state}（GPIO {DEVICE_PINS['風扇']} → {'HIGH' if val else 'LOW'}）"

    elif func_name == "get_device_status":
        lines = []
        for dev, is_on in devices.items():
            pin = DEVICE_PINS[dev]
            gpio_val = "HIGH" if is_on else "LOW"
            lines.append(f"{dev}: {'開' if is_on else '關'} (GPIO {pin}={gpio_val})")
        return "裝置狀態：\n" + "；\n".join(lines)

    return f"未知指令：{func_name}"

# ======================
# 呼叫 Ollama
# ======================
def get_function_calls(user_message):
    payload = {
        "model": "qwen2.5:1.5b",  # 可改為 "qwen2.5:1b" 若記憶體不足
        "messages": [{"role": "user", "content": user_message}],
        "tools": tools,
        "stream": False
    }
    try:
        resp = requests.post("http://localhost:11434/api/chat", json=payload, timeout=60)
        if resp.status_code == 200:
            data = resp.json()
            return data.get("message", {}).get("tool_calls", [])
        else:
            return [{"error": f"Ollama 錯誤: {resp.status_code}"}]
    except Exception as e:
        return [{"error": f"呼叫失敗: {str(e)}"}]

# ======================
# 主迴圈
# ======================
def main():
    print("智慧家居 AI（終端版）已啟動。輸入 'quit' 或 'exit' 退出。")
    print("範例指令：「打開客廳燈」、「關風扇並查詢狀態」\n")

    try:
        while True:
            try:
                user_input = input("> ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\n再見！")
                break

            if user_input.lower() in ["quit", "exit", "q"]:
                print("再見！")
                break

            if not user_input:
                continue

            # 呼叫 LLM 解析指令
            tool_calls = get_function_calls(user_input)

            # 處理錯誤
            if "error" in str(tool_calls):
                print(tool_calls[0].get("error", "未知錯誤"))
                continue

            # 執行所有 function calls
            results = []
            for call in tool_calls:
                fn = call.get("function", {})
                name = fn.get("name")
                try:
                    args = json.loads(fn.get("arguments", "{}"))
                except:
                    args = {}
                res = execute_function(name, args)
                results.append(res)

            # 輸出結果
            if results:
                print("；\n".join(results) + "\n")
            else:
                print(" 無法理解指令，請試著說「打開客廳燈」或「查詢狀態」。\n")

    finally:
        GPIO.cleanup()

if __name__ == "__main__":
    main()