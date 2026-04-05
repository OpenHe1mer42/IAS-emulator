# IAS Computer Emulator and Visualizer

## Project Overview
Build a complete **IAS Computer Emulator** in **Python** using **object-oriented design**, **modular architecture**, and a **modern GUI**.

This application is both:
1. a working emulator of the IAS (von Neumann) machine, and
2. an educational visualizer that helps the user understand how instructions move through memory, registers, control, and arithmetic units.

The emulator must support:
- IAS memory words and instruction encoding
- register-level execution
- fetch / decode / execute cycle
- left and right half-word instruction handling
- machine code decoding and symbolic rendering
- micro-operation expansion
- main memory, CPU, and I/O visualization
- step-by-step and continuous execution

A folder named `Context/` exists in the project and contains reference images for:
- the IAS structure diagram
- the IAS instruction set
- the micro-operation expansion style

These files are reference material and should guide the architecture, GUI layout, and execution trace design.

---

## Core Goal
Create a desktop Python application where the user can:
- enter IAS instructions into memory,
- enter left and right instructions for a 40-bit memory word,
- view the resulting raw machine code,
- see those instructions decoded symbolically,
- expand each instruction into micro-operations,
- step through execution,
- watch registers update live,
- inspect memory and output,
- and see a visual machine diagram highlighting which part of the IAS computer is active.

---

## IAS Machine Model

### Memory
Implement IAS-style main memory.

Rules:
- memory consists of addressable words
- each word is **40 bits**
- each word may hold:
  - one 40-bit signed data value, or
  - two 20-bit instructions

Instruction layout:
- left instruction = bits `0:19`
- right instruction = bits `20:39`

Each 20-bit instruction contains:
- `8-bit opcode`
- `12-bit address`

Memory features required:
- read a full 40-bit word
- write a full 40-bit word
- write a data word
- read a data word
- extract left instruction
- extract right instruction
- decode either half-word safely
- display memory as raw bits and symbolic form

---

## Registers
Implement these IAS registers:

- `AC` — Accumulator
- `MQ` — Multiplier-Quotient register
- `MBR` — Memory Buffer Register
- `MAR` — Memory Address Register
- `IR` — Instruction Register
- `IBR` — Instruction Buffer Register
- `PC` — Program Counter

Conceptual widths:
- AC: 40 bits
- MQ: 40 bits
- MBR: 40 bits
- MAR: 12 bits
- IR: 8 bits
- IBR: 20 bits
- PC: 12 bits

The GUI must display each register in:
- binary
- hexadecimal
- decimal
- signed decimal where appropriate

---

## CPU Execution Behavior
Implement the true IAS execution model.

The CPU must support:
- fetch cycle
- decode cycle
- execute cycle
- correct handling of left and right instructions within a memory word
- correct use of `IBR` to store the right instruction while the left instruction executes

Expected flow:
1. fetch the memory word at `PC` into `MBR`
2. move right instruction into `IBR`
3. move left opcode into `IR`
4. move left address into `MAR`
5. execute the left instruction
6. load the right instruction from `IBR` into `IR` and `MAR`
7. execute the right instruction
8. continue with the next word unless a jump changes control flow

Execution must support:
- stepping by micro-operation
- stepping by instruction
- continuous run
- pause / stop / reset

---

## Instruction Set
Implement the IAS instruction set from the reference image.

### Data Transfer
- `LOAD MQ`
- `LOAD MQ,M(X)`
- `STOR M(X)`
- `LOAD M(X)`
- `LOAD -M(X)`
- `LOAD |M(X)|`
- `LOAD -|M(X)|`

### Unconditional Branch
- `JUMP M(X,0:19)`
- `JUMP M(X,20:39)`

### Conditional Branch
- `JUMP+ M(X,0:19)`
- `JUMP+ M(X,20:39)`

### Arithmetic
- `ADD M(X)`
- `ADD |M(X)|`
- `SUB M(X)`
- `SUB |M(X)|`
- `MUL M(X)`
- `DIV M(X)`
- `LSH`
- `RSH`

### Address Modify
- `STOR M(X,8:19)`
- `STOR M(X,28:39)`

Use one centralized opcode table.
Do not duplicate opcode definitions across files.

---

## Decoder and Encoder

### Decoder
Build a decoder that can accept:
- a 20-bit instruction, or
- a 40-bit memory word

It must return:
- opcode bits
- mnemonic
- address bits
- address integer
- left instruction decode
- right instruction decode
- symbolic representation
- behavior description

Example:
- binary instruction → `00000001 011111010100`
- decoded output → `LOAD M(500)`

