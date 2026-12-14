0000000000402100 <hw_byte>:
  402100:	stp	x29, x30, [sp, #-16]!
  402104:	mov	x29, sp
  402108:	mov	x6, #0x0                   	// #0
  40210c:	add	x7, x0, x1
  402110:	cbz	x1, 402154 <hw_byte+0x54>
  402114:	mov	x5, x7
  402118:	mov	w3, #0xffffffff            	// #-1
  40211c:	nop
  402120:	ldrb	w4, [x0], #1
  402124:	crc32b	w3, w3, w4
  402128:	cmp	x5, x0
  40212c:	b.ne	402120 <hw_byte+0x20>  // b.any
  402130:	mvn	w3, w3
  402134:	add	x5, x5, x1
  402138:	mov	x0, x7
  40213c:	str	w3, [x2, x6, lsl #2]
  402140:	add	x6, x6, #0x1
  402144:	cmp	x6, #0x4
  402148:	b.eq	402164 <hw_byte+0x64>  // b.none
  40214c:	add	x7, x7, x1
  402150:	b	402118 <hw_byte+0x18>
  402154:	str	wzr, [x2, x6, lsl #2]
  402158:	add	x6, x6, #0x1
  40215c:	cmp	x6, #0x4
  402160:	b.ne	402154 <hw_byte+0x54>  // b.any
  402164:	ldp	x29, x30, [sp], #16
  402168:	ret

