## Parity Generator and Error Detector (8085 Microprocessor Assembly Language)

## 1. Project Idea & Objectives

### 1.1 Background: Even Parity in Networks & Cybersecurity
When digital data travels across a communication link or is stored in memory, electrical noise, interference, or hardware faults can flip a bit (`0` → `1` or `1` → `0`). **Even Parity** is one of the simplest and most widely taught error-detection mechanisms in computer organization, networking, and cybersecurity:

- For every 8-bit data byte, the transmitter counts the number of `1` bits.
- It appends a **parity bit** so that the **total number of `1` bits** (data byte + parity bit) is always **even**:
  - If the data byte already has an **even** number of `1` bits → Parity bit = `0` (`00H`).
  - If the data byte has an **odd** number of `1` bits → Parity bit = `1` (`01H`).
- At the receiver (or during a memory integrity check), the parity bit is recomputed and compared with the stored parity bit. Any mismatch immediately flags a transmission or storage error.

### 1.2 Project Objectives
This project implements a complete 8085 assembly-language **Parity Generator and Error Detector** with the following goals:

1. **Generator Mode (`GEN`)**: Read an 8-byte data frame from memory (`8200H–8207H`), compute the even-parity bit (`00H` or `01H`) for each byte, and store the resulting 8 parity bits in memory (`8210H–8217H`).
2. **Checker Mode (`CHECK`)**: Recompute the even-parity bit for each byte in `8200H–8207H` and compare it against the stored parity bit in `8210H–8217H`.
3. **Visual Status Reporting (`REPORT`)**: Drive an 8-LED output port (`OUT 01H`) to clearly distinguish between a valid frame (`80H`) and a corrupted frame (5 rapid flashes of all LEDs).
4. **Stretch Goal – Fault Localization**: After flashing the error alert, keep the LEDs steadily displaying the **1-based index (`01H–08H`)** of the first faulty byte detected in the frame.
5. **Dual-Target Verification**: Deliver clean 8085 assembly that runs directly on **GNUSim8085**, compiles into a verified 183-byte hex listing for a **physical 8085 trainer kit**, and passes an automated Python test suite.

### 1.3 Known Limitation of Even Parity
Even parity guarantees detection of **any odd number of bit flips** (1, 3, 5, or 7 bits) within a single byte. However, if an **even number of bits** (such as 2 bits) flip in the same byte, the parity of the `1`-bit count remains unchanged and the error goes **undetected**. (This limitation is explicitly verified in the automated test suite via `test_two_bit_error_is_not_found`.) In modern networks and storage systems, stronger codes such as **CRC (Cyclic Redundancy Check)** or **Hamming/ECC** are used when multi-bit error detection or correction is required.

---

## 2. System Architecture & Memory Map

### 2.1 Memory and I/O Map

| Region | Address Range (Hex) | Address Range (Decimal) | Size | Purpose |
|---|---|---|---|---|
| **Program Code** | `8000H – 80B6H` | `32768 – 32950` | 183 bytes | Assembled 8085 machine instructions (`JMP MAIN` through `DELAY`) |
| **Free Gap** | `80B7H – 81FFH` | `32951 – 33279` | 329 bytes | Unused RAM keeping code safely separated from data |
| **Data Frame** | `8200H – 8207H` | `33280 – 33287` | 8 bytes | Input 8-byte data frame (`Byte 1` at `8200H` … `Byte 8` at `8207H`) |
| **Parity Table** | `8210H – 8217H` | `33296 – 33303` | 8 bytes | Generated even-parity bits (`00H` or `01H`), 1 per data byte |
| **Stack** | `82FFH` downwards | `33535` downwards | ~6 bytes used | Return addresses for `CALL`/`RET` and `PUSH D`/`POP D` |
| **LED Output Port** | I/O Port `01H` | Port `1` | 8-bit port | `OUT 01H` controls 8 LEDs (`D0` = bit 0 … `D7` = bit 7) |

### 2.2 LED Output Encoding (`OUT 01H`)

| LED Pattern (Hex) | Binary (`D7..D0`) | Meaning |
|---|---|---|
| `80H` | `1000 0000` | **Frame OK** — Only `D7` is lit; no parity mismatch found |
| `FFH` / `00H` (×5) | `1111 1111` / `0000 0000` | **Error Alert** — All 8 LEDs flash on and off 5 times |
| `01H – 08H` | `0000 0001` – `0000 1000` | **Stretch Goal** — Steady binary index of the first faulty byte (e.g., `03H` = Byte 3) |

