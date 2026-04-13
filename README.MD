# IAS Computer Emulator and Visualizer

This project is a desktop IAS computer emulator and educational visualizer inspired by the Princeton / von Neumann model of stored-program computing.

It was built with two main goals:
1. execute IAS programs correctly
2. make each stage of execution visible to the user

Unlike a basic simulator, this system is designed to expose the internal mechanics of the IAS machine. Users can step through execution at the instruction or micro-operation level, inspect registers and memory, and observe how data and control move through the machine in real time.

## Features

- IAS instruction execution
- Micro-operation level stepping
- Register visualization
- Inspectable memory for both code and data
- Execution tracing and machine output
- Separated execution core and GUI design
- Sample programs with real visible memory footprints

This makes the project useful both as a technical emulator and as a learning tool for understanding early computer architecture.