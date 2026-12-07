# Reason 14 Dub Techno Controller

Живой 6-канальный MIDI-контроллер, генератор даб-техно и MIDI CC Sound Designer для **Reason 14 Free**.

## Быстрый старт

1. Убедись, что запущен **loopMIDI** с портом **`ReasonBridge`**.
2. Открой **Reason 14 Free** (настройки один раз):
   - `Settings → Other Controls` → **External Control Bus A** = `ReasonBridge`.
   - `Settings → MIDI` → снять галочку `Enabled` у `ReasonBridge` в `Easy MIDI Inputs`.
   - `Settings → Sync` → `Sync Output Port` = `None`.
3. В окне **Rack (`F6`)** в самом верху на модуле **Hardware Interface → `ADV. MIDI DEVICE`** (`Bus A`):
   - **Ch 1** → **Kong Drum Designer** *(909 / Techno кит)*
   - **Ch 2** → **Monotone Bass Synthesizer** *(Sub / Deep Bass)*
   - **Ch 3** → **Europa #1** *(даб-аккорды: Poly Synth / Analog Saw)*
   - **Ch 4** → **Europa #2** *(пэд: Dark / Tape / Ambient Pad)*
   - **Ch 5** → **Send FX → Warm Echo (The Echo): In**
   - **Ch 6** → **Send FX → ALL 1st Plate (RV7000): In**
4. В микшере (**`F5`**) приоткрой **FX Send 1 (RV7000)** и **FX Send 2 (THE ECHO)** на каналах Europa #1 и Europa #2 (~30–50%).
5. Запусти пульт двойным кликом по **`start_controller.bat`** (откроется http://127.0.0.1:8765).

## Структура проекта

- `start_controller.bat` — запуск контроллера и веб-пульта в один клик
- `server.py` — веб-пульт (`http://127.0.0.1:8765`) и HTTP JSON API
- `dub_engine.py` — даб-техно секвенсор, сцены (`intro` / `deep_groove` / `dub_breakdown` / `peak` / `outro`), `Auto-Arrange` и экспорт `.mid`
- `sound_presets.py` — банк MIDI CC пресетов для `Monotone`, `Europa` и `The Echo`
- `exports/dub_techno_reason14.mid` — готовая 128-тактовая аранжировка для импорта в секвенсор Reason (`File → Import MIDI File...`)