### 2.3 Program Execution Flowchart

```mermaid
flowchart TD
    START(["Start (8000H: JMP MAIN)"]) --> INIT["LXI SP, 82FFH (Initialize Stack)"]
    INIT --> LOAD["CALL LOADDATA (Load 8 test bytes into 8200H-8207H)"]
    LOAD --> GEN["CALL GEN (Compute even parity for 8 bytes -> 8210H-8217H)"]
    GEN --> CHK1["CALL CHECK (Recompute & compare all 8 bytes)"]
    CHK1 --> REP1["CALL REPORT (A = 00H -> OUT 01H = 80H: OK)"]
    REP1 --> DLY["3x CALL DELAY (Hold OK pattern on LEDs)"]
    DLY --> INJ["Inject 1-bit error at 8202H (Byte 3: LDA 8202H, XRI 01H, STA 8202H)"]
    INJ --> CHK2["CALL CHECK (Mismatch at Byte 3 -> returns A = 03H)"]
    CHK2 --> REP2{"REPORT: Is A == 00H?"}
    REP2 -- Yes --> OKLED["OUT 01H = 80H (OK)"]
    REP2 -- No --> FLASH["Flash LEDs 5 times: OUT 01H = FFH, DELAY, OUT 01H = 00H, DELAY"]
    FLASH --> SHOW["OUT 01H = Faulty Byte Number (03H)"]
    OKLED --> HALT(["HLT (Stop at PC = 802AH)"])
    SHOW --> HALT
```

---

## 3. Program Logic & 8085 Instruction Reference

### 3.1 Nested-Loop Design & Fault-Index Formula
- **Outer Loop (`GEN` and `CHECK`)**: Register `B` is initialized to `08H` (8 bytes). Register pair `HL` walks across the data frame (`8200H–8207H`), while `DE` walks across the parity table (`8210H–8217H`). On each iteration, both pointers are incremented (`INX H`, `INX D`) and `B` is decremented (`DCR B`) until `B = 00H`.
- **Inner Loop (`PARITY`)**: Register `C` is initialized to `08H` (8 bits) and `D` to `00H` (running count of `1` bits). Each iteration executes `RRC` to rotate bit 0 into the Carry flag (`C`) and simultaneously back into bit 7. If `Carry = 1` (`JNC PSKIP` not taken), `INR D` increments the `1`-bit counter. After 8 rotations, `A` has returned to its original value, and `MOV A, D` followed by `ANI 01H` isolates bit 0 of the count (`00H` = even, `01H` = odd).
- **Why `9 - B` Computes the Faulty Byte Number (`01H–08H`)**:
  In `CHECK`, `B` counts *downward* from `8` to `1`:
  - Byte 1 (`8200H`): `B = 8` → `9 - 8 = 1` (`01H`)
  - Byte 2 (`8201H`): `B = 7` → `9 - 7 = 2` (`02H`)
  - Byte 3 (`8202H`): `B = 6` → `9 - 6 = 3` (`03H`)
  - …
  - Byte 8 (`8207H`): `B = 1` → `9 - 1 = 8` (`08H`)
  Thus, executing `MVI A, 09H` followed by `SUB B` converts the downward loop counter into a 1-based byte index in just two instructions.

### 3.2 Complete 8085 Instruction Reference

