
## `AGENTS.md`

This is the file Codex should read first in the repo root. Codex supports project-specific instructions through `AGENTS.md`, and the CLI can scaffold one with `/init`. :contentReference[oaicite:1]{index=1}

```markdown
# AGENTS.md

## Mission
Build a complete Python desktop application that emulates and visualizes the IAS computer.

Read `project.md` first.
Use the images in `Context/` as implementation guidance.

## Product Rules
- The project must be modular and class-based.
- Separate emulator core from GUI code.
- Prefer PySide6. Use customtkinter only if PySide6 is unavailable.
- Keep instruction metadata centralized in one module.
- Do not hardcode fake traces or fake register transitions.
- All GUI state must be driven by real emulator state.

## Architecture Rules
- Keep core logic under `app/core/`
- Keep GUI widgets under `app/gui/`
- Keep validation and formatting helpers under `app/utils/`
- Avoid oversized files.
- Prefer dataclasses and type hints.

## Emulator Rules
- Implement IAS 40-bit memory words.
- Support left and right 20-bit instructions.
- Implement registers: AC, MQ, MBR, MAR, IR, IBR, PC.
- Implement fetch/decode/execute cycle correctly.
- Implement micro-operation expansion dynamically.
- Support step micro-op, step instruction, run, pause, reset.

## UX Rules
- Build a polished modern GUI.
- Include memory, registers, decoder, machine code, micro-ops, I/O, controls, and machine diagram.
- The machine diagram must highlight active components during execution.

## Engineering Rules
Before major edits:
1. inspect existing files
2. propose the file plan
3. implement incrementally
4. keep the app runnable

After each milestone:
- verify imports
- verify architecture consistency
- verify no duplicated opcode logic
- verify GUI actions are connected cleanly

## Done Criteria
The project is done only when:
- the app runs,
- sample programs load,
- stepping works,
- decoding works,
- micro-ops are shown,
- registers update correctly,
- the visual machine diagram reflects execution state.