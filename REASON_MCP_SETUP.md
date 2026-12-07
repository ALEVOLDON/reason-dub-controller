# Инструкция по подключению Reason 14 Free к Antigravity через MCP (`reason-mcp`)

## Что уже установлено автоматически
- MCP-сервер установлен в `C:\Users\alevo\.gemini\antigravity\scratch\reason-mcp` (в изолированном `.venv`, лишние скрипты `scripts/` удалены).
- Remote-кодек и карты (`Claude MCP` и `Claude MCP Mixer`) скопированы в `%APPDATA%\Propellerhead Software\Remote`.
- Сервер `reason` прописан в `C:\Users\alevo\.gemini\config\mcp_config.json`.

---

## Шаг 1. Создай 4 порта в `loopMIDI`
Открой **loopMIDI** и добавь 4 виртуальных MIDI-порта с **точными** именами (регистр и пробелы важны):

1. `Claude to Reason`
2. `Reason to Claude`
3. `Claude to Reason Mixer`
4. `Reason to Claude Mixer`

*(Порт `ReasonBridge` от нашего веб-пульта можно оставить — они друг другу не мешают).*

---

## Шаг 2. Перезапусти Reason 14 Free
Полностью закрой и снова открой **Reason 14 Free**, затем открой свой проект **`DubTechno_Reason14.reasonfree`**.
> Reason сканирует новые Remote-кодеки и новые MIDI-порты только при запуске.

---

## Шаг 3. Добавь 2 контроллера в Reason 14 (делается один раз)
Открой **`Edit → Settings → MIDI → Remote keyboards and control surfaces`** и нажми **`Add manually`**:

1. **Первый контроллер (транспорт + текущий инструмент):**
   - **Manufacturer:** `Claude`
   - **Model:** `MCP`
   - **MIDI Input:** `Claude to Reason`
   - **MIDI Output:** `Reason to Claude`
   - Поставь галочку **Master Keyboard** (если хочешь, чтобы агент мог играть и записывать ноты).

2. **Второй контроллер (главный SSL-микшер):**
   - **Manufacturer:** `Claude`
   - **Model:** `MCP Mixer`
   - **MIDI Input:** `Claude to Reason Mixer`
   - **MIDI Output:** `Reason to Claude Mixer`

3. **Убери петли в `Easy MIDI Inputs`** (ниже в этом же окне `Settings → MIDI`):
   - Сними галочки `Enabled` с **`Reason to Claude`** и **`Reason to Claude Mixer`** (это обратные выходы самого Reason).

---

## Шаг 4. Привяжи `Claude MCP Mixer` к Master Section
1. В верхнем меню Reason открой **`Options → Surface Locking…`**.
2. Выбери **`Claude MCP Mixer`** и залочь его на **`Master Section`**.
3. Нажми **`Ctrl + S`**, чтобы сохранить эту привязку внутри **`DubTechno_Reason14.reasonfree`**.

---

## Шаг 5. Обнови MCP-серверы в Antigravity
1. В Antigravity открой меню **`... → MCP Servers`** и нажми **`Refresh`** *(чтобы подхватился новый сервер `reason`)*.
2. Напиши в чат: **«Проверяй связь с Reason»** — агент вызовет `reason_status` и увидит твой проект, дорожки, микшер и параметры инструментов.

---

## Как удалить / откатить (если когда-нибудь не понадобится)
1. В Reason удали оба контроллера `Claude` в `Settings → MIDI`.
2. Удали две папки в `%APPDATA%\Propellerhead Software\Remote`:
   - `Codecs\Lua Codecs\Claude`
   - `Maps\Claude`
3. Удали блок `"reason"` из `C:\Users\alevo\.gemini\config\mcp_config.json` и папку `C:\Users\alevo\.gemini\antigravity\scratch\reason-mcp`.