| Instruction | Category | Flags Affected | Exact Role in This Project |
|---|---|---|---|
| `LXI` | Data Transfer | None | Loads 16-bit addresses/constants into `SP` (`82FFH`), `HL` (`8200H`), and `DE` (`8210H`, `6000H`) |
| `MVI` | Data Transfer | None | Loads 8-bit immediate test data into memory (`M`) and loop counters/constants into `A`, `B`, `C`, `D` |
| `MOV` | Data Transfer | None | Copies bytes between registers and memory (`MOV A, M`, `MOV C, A`, `MOV B, A`, `MOV A, D`, `MOV A, B`) |
| `LDA` | Data Transfer | None | Reads Byte 3 directly from memory address `8202H` into `A` to inject a test error |
| `STA` | Data Transfer | None | Writes the corrupted Byte 3 from `A` back into memory address `8202H` |
| `LDAX` | Data Transfer | None | Loads the stored parity byte pointed to by `DE` (`8210H–8217H`) into `A` inside `CHECK` |
| `STAX` | Data Transfer | None | Stores the computed parity byte from `A` into the address pointed to by `DE` inside `GEN` |
| `INX` | Arithmetic (16-bit) | None | Advances 16-bit pointers `HL` (data frame) and `DE` (parity table) by 1 byte |
| `DCX` | Arithmetic (16-bit) | None | Decrements the 16-bit delay counter `DE` in `DELAY` (does **not** set the Zero flag) |
| `DCR` | Arithmetic (8-bit) | S, Z, AC, P | Decrements 8-bit loop counters `B` (bytes), `C` (bits in `PARITY` and flash count in `REPORT`) |
| `INR` | Arithmetic (8-bit) | S, Z, AC, P | Increments the `1`-bit counter `D` in `PARITY` whenever a rotated bit is `1` |
| `RRC` | Rotate | C only | Rotates `A` right by 1 bit so bit 0 enters both the Carry flag and bit 7 |
| `ANI` | Logical | S, Z, P; C=0, AC=1 | Masks `D` with `01H` (`ANI 01H`) to extract the least significant bit (even/odd parity) |
| `XRI` | Logical | S, Z, P; C=0, AC=0 | Toggles bit 0 of Byte 3 (`XRI 01H`) to simulate a single-bit transmission error |
| `XRA` | Logical | S, Z, P; C=0, AC=0 | Clears `A` to `00H` (`XRA A`) to signal "no error" at the end of `CHECK` |
| `ORA` | Logical | S, Z, P; C=0, AC=0 | Tests whether 16-bit counter `DE` reached `0000H` (`MOV A, D` then `ORA E`) |
| `CMP` | Logical / Compare | S, Z, AC, P, C | Compares stored parity (`A`) against recomputed parity (`C`) without modifying `A` |
| `CPI` | Logical / Compare | S, Z, AC, P, C | Tests whether `CHECK` returned `00H` (`CPI 00H`) inside `REPORT` |
| `SUB` | Arithmetic (8-bit) | S, Z, AC, P, C | Computes `09H - B` (`SUB B`) to convert the loop counter into faulty byte number `01H–08H` |
| `JMP` | Branch | None | Jumps unconditionally from the entry address (`8000H`) to `MAIN` (`8003H`) |
| `JZ` | Branch | None | Branches to `ROK` in `REPORT` when `A == 00H` (frame valid) |
| `JNZ` | Branch | None | Loops in `PLOOP`, `GNEXT`, `CNEXT`, `FLASH`, `DLOOP`, and branches to `CBAD` on parity mismatch |
| `JNC` | Branch | None | Skips `INR D` in `PARITY` when the bit rotated into Carry is `0` |
| `CALL` | Branch / Stack | None | Pushes the return address onto the stack and transfers control to a subroutine |
| `RET` | Branch / Stack | None | Pops the return address from the stack and resumes execution in the caller |
| `PUSH` | Stack | None | Saves `DE` (parity table pointer) onto the stack at the start of `PARITY` |
| `POP` | Stack | None | Restores `DE` from the stack before returning from `PARITY` |
| `OUT` | I/O | None | Sends the value in `A` to output port `01H` to drive the 8 status LEDs |
| `HLT` | Machine Control | None | Halts the 8085 CPU cleanly at the end of the demo (`PC` stops at `802AH`) |

---

## 4. Detailed Code Explanation (Subroutine by Subroutine)

### 4.1 Complete 8085 Assembly Source (`src/parity_generator_checker.txt`)