### Encoder
Build an encoder that can:
- take a mnemonic and address
- output a correct 20-bit instruction
- combine left and right instructions into one 40-bit memory word

---

## Micro-Operation Expansion
This is a major requirement.

The emulator must show expanded micro-operations like the reference example.

Example style:
- `MAR <- PC`
- `MBR <- M[MAR]`
- `IBR <- MBR[20:39]`
- `IR <- MBR[0:7]`
- `MAR <- MBR[8:19]`
- `MBR <- M[MAR]`
- `AC <- MBR`

Requirements:
- do not hardcode one static example
- build a true micro-operation system
- each instruction must generate its execution micro-steps dynamically
- fetch micro-operations and execute micro-operations should be distinguishable
- GUI must highlight the current active micro-step

Suggested module:
- `microcode.py`

Suggested concepts:
- `MicroOperation`
- `MicrocodeEngine`
- `get_fetch_micro_ops(...)`
- `get_execute_micro_ops(...)`

---

## GUI Requirements
The GUI must be modern, clean, and educational.

Preferred framework:
- `PySide6` or `PyQt6`

Fallback:
- `customtkinter`

### Main GUI Sections
1. Memory editor / memory table
2. Register panel
3. Raw machine code panel
4. Decoded instruction panel
5. Expanded micro-operations panel
6. I/O panel
7. Execution controls
8. IAS structure / machine diagram panel

### Memory Editor
The user must be able to:
- choose an address
- enter a left instruction
- enter a right instruction
- enter a full raw 40-bit word
- optionally enter data directly

Display for each address:
- address
- raw 40-bit word
- left decode
- right decode
- data interpretation

### Raw Machine Code Panel
Show machine code produced from the entered instructions.

Show both:
- full 40-bit line
- grouped left/right representation

Example:
- `00000001 011111010100 | 00000101 011111010101`

### Decoded Instruction Panel
Show:
- left symbolic instruction
- right symbolic instruction
- opcode meaning
- address field
- instruction description

### Register Panel
Show all register values live as execution proceeds.

### I/O Panel
Include:
- input area or queue
- output text area
- simple simulated I/O support

### Controls
Include:
- Load Program
- Reset
- Step Micro-Op
- Step Instruction
- Run
- Pause
- Stop
- Set Speed
- Clear Output

---

## Visual Machine Diagram
Include a visual IAS machine diagram inspired by the reference image.

It does not have to be an exact copy, but it must visually show:
- Main Memory
- CPU
- Arithmetic-Logic Unit
- Control Unit
- Registers
- Input/Output equipment
- data paths

During execution:
- highlight active registers
- highlight active unit
- highlight data movement paths
- indicate current execution state clearly

Examples:
- `PC -> MAR`
- `M[MAR] -> MBR`
- `MBR -> IR`
- `MBR -> IBR`
- `AC + MBR -> AC`

This diagram is not decorative.
It must reflect real current state.

---

## Arithmetic Rules
Use one consistent signed representation.

Recommended:
- internal signed 40-bit two’s complement helpers

Provide helpers such as:
- `int_to_signed_40bit(...)`
- `signed_40bit_to_int(...)`

Arithmetic behavior:
- `MUL M(X)` → result split between `AC` and `MQ`
- `DIV M(X)` → quotient in `MQ`, remainder in `AC`
- `LSH` and `RSH` operate on `AC`

Handle overflow consistently and document behavior.

---

## Validation and Error Handling
The app must be stable and defensive.

Validate:
- invalid binary strings
- invalid opcode lengths
- invalid address widths
- malformed 40-bit words
- out-of-range memory addresses
- division by zero
- empty instruction halves
- malformed user input

Bad input must never crash the GUI.
Show clean user-facing error messages.

---

## Sample Programs
Include built-in sample programs for demonstration.

At minimum:
1. load + add + store example
2. subtraction example
3. multiplication example
4. jump example
5. conditional branch example

Each sample program should:
- preload memory
- show raw machine code
- show symbolic decode
- support micro-step execution
- update registers and diagram in real time

---

## Suggested Project Structure

```text
app/
  main.py
  gui/
    main_window.py
    memory_view.py
    register_panel.py
    decoder_panel.py
    execution_trace_panel.py
    io_panel.py
    machine_diagram_panel.py
    controls_panel.py
  core/
    ias_machine.py
    cpu.py
    memory.py
    registers.py
    instruction_set.py
    decoder.py
    encoder.py
    microcode.py
    execution_engine.py
    io_device.py
    state_models.py
  utils/
    formatting.py
    validation.py
    constants.py
  assets/
  Context/