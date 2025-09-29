# 離線智慧家居 AI 助手

一個使用 Ollama + Qwen2.5 模型的離線智慧家居控制系統，支援中文語音指令和 GPIO 控制（可在無硬體環境下模擬運行）。

## 功能特色

- **離線 AI**：使用 Ollama + Qwen2.5:1.5b 模型，支援 function calling
- **智慧家居控制**：控制燈光、風扇等裝置
- **一句話多指令**：支援複合指令如「打開客廳燈並關閉風扇」
- **GPIO 支援**：支援樹莓派 GPIO 控制，無硬體時自動模擬
- **中文介面**：完全中文化的使用者介面

## 支援的裝置

- 客廳燈（GPIO 18）
- 臥室燈（GPIO 19）
- 廚房燈（GPIO 20）
- 風扇（GPIO 21）

## 系統需求

### 軟體需求
- Python 3.11+
- Ollama（需要安裝並運行）
- Qwen2.5:1.5b 模型

### 硬體需求
- **樹莓派**：推薦 Raspberry Pi 4B（8GB+ RAM）
- **記憶體**：至少 2GB 可用 RAM（1.5b 模型）或
- **存儲**：至少 8GB 可用空間

## 安裝步驟

### 1. 安裝 Python 依賴

```bash
# clone專案（如果從 git）
git clone 
cd ai-rasp

# 安裝依賴
pip install -r requirements.txt
```

### 2. 安裝和設定 Ollama

```bash
# 安裝 Ollama
curl -fsSL https://ollama.ai/install.sh | sh

# 下載並運行模型（選擇其一）
ollama run qwen2.5:1.5b  # 推薦版本
# 或
ollama run qwen2.5:1b    # 低記憶體版本

# 確認 Ollama 服務運行
curl http://localhost:11434/api/tags
```

### 3. 運行程式

```bash
python3 app.py
```

## 使用方法

### 基本指令範例

```
> 打開客廳燈
已打開客廳的燈（GPIO 18 → HIGH）

> 關閉所有燈
已關閉客廳的燈（GPIO 18 → LOW）；
已關閉臥室的燈（GPIO 19 → LOW）；
已關閉廚房的燈（GPIO 20 → LOW）

> 開風扇
風扇已開啟（GPIO 21 → HIGH）

> 查詢狀態
裝置狀態：
客廳燈: 關 (GPIO 18=LOW)；
臥室燈: 關 (GPIO 19=LOW)；
廚房燈: 關 (GPIO 20=LOW)；
風扇: 開 (GPIO 21=HIGH)
```

### 複合指令

```
> 打開客廳燈並關閉風扇
已打開客廳的燈（GPIO 18 → HIGH）；
風扇已關閉（GPIO 21 → LOW）

> 關掉所有燈然後查詢狀態
（會依序執行多個動作）
```

### 退出程式

```
> quit
再見！

# 或使用
> exit
> q
# 或按 Ctrl+C
```

## 程式架構

### 主要元件

1. **GPIO 控制層**
   - 真實硬體：使用 `RPi.GPIO` 
   - 模擬環境：使用 `MockGPIO` 類別

2. **AI 處理層**
   - 透過 HTTP API 呼叫 Ollama
   - Function calling 解析使用者指令

3. **裝置控制層**
   - 執行具體的裝置操作
   - 管理裝置狀態

### 支援的函數

- `turn_on_light(room)`: 開啟指定房間燈光
- `turn_off_light(room)`: 關閉指定房間燈光  
- `toggle_fan()`: 切換風扇開關
- `get_device_status()`: 查詢所有裝置狀態

## 疑難排解

### 常見問題

1. **Ollama 連線失敗**
   ```bash
   # 檢查 Ollama 是否運行
   curl http://localhost:11434/api/tags
   
   # 重新啟動 Ollama
   ollama serve
   ```

2. **記憶體不足**
   ```python
   # 在 app.py 中修改模型為較小版本
   "model": "qwen2.5:0.5b"  
   ```

3. **GPIO 權限問題（樹莓派）**
   ```bash
   # 以管理員權限執行
   sudo python3 app.py
   ```

### 除錯模式

程式會自動顯示 GPIO 操作的詳細資訊：
```
[GPIO] 設定 Pin 18 → HIGH (開)
```

## 自訂修改

### 新增裝置

1. 在 `DEVICE_PINS` 字典中新增裝置：
   ```python
   DEVICE_PINS = {
       "客廳燈": 18,
       "臥室燈": 19,
       "廚房燈": 20,
       "風扇": 21,
       "冷氣": 22,  # 新增裝置
   }
   ```

2. 在 `tools` 陣列中新增對應的函數定義

3. 在 `execute_function` 中實作控制邏輯

### 修改 GPIO 腳位

直接修改 `DEVICE_PINS` 字典中的數值即可。