```asm
; ======================================================================
;  CET221 - 8085 Project 1 : Parity Generator and Error Detector
;  Target : GNU 8085 Simulator (GNUSim8085) and 8085 microprocessor kit
;           (kit: enter the hex bytes from kit/parity_kit_listing_8000H.txt)
; ----------------------------------------------------------------------
;  Memory map
;    8200H - 8207H : data frame (8 bytes)
;    8210H - 8217H : even-parity bits (00H or 01H), one per data byte
;  Stack    : 82FFH downwards (a few bytes only)
;  LED port : OUT 01H  (D0 = bit 0 ... D7 = bit 7)  <- change if your kit differs
;
;  LED meaning
;    80H (D7 only)         : frame is OK (no error)
;    all LEDs flash 5 times,
;    then steady number    : ERROR, number = faulty byte (01H..08H)  [stretch]
; ======================================================================

        JMP  MAIN

; ---------------------------------------------------------------------
; MAIN : demo = load data, generate parity, check (OK),
;        flip one bit of byte 3, check again (ERROR -> flash, show 03H)
; ---------------------------------------------------------------------
MAIN:   LXI  SP, 82FFH        ; stack for CALL/RET (inside kit RAM, below the tables)
        CALL LOADDATA         ; put the test frame at 8200H-8207H
        CALL GEN              ; generator mode: write parity to 8210H-8217H
        CALL CHECK            ; checker mode: A = 00H if OK, else faulty byte no.
        CALL REPORT           ; show result on LEDs (80H = OK)
        CALL DELAY            ; pause so the OK pattern can be seen
        CALL DELAY
        CALL DELAY

        LDA  8202H            ; --- inject an error: flip bit 0 of byte 3 ---
        XRI  01H
        STA  8202H

        CALL CHECK            ; checker again
        CALL REPORT           ; LEDs flash, then show 03H
        HLT

; ---------------------------------------------------------------------
; LOADDATA : store the 8 test bytes at 8200H-8207H
;   5AH (4 ones) 07H (3) 00H (0) 0FFH (8) 7FH (7) 3CH (4) 01H (1) 0A5H (4)
; ---------------------------------------------------------------------
LOADDATA: LXI H, 8200H
        MVI  M, 5AH
        INX  H
        MVI  M, 07H
        INX  H
        MVI  M, 00H
        INX  H
        MVI  M, 0FFH
        INX  H
        MVI  M, 7FH
        INX  H
        MVI  M, 3CH
        INX  H
        MVI  M, 01H
        INX  H
        MVI  M, 0A5H
        RET

; ---------------------------------------------------------------------
; PARITY : input  A = data byte
;          output A = 00H (even number of 1s) or 01H (odd number of 1s)
;          D/E are saved, C and flags are changed
; ---------------------------------------------------------------------
PARITY: PUSH D
        MVI  C, 08H           ; 8 rotations
        MVI  D, 00H           ; D = number of 1 bits
PLOOP:  RRC                   ; bit 0 -> Carry (and back into bit 7)
        JNC  PSKIP            ; Carry = 0 -> not a 1 bit
        INR  D                ; Carry = 1 -> count it
PSKIP:  DCR  C
        JNZ  PLOOP
        MOV  A, D
        ANI  01H              ; bit 0 of the count: 1 = odd, 0 = even
        POP  D
        RET

; ---------------------------------------------------------------------
; GEN : generator mode
;       for each byte at 8200H.. write its parity bit at 8210H..
; ---------------------------------------------------------------------
GEN:    LXI  H, 8200H         ; HL -> data
        LXI  D, 8210H         ; DE -> parity table
        MVI  B, 08H           ; 8 bytes
GNEXT:  MOV  A, M
        CALL PARITY
        STAX D                ; store parity bit
        INX  H
        INX  D
        DCR  B
        JNZ  GNEXT
        RET

; ---------------------------------------------------------------------
; CHECK : checker mode
;         recompute parity of each byte and compare with the stored one
;         output A = 00H if all good, else number (1..8) of first bad byte
; ---------------------------------------------------------------------
CHECK:  LXI  H, 8200H
        LXI  D, 8210H
        MVI  B, 08H
CNEXT:  MOV  A, M
        CALL PARITY
        MOV  C, A             ; C = recomputed parity
        LDAX D                ; A = stored parity
        CMP  C
        JNZ  CBAD             ; different -> error
        INX  H
        INX  D
        DCR  B
        JNZ  CNEXT
        XRA  A                ; A = 00H : no error
        RET
CBAD:   MVI  A, 09H
        SUB  B                ; B = 8 for byte 1 ... 1 for byte 8 -> 9 - B
        RET

; ---------------------------------------------------------------------
; REPORT : A = result of CHECK
;          00H -> LEDs = 80H (OK)
;          else -> flash all LEDs 5 times, then show the faulty byte number
; ---------------------------------------------------------------------
REPORT: CPI  00H
        JZ   ROK
        MOV  B, A             ; keep the faulty byte number
        MVI  C, 05H           ; 5 flashes
FLASH:  MVI  A, 0FFH
        OUT  01H              ; all LEDs on
        CALL DELAY
        MVI  A, 00H
        OUT  01H              ; all LEDs off
        CALL DELAY
        DCR  C
        JNZ  FLASH
        MOV  A, B
        OUT  01H              ; show faulty byte number
        RET
ROK:    MVI  A, 80H
        OUT  01H
        RET

; ---------------------------------------------------------------------
; DELAY : software delay using DE as a down counter (A, D, E changed)
; ---------------------------------------------------------------------
DELAY:  LXI  D, 6000H
DLOOP:  DCX  D
        MOV  A, D
        ORA  E
        JNZ  DLOOP
        RET
```

