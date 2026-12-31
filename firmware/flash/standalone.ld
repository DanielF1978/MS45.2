/* Bauvariante ohne Seriensoftware. Nur im Emulator geprueft.
 * Ersetzt ab 0xFFF717B4 (Einsprung der Anwendung und 13 gleichlautende Ausnahme-Einsprungpunkte,
 * aus der Sprungtabelle im internen MPC-Flash) alles bis kurz vor 0xFFFFFF00 (Schreibgrenze des
 * MS45-Flashers). Davor (Bootbereich, Pruefung, Programmiermodus) und danach bleibt alles
 * unveraendert und wird von diesem Bau auch nicht beschrieben. Author: DanielF1978 */
ENTRY(_start)
SECTIONS {
  .e_app   0xFFF717B4 : { *(.e_app) }
  .f01     0xFFF71A6C : { *(.f01) }
  .f02     0xFFF71AFC : { *(.f02) }
  .f03     0xFFF71B8C : { *(.f03) }
  .f04     0xFFF71C1C : { *(.f04) }
  .f05     0xFFF71D3C : { *(.f05) }
  .f06     0xFFF71DCC : { *(.f06) }
  .f07     0xFFF71E5C : { *(.f07) }
  .f08     0xFFF71EEC : { *(.f08) }
  .f09     0xFFF71F7C : { *(.f09) }
  .f10     0xFFF7200C : { *(.f10) }
  .f11     0xFFF7209C : { *(.f11) }
  .f12     0xFFF7212C : { *(.f12) }
  .f13     0xFFF721BC : { *(.e_fault) *(.f13) . = ALIGN(4); }

  .ram 0x3F9800 : AT(0xFFF72400) {
    *(.ramtext)
    *app_standalone.o(.text*) *engine.o(.text*) *fw.o(.text*) *tpu.o(.text*) *adc.o(.text*) *io.o(.text*)
    *(.data .data.[!r]* .sdata*)
    . = ALIGN(4);
  }
  __ram_src = LOADADDR(.ram);
  __ram_dst = ADDR(.ram);
  __ram_len = SIZEOF(.ram);

  /* Teil 1 bis 0xFFF7FFFF; 0xFFF80000..0xFFFBFFFF ist der Kennfeldspeicher (hw/ksp.h); Teil 2 dahinter */
  .flash (0xFFF72400 + SIZEOF(.ram)) : AT(0xFFF72400 + SIZEOF(.ram)) {
    *(.ftext) *kline.o(.text*) *ksp.o(.text*) *save.o(.text*) *(.rodata*) *(.data.rel.ro*) *(.sdata2*) . = ALIGN(4);
  }
  .flash2 0xFFFC0000 : AT(0xFFFC0000) { *(.text*) . = ALIGN(4); }
  .bss (ADDR(.ram) + SIZEOF(.ram)) (NOLOAD) : {
    __bss_start = .; *(.sbss*) *(.bss*) *(COMMON) . = ALIGN(4); __bss_end = .;
  }
  ASSERT(ADDR(.bss) + SIZEOF(.bss) < 0x3FF800, "zu viel im RAM")
  ASSERT(0xFFF72400 + SIZEOF(.ram) + SIZEOF(.flash) <= 0xFFF80000, "Teil 1 ragt in den Kennfeldspeicher")
  ASSERT(0xFFFC0000 + SIZEOF(.flash2) <= 0xFFFFFE00, "Teil 2 passt nicht in den Flash")
  __stack_top = 0x3FFFF0;
}
