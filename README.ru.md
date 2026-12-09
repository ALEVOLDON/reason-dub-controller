# Reason 14 Dub Techno Controller

Живой 8-канальный MIDI-секвенсор, веб-пульт и генератор даб-техно аранжировок для **Reason 14 Free** (Windows + `loopMIDI`).

![Reason 14 Dub Techno Controller](docs/assets/console-preview.png)

### Сайт-презентация и видео
- **Интерактивный сайт-презентация (студийный арт Nano Banana 3, анимации GSAP 3, RU/EN, HD-видео и субтитры):** https://alevoldon.github.io/reason-dub-controller/
- **Прямой файл MP4 / субтитры:** [presentation/reason_dub_controller_promo.mp4](presentation/reason_dub_controller_promo.mp4) · [субтитры `.srt`](presentation/reason_dub_controller_promo.ru.srt)

В комплект входят:
- **Живой даб-техно движок (`dub_engine.py`)** — 6 музыкальных партий + 2 канала FX-автоматизации, 5 сцен (`intro`, `deep_groove`, `dub_breakdown`, `peak`, `outro`), режим **`AUTO PERFORM`** (128-тактовая хореография сцен, пресетов и `DUB THROW!`), кнопка **`KNOB FX (CC)`** (переключение в чистый режим нот) и экспорт в `.mid`.
- **Локальный веб-пульт + JSON API (`server.py`)** — управление в браузере (`http://127.0.0.1:8765`) и по HTTP API.
- **Фирменный даб-техно саунд-банк (`patches/`)** — 6 настроенных патчей для `Kong`, `Monotone` и `Europa`.
- **Готовый шаблон проекта** — `DubTechno_Reason14_Master.reasonfree`.

---

## Установка и быстрый старт

### 1. Виртуальный MIDI-порт
Установи [loopMIDI](https://www.tobias-erichsen.de/software/loopmidi.html) и создай виртуальный порт с именем **`ReasonBridge`**.

### 2. Python-зависимости
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 3. Настройка Reason 14 Free (один раз)
1. `Edit → Settings → Other Controls` → **External Control Bus A** = `ReasonBridge`.
2. `Edit → Settings → MIDI` → снять галочку `Enabled` у `ReasonBridge` в **Easy MIDI Inputs**.
3. `Edit → Settings → Sync` → `Sync Output Port` = `None`.
4. Открой готовый шаблон **`DubTechno_Reason14_Master.reasonfree`** (либо собери свой рэк с раскладкой ниже).

### 4. Раскладка 8 каналов (`Hardware Interface → ADV. MIDI DEVICE`, Bus A)
| Bus A Channel | Инструмент / Эффект | Патч из `patches/` | Роль |
|---|---|---|---|
| **Ch 1** | Kong Drum Designer | `Dub_909_Kit.kong` | 909-ударные и перкуссия |
| **Ch 2** | Monotone Bass Synthesizer | `Dub_Sub_Bass.repatch` | Глубокий моно суб-бас |
| **Ch 3** | Europa #1 | `Dub_Chord_Stab.repatch` | Аналоговые даб-аккорды (`Ladder LP 24dB`) |
| **Ch 4** | Europa #2 | `Dub_Deep_Pad.repatch` | Тёплый аналоговый пэд |
| **Ch 5** | Send FX → The Echo | `Warm Echo` | Ленточный даб-дилей (`DUB THROW!`) |
| **Ch 6** | Send FX → RV7000 MkII | `Hall` / `Plate` | Даб-реверберация |
| **Ch 7** | Europa #3 | `Detroit_Arp_Pluck.repatch` | Полиритмичный детройт-арп/плак |
| **Ch 8** | Europa #4 | `Dub_Atmo_FX.repatch` | Атмосферная фоновая текстура и свипы |

### 5. Запуск пульта
Запусти **`start_controller.bat`** (или `.\.venv\Scripts\python.exe server.py`) и открой **http://127.0.0.1:8765**.
- Выбери порт `ReasonBridge`, нажми **PLAY**.
- Включи **`AUTO PERFORM`** для автоматического развития 128-тактового трека, либо отключи **`KNOB FX (CC)`**, если хочешь передавать только чистые MIDI-ноты без изменения ручек твоих патчей.

---

## Структура репозитория
- `start_controller.bat` — запуск пульта в один клик (Windows)
- `server.py` — локальный веб-пульт (`http://127.0.0.1:8765`) и HTTP JSON API
- `dub_engine.py` — 8-канальный секвенсор, сцены, `AUTO PERFORM` и экспорт `.mid`
- `sound_presets.py` — MIDI CC пресеты Sound Designer для `Monotone`, `Europa` и `The Echo`
- `patches/` — нативные патчи Reason 14 (`.kong`, `.repatch`)
- `tracks/Deep_Detroit_Signals_122bpm.mid` — полноценная 160-тактовая (~5:08) 6-дорожечная даб-техно аранжировка (`tracks/generate_full_arrangement.py`)
- `exports/dub_techno_reason14.mid` — готовый 128-тактовый мультитрековый MIDI-файл
- `DubTechno_Reason14_Master.reasonfree` — готовый шаблон проекта Reason 14 Free
- `docs/` — сайт-презентация для GitHub Pages со студийным артом Nano Banana 3, анимациями GSAP 3 + ScrollTrigger и двуязычным плеером RU/EN
- `REASON_MCP_SETUP.md` — гайд по подключению двустороннего MCP-управления (`reason-mcp`)