### 4.2 Subroutine-by-Subroutine Walkthrough

1. **Entry & `MAIN` (`8000H – 8029H`)**
   - `JMP MAIN` sits at the start of code (`8000H`) and jumps to `MAIN` (`8003H`).
   - `LXI SP, 82FFH` initializes the stack pointer at the top of the `82xxH` RAM page so `CALL`/`RET` and `PUSH`/`POP` never overwrite the code (`8000H–80B6H`) or tables (`8200H–8217H`).
   - Calls `LOADDATA`, `GEN`, `CHECK`, and `REPORT` to demonstrate a valid frame (`OUT 01H` = `80H`), then pauses via three consecutive `CALL DELAY` calls.
   - Injects a single-bit error into Byte 3 (`8202H`) using `LDA 8202H` → `XRI 01H` → `STA 8202H` (changing `00H` to `01H`).
   - Calls `CHECK` (returns `A = 03H`) and `REPORT` (flashes LEDs 5 times, then outputs `03H`), and terminates with `HLT`.

2. **`LOADDATA` (`802AH – 8044H`)**
   - Points `HL` to `8200H` and writes the 8 test bytes (`5AH`, `07H`, `00H`, `0FFH`, `7FH`, `3CH`, `01H`, `0A5H`) sequentially using `MVI M, imm` and `INX H`.
   - Note that hex literals starting with `A–F` (`0FFH`, `0A5H`) include a leading `0` as required by the 8085 assembler syntax.

3. **`PARITY` (`8045H – 8057H`)**
   - **Input**: `A` = data byte. **Output**: `A` = `00H` (even) or `01H` (odd).
   - **Stack preservation**: Because callers (`GEN` and `CHECK`) use `DE` as the parity-table pointer, `PARITY` executes `PUSH D` on entry and `POP D` before `RET`, protecting `DE` while using `D` as the `1`-bit counter.
   - Rotates `A` right 8 times (`RRC`), incrementing `D` whenever `Carry = 1`. Finally, `MOV A, D` and `ANI 01H` reduce the bit count modulo 2.

4. **`GEN` (`8058H – 806BH`)**
   - Initializes `HL = 8200H` (data), `DE = 8210H` (parity), and `B = 08H` (byte count).
   - For each byte: loads `M` into `A`, calls `PARITY`, stores the result via `STAX D`, increments `HL` and `DE`, and loops while `B != 0`.

5. **`CHECK` (`806CH – 8089H`)**
   - Initializes `HL = 8200H`, `DE = 8210H`, and `B = 08H`.
   - For each byte: computes parity via `CALL PARITY`, saves the recomputed bit in `C`, reads the stored parity into `A` via `LDAX D`, and executes `CMP C`.
   - On mismatch (`JNZ CBAD`), computes `A = 09H - B` (`01H..08H`) and returns immediately. If all 8 bytes match, `XRA A` sets `A = 00H` and returns.

6. **`REPORT` (`808AH – 80ACH`)**
   - Checks `CPI 00H`. If `Z = 1`, branches to `ROK` and sends `80H` to port `01H`.
   - Otherwise, saves the faulty byte index from `A` into `B` (since `A` is overwritten during flashing), sets `C = 05H`, and loops 5 times outputting `0FFH` → `DELAY` → `00H` → `DELAY`.
   - After the 5 flashes complete, restores `MOV A, B` and outputs the faulty byte number to port `01H`.

