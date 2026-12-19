# 8085 Parity Generator and Error Detector

CET221 - Computer Organization (Fall 2026) - 8085 Assembly Language Project, idea 1.

For each byte of an 8-byte frame (`8200H-8207H`) the program computes an even-parity bit
(`00H` or `01H`) and stores it at `8210H-8217H`. A checker recomputes the parity and flashes
all LEDs if any byte has an error. Stretch goal included: the LEDs then show the number of
the faulty byte.

```
8085-parity-error-detector/
├── src/parity_generator_checker.txt      <- assembly code (the file to submit)
├── kit/parity_kit_listing_8000H.txt      <- hex bytes to type into the 8085 kit (start 8000H)
├── tools/run_8085.py                     <- small 8085 simulator in Python (quick local runs)
├── tools/make_kit_listing.py             <- makes the kit listing for any start address
├── tests/                                <- automatic tests
└── .github/workflows/test.yml            <- runs tests on Ubuntu and Windows at every push
```

## What the demo does

1. Loads 8 test bytes `5A 07 00 FF 7F 3C 01 A5` and generates the parity bits
   `00 01 00 00 01 00 01 00`.
2. Checks the frame: no error, LEDs show `80H`.
3. Flips bit 0 of byte 3 and checks again: all LEDs flash 5 times, then show `03H`.

## 1) GNU 8085 Simulator (Ubuntu and Windows)

| System | Install |
|---|---|
| Ubuntu / Linux | `sudo apt install gnusim8085`, then run `gnusim8085` |
| Windows | Install GNUSim8085 (project page: github.com/GNUSim8085/GNUSim8085) |

**File -> Open** `src/parity_generator_checker.txt`, press **Assemble**, then **Execute**.
Watch I/O port `01H` (LEDs) and the memory at `8200H` and `8210H`.

## 2) 8085 microprocessor kit

A kit has no assembler, so type in the machine code:

1. Open `kit/parity_kit_listing_8000H.txt`. It lists every address and byte.
2. On the kit, enter the bytes from address `8000H` (the code is 183 bytes, `8000H-80B6H`).
3. Set the program counter to `8000H` and run (GO / EXEC).
4. Check the memory: data at `8200H`, parity bits at `8210H`.

Check these before you start, because they depend on your kit:

- **LED port**: the code uses `OUT 01H`. If your LEDs are on another port, change it in the
  source (3 places: the `OUT 01H` lines) and make the listing again.
- **Start address**: if your kit's user RAM starts somewhere else (for example `2000H`),
  run `python tools/make_kit_listing.py 2000` and use that file. The code must stay clear of
  `8200H-8217H` (data) and `82FFH` downwards (stack). If your kit's RAM does not include
  `8200H-82FFH`, change the addresses in the source.
- **Delay**: `DELAY` loads `6000H`. Make it larger for a slower flash, smaller for faster.

## Run from the terminal (Python 3 only)

Ubuntu / Linux:

```bash
python3 tools/run_8085.py src/parity_generator_checker.txt
python3 -m unittest discover -s tests -v
python3 tools/make_kit_listing.py 8000
```

Windows (PowerShell or CMD):

```powershell
py tools\run_8085.py src\parity_generator_checker.txt
py -m unittest discover -s tests -v
py tools\make_kit_listing.py 8000
```

Expected output of the first command:

```
Data   8200H-8207H : 5A 07 01 FF 7F 3C 01 A5
Parity 8210H-8217H : 00 01 00 00 01 00 01 00
LED port (OUT 01H) : 80 FF 00 FF 00 FF 00 FF 00 FF 00 03
```

(Byte 3 shows `01` because the demo flips its bit 0 on purpose.)

`tools/run_8085.py` is only a helper. The official check is the GNU 8085 Simulator and the kit.

## Team workflow with Git (Ubuntu and Windows)

```bash
git clone https://github.com/Hazem-Ashraf-SE/Parity-Generator.git
git checkout -b my-change
# edit src/parity_generator_checker.txt, then:
python3 -m unittest discover -s tests      # Windows: py -m unittest discover -s tests
python3 tools/make_kit_listing.py 8000     # refresh the kit listing after any code change
git add . && git commit -m "describe the change" && git push -u origin my-change
```

`.gitattributes` keeps line endings the same on Windows and Linux.

## Limitation of parity

Even parity finds an **odd** number of flipped bits in a byte. Two flipped bits in the same
byte are not detected (see `test_two_bit_error_is_not_found`).
