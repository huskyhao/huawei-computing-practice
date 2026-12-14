0000000000402080 <byte_table>:
  402080:	stp	x29, x30, [sp, #-16]!
  402084:	mov	x29, sp
  402088:	mov	x7, #0x0                   	// #0
  40208c:	add	x8, x0, x1
  402090:	cbz	x1, 4020e8 <byte_table+0x68>
  402094:	adrp	x6, 420000 <exit@GLIBC_2.17>
  402098:	mov	x5, x8
  40209c:	add	x6, x6, #0xd0
  4020a0:	mov	w4, #0xffffffff            	// #-1
  4020a4:	nop
  4020a8:	ldrb	w3, [x0], #1
  4020ac:	eor	w3, w3, w4
  4020b0:	and	x3, x3, #0xff
  4020b4:	ldr	w3, [x6, x3, lsl #2]
  4020b8:	eor	w4, w3, w4, lsr #8
  4020bc:	cmp	x5, x0
  4020c0:	b.ne	4020a8 <byte_table+0x28>  // b.any
  4020c4:	mvn	w4, w4
  4020c8:	add	x5, x5, x1
  4020cc:	mov	x0, x8
  4020d0:	str	w4, [x2, x7, lsl #2]
  4020d4:	add	x7, x7, #0x1
  4020d8:	cmp	x7, #0x4
  4020dc:	b.eq	4020f8 <byte_table+0x78>  // b.none
  4020e0:	add	x8, x8, x1
  4020e4:	b	4020a0 <byte_table+0x20>
  4020e8:	str	wzr, [x2, x7, lsl #2]
  4020ec:	add	x7, x7, #0x1
  4020f0:	cmp	x7, #0x4
  4020f4:	b.ne	4020e8 <byte_table+0x68>  // b.any
  4020f8:	ldp	x29, x30, [sp], #16
  4020fc:	ret