7. **`DELAY` (`80ADH – 80B6H`)**
   - Loads `DE = 6000H` (24,576 iterations). Each iteration decrements `DE` (`DCX D`) and checks if both `D` and `E` are zero (`MOV A, D` then `ORA E`, `JNZ DLOOP`).
   - Because `DCX` does not affect the Zero flag in the 8085, `MOV A, D` + `ORA E` is the standard idiom to test `DE == 0000H`.

---

## 5. Testing, Verification & Simulator Results

### 5.1 Test Data Breakdown Table

| Byte # | Data Address | Initial Hex | Decimal | 8-Bit Binary | Count of `1`s | Parity Address | Even Parity Bit | Notes |
|---:|---|---:|---:|---|---:|---|---:|---|
| 1 | `8200H` | `5AH` | 90 | `0101 1010` | 4 (Even) | `8210H` | `00H` | **Required course example** |
| 2 | `8201H` | `07H` | 7 | `0000 0111` | 3 (Odd) | `8211H` | `01H` | **Required course example** |
| 3 | `8202H` | `00H` | 0 | `0000 0000` | 0 (Even) | `8212H` | `00H` | Flipped to `01H` (`0000 0001`) during error injection |
| 4 | `8203H` | `FFH` | 255 | `1111 1111` | 8 (Even) | `8213H` | `00H` | All bits `1` |
| 5 | `8204H` | `7FH` | 127 | `0111 1111` | 7 (Odd) | `8214H` | `01H` | Seven `1` bits |
| 6 | `8205H` | `3CH` | 60 | `0011 1100` | 4 (Even) | `8215H` | `00H` | Middle four `1` bits |
| 7 | `8206H` | `01H` | 1 | `0000 0001` | 1 (Odd) | `8216H` | `01H` | Single `1` bit (LSB) |
| 8 | `8207H` | `A5H` | 165 | `1010 0101` | 4 (Even) | `8217H` | `00H` | Bitwise complement of `5AH` |

### 5.2 GNUSim8085 Execution Guide & Observed Results

#### Steps to Run in GNUSim8085
1. Open **GNUSim8085** and load `src/parity_generator_checker.txt` (via **File → Open** with filter set to **All Files (`*.*`)**, or copy-paste directly into the editor).
2. Set **Load me at** to `32768` (decimal = `8000H`) so addresses match the hardware kit listing.
3. Click **Assembler → Assemble (`F8`)** — assembles cleanly with zero errors.
4. Click **Assembler → Execute (`F9`)** — runs the full demo to `HLT`. *(Tip: To observe intermediate LED flashes step-by-step, place breakpoints on the `OUT 01H` lines or use **Step Over (`F6`)** on `CALL DELAY`.)*

#### Verified Final CPU State After `HLT`

**Registers:**

| Register / Pair | Final Value (Hex) | Explanation |
|---|---|---|
| `A` | `03H` | Faulty byte number (`03H`) loaded by `MOV A, B` before the final `OUT 01H` |
| `BC` | `0300H` (`B=03H, C=00H`) | `B` holds the faulty byte number (`03H`); `C` counted down from `05H` to `00H` after 5 flashes |
| `DE` | `0000H` (`D=00H, E=00H`) | Down-counter `DE` reached `0000H` at the end of the final `CALL DELAY` |
| `HL` | `8202H` (`H=82H, L=02H`) | Points to the exact faulty byte (`8202H`, Byte 3) where `CHECK` exited |
| `SP` | `82FFH` | Stack is balanced; all `CALL`/`RET` and `PUSH`/`POP` pairs matched |
| `PC` | `802AH` | Advanced 1 byte past `HLT` at `8029H` |

**Flags:**

| Flag | Value | Why This Flag Has This Value |
|---|---:|---|
| **Z (Zero)** | `1` | The last flag-modifying instruction was `DCR C` in `FLASH`, which decremented `C` from `01H` to `00H` (zero result). `MOV`, `OUT`, `RET`, and `HLT` do not alter flags. |
| **P (Parity)** | `1` | The result `00H` has zero `1`-bits, which is an even number of `1`s (`P = 1`). |
| **S (Sign)** | `0` | Bit 7 (MSB) of `00H` is `0` (non-negative). |
| **AC (Auxiliary Carry)** | `0` | No lower-nibble borrow occurred during `01H - 01H = 00H`. |
| **C (Carry)** | `0` | `DCR C` does **not** affect the Carry flag; `C` remains `0` as cleared by `ORA E` at the end of `DELAY`. |

