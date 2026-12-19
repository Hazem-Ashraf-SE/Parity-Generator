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
