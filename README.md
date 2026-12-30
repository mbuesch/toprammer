# Toprammer - TOP2049 Opensource Software

Toprammer is an open-source software for the TOP2049 universal programmer.

The following chips are supported.

- 27c16, 27c32, 27c64, 27c128, 27c256 27c512 EEPROM
- 74hc4094 (logic testing)
- Atmel AtTiny13
- Atmel AtTiny25, AtTiny45, AtTiny85
- Atmel AtTiny26
- Atmel AtTiny261/261A, AtTiny461/461A, AtTiny861/861A
- Atmel AtMega32
- Atmel AtMega8
- Atmel AtMega48, AtMega48P
- Atmel AtMega88, AtMega88P
- Atmel AtMega168, AtMega168P
- Atmel AtMega328, AtMega328P
- HM62256 SRAM (logic testing)
- M24c01, M24c02, M24c04, M24c08, M24c16 I2C EEPROM
- M2764A EPROM
- Lattice GAL22V10D (experimental, see below)

## GAL devices

The GAL configuration is exchanged as a JEDEC (`.jed`) fuse map file
through the EEPROM read/write actions:

```sh
toprammer -c gal22v10dip24 -e backup.jed    # Read
toprammer -c gal22v10dip24 -E design.jed    # Erase, write and verify
toprammer -c gal22v10dip24 -x               # Erase
```

The programming voltage and timing are taken from the electronic signature of
the chip. The voltage can be overridden with `-C vpp_voltage=11.5`.
Programming the security fuse is not supported.
Atmel ATF22V10 devices are not supported.

Support for the following chips has been contributed by third party.
That means they are supposed to work correctly, but do not receive the regular release testing procedure.

- Atmel AT89C2051
- Atmel AT89S51, AT89S52
- PIC10F200, PIC10F202,PIC10F204, PIC10F206, PIC10F220, PIC10F222, PIC10(L)F320, PIC10(L)F322
- PIC12F508, PIC12F629, PIC12F675, PIC12(L)F1822
- PIC16(L)F182x, PIC16LF190x, PIC16(L)F193x, PIC16(L)F84a, PIC16F59, PIC16F630, PIC16F676
- PIC12(L)F1501, PIC16(L)F1503, PIC16(L)F1507, PIC16(L)F1508, PIC16(L)F1509, PIC16(L)F1454, PIC16(L)F1455, PIC16(L)F1459
- PIC18F1220, PIC18F2320, PIC18F2321
- PIC24F04KA200, PIC24F04KA201
- PIC24F16KL402, PIC24F08KL402, PIC24F16KL401, PIC24F08KL401, PIC24F08KL302, PIC24F08KL301, PIC24F08KL201, PIC24F08KL200, PIC24F04KL101, PIC24F04KL100