**Memory Contents After Execution:**
- **Data Frame (`8200H–8207H` / decimal `33280–33287`)**:
  `5A  07  01  FF  7F  3C  01  A5` *(Byte 3 at `8202H` is `01H`, confirming bit 0 was flipped from `00H`)*
- **Parity Table (`8210H–8217H` / decimal `33296–33303`)**:
  `00  01  00  00  01  00  01  00`

**I/O Port `01H` (LEDs) Full Output Sequence:**
```text
[80H, FFH, 00H, FFH, 00H, FFH, 00H, FFH, 00H, FFH, 00H, 03H]
```
*(Final latched value visible in the I/O Ports tab after `HLT`: **`03H`**.)*

#### Screenshots (Insert Captured GNUSim8085 Views Below)

![GNUSim8085 Memory View](screenshots/gnusim8085_memory_view.png)
*Figure 1: GNUSim8085 Memory tab showing Data Frame (`8200H–8207H` / `33280–33287`) and Parity Table (`8210H–8217H` / `33296–33303`).*

![GNUSim8085 I/O Ports View](screenshots/gnusim8085_io_ports_view.png)
*Figure 2: GNUSim8085 Registers, Flags, and I/O Ports tab showing final output `03H` on Port `01H` after `HLT`.*

### 5.3 Automated Python Test Suite & Local Simulator Results
The repository includes a dependency-free Python 3 simulator (`tools/run_8085.py`) and 9 automated unit tests (run via `python -m unittest discover -s tests -v`, also enforced by GitHub Actions on both Ubuntu and Windows in `.github/workflows/test.yml`):

- **`tests/test_parity_generator_checker.py` (7 tests)**:
  1. `test_demo_program`: Runs the full program and verifies `8210H–8217H` = `[0, 1, 0, 0, 1, 0, 1, 0]` and the exact 12-step LED sequence `[80H, FFH, 00H, ..., 03H]`.
  2. `test_project_examples`: Verifies `PARITY(5AH) = 00H` and `PARITY(07H) = 01H`.
  3. `test_parity_all_256_values`: Exhaustively tests `PARITY` on every possible 8-bit value (`0x00` through `0xFF`).
  4. `test_generator_random_frames`: Tests `GEN` on 50 random 8-byte frames.
  5. `test_checker_accepts_good_frame`: Verifies `CHECK` returns `00H` on an uncorrupted frame.
  6. `test_every_single_bit_error_is_found`: Flips every single bit across all 8 bytes (64 distinct single-bit errors) and confirms `CHECK` returns the exact byte index (`1..8`).
  7. `test_two_bit_error_is_not_found`: Flips 2 bits in Byte 4 (`8203H`) and confirms `CHECK` returns `00H`, documenting the theoretical limitation of even parity.
- **`tests/test_kit_listing.py` (2 tests)**:
  8. `test_roundtrip_at_8000H_and_2000H`: Assembles the program at both `8000H` and `2000H`, then independently decodes every generated 8085 opcode back to assembly text to verify 100% machine-code accuracy.
  9. `test_code_does_not_touch_data_area`: Confirms the assembled code at `8000H` finishes strictly below `8200H`.

**Observed Local Simulator Output (`python tools/run_8085.py src/parity_generator_checker.txt`):**
```text
Data   8200H-8207H : 5A 07 01 FF 7F 3C 01 A5
Parity 8210H-8217H : 00 01 00 00 01 00 01 00
LED port (OUT 01H) : 80 FF 00 FF 00 FF 00 FF 00 FF 00 03
Instructions executed: 1279050
```

### 5.4 Hardware Kit Listing (`kit/parity_kit_listing_8000H.txt`)
Because a physical 8085 microprocessor trainer kit has no built-in assembler, `tools/make_kit_listing.py` generates a ready-to-enter hex machine-code listing (`kit/parity_kit_listing_8000H.txt`):

- **Code Range**: `8000H – 80B6H` (**183 bytes total**).
- **Key Subroutine Start Addresses**:

| Label | Address | Label | Address |
|---|---|---|---|
| Entry (`JMP MAIN`) | `8000H` | `GEN` | `8058H` |
| `MAIN` | `8003H` | `CHECK` | `806CH` |
| `LOADDATA` | `802AH` | `CBAD` | `8086H` |
| `PARITY` | `8045H` | `REPORT` | `808AH` |
| `PLOOP` | `804AH` | `FLASH` | `8092H` |
| `PSKIP` | `804FH` | `ROK` | `80A8H` |
| `DELAY` | `80ADH` | `DLOOP` | `80B0H` |

- **How to Enter on a Physical 8085 Kit**:
  1. Press **EXAM MEM**, enter `8000`, and type all 183 hex bytes from `kit/parity_kit_listing_8000H.txt` (`C3 03 80 31 FF 82 ... C9`).
  2. Press **GO / EXEC**, enter `8000`, and execute.
  3. Inspect `8200H–8207H` (data) and `8210H–8217H` (parity), and watch the kit's LED port (`01H`). If the kit's user RAM starts at another address (e.g., `2000H`), run `python tools/make_kit_listing.py 2000` to regenerate the relocated hex listing.

---

## 6. Conclusion & Practical Demo Talking Points

### 6.1 Conclusion
The **8085 Parity Generator and Error Detector** successfully meets all core requirements and the stretch goal. It generates even-parity bits for an 8-byte frame, verifies frame integrity, visually alerts on single-bit errors via LED flashing, and pinpoints the exact faulty byte (`01H–08H`). The implementation is compact (183 bytes of machine code), cleanly modularized into seven subroutines, verified in GNUSim8085, ready for hardware trainer kits, and backed by 9 automated unit tests covering all 256 byte values and all 64 single-bit error positions.

### 6.2 Practical Discussion Q&A (Live Evaluation Prep)

1. **Q: Why did you use `RRC` instead of `RAL` (or `RAR`) in `PARITY`?**
   **A:** `RRC` is an 8-bit rotation: bit 0 goes into both the Carry flag and bit 7, so the previous Carry value never enters the accumulator. `RAL`/`RAR` are 9-bit rotations *through* Carry, which would inject whatever stale value was in the Carry flag into the data byte and corrupt the `1`-bit count.

2. **Q: Why is `LXI SP, 82FFH` placed at the start of `MAIN`?**
   **A:** Every `CALL`, `RET`, `PUSH`, and `POP` uses the stack. Initializing `SP` to `82FFH` places the stack at the top of the `82xxH` RAM region growing downward, well clear of the program code (`8000H–80B6H`) and the data/parity tables (`8200H–8217H`).

3. **Q: Why do `0FFH` and `0A5H` have a leading zero in the assembly code?**
   **A:** In 8085 assemblers (including GNUSim8085), tokens starting with a letter (`A–F`) are parsed as labels/identifiers rather than numbers. Prefixing hex literals that begin with `A–F` with a `0` (`0FFH`, `0A5H`) tells the assembler they are numeric constants.

4. **Q: Why does `DELAY` need `MOV A, D` and `ORA E` after `DCX D`?**
   **A:** On the Intel 8085, 16-bit increment/decrement instructions (`INX`, `DCX`) do **not** update any CPU flags, including the Zero flag. OR-ing `D` and `E` (`MOV A, D` → `ORA E`) sets `Z = 1` if and only if both bytes are `00H` (i.e., `DE = 0000H`).

5. **Q: Why does `PARITY` execute `PUSH D` and `POP D`?**
   **A:** Both `GEN` and `CHECK` rely on `DE` to hold the current pointer into the parity table (`8210H–8217H`). Because `PARITY` uses register `D` as its `1`-bit counter, saving `DE` on the stack preserves the caller's pointer.

6. **Q: What happens if 2 bits flip in the same byte?**
   **A:** Even parity only detects an **odd** number of flipped bits (1, 3, 5, or 7). Two bit flips in the same byte leave the parity of the `1`-bit count unchanged, so `CHECK` returns `00H` (no error). Detecting multi-bit errors requires stronger schemes like CRC or Hamming codes.
