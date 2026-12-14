0000000000402260 <serial4>:
  402260:	sub	x3, x1, #0x20
  402264:	mov	x10, #0x0                   	// #0
  402268:	stp	x29, x30, [sp, #-16]!
  40226c:	mov	x29, sp
  402270:	and	x12, x3, #0xffffffffffffffe0
  402274:	add	x12, x12, #0x20
  402278:	mov	x11, x12
  40227c:	mov	x4, x0
  402280:	add	x9, x12, x0
  402284:	mov	w3, #0xffffffff            	// #-1
  402288:	mov	x5, x1
  40228c:	cmp	x1, #0x1f
  402290:	b.ls	4022c4 <serial4+0x64>  // b.plast
  402294:	nop
  402298:	ldp	x8, x7, [x4]
  40229c:	crc32x	w3, w3, x8
  4022a0:	ldp	x6, x5, [x4, #16]
  4022a4:	add	x4, x4, #0x20
  4022a8:	crc32x	w3, w3, x7
  4022ac:	crc32x	w3, w3, x6
  4022b0:	crc32x	w3, w3, x5
  4022b4:	cmp	x4, x9
  4022b8:	b.ne	402298 <serial4+0x38>  // b.any
  4022bc:	and	x5, x1, #0x1f
  4022c0:	add	x4, x0, x11
  4022c4:	cmp	x5, #0x7
  4022c8:	b.ls	40230c <serial4+0xac>  // b.plast
  4022cc:	ldr	x7, [x4]
  4022d0:	sub	x6, x5, #0x8
  4022d4:	crc32x	w3, w3, x7
  4022d8:	cmp	x6, #0x7
  4022dc:	b.ls	4022fc <serial4+0x9c>  // b.plast
  4022e0:	ldr	x8, [x4, #8]
  4022e4:	sub	x7, x5, #0x10
  4022e8:	crc32x	w3, w3, x8
  4022ec:	cmp	x7, #0x7
  4022f0:	b.ls	4022fc <serial4+0x9c>  // b.plast
  4022f4:	ldr	x7, [x4, #16]
  4022f8:	crc32x	w3, w3, x7
  4022fc:	and	x5, x5, #0x7
  402300:	add	x4, x4, #0x8
  402304:	lsr	x6, x6, #3
  402308:	add	x4, x4, w6, uxtw #3
  40230c:	cbz	x5, 402378 <serial4+0x118>
  402310:	ldrb	w6, [x4]
  402314:	crc32b	w3, w3, w6
  402318:	cmp	x5, #0x1
  40231c:	b.eq	402378 <serial4+0x118>  // b.none
  402320:	ldrb	w6, [x4, #1]
  402324:	crc32b	w3, w3, w6
  402328:	cmp	x5, #0x2
  40232c:	b.eq	402378 <serial4+0x118>  // b.none
  402330:	ldrb	w6, [x4, #2]
  402334:	crc32b	w3, w3, w6
  402338:	cmp	x5, #0x3
  40233c:	b.eq	402378 <serial4+0x118>  // b.none
  402340:	ldrb	w6, [x4, #3]
  402344:	crc32b	w3, w3, w6
  402348:	cmp	x5, #0x4
  40234c:	b.eq	402378 <serial4+0x118>  // b.none
  402350:	ldrb	w6, [x4, #4]
  402354:	crc32b	w3, w3, w6
  402358:	cmp	x5, #0x5
  40235c:	b.eq	402378 <serial4+0x118>  // b.none
  402360:	ldrb	w6, [x4, #5]
  402364:	crc32b	w3, w3, w6
  402368:	cmp	x5, #0x6
  40236c:	b.eq	402378 <serial4+0x118>  // b.none
  402370:	ldrb	w4, [x4, #6]
  402374:	crc32b	w3, w3, w4
  402378:	mvn	w3, w3
  40237c:	add	x0, x0, x1
  402380:	str	w3, [x2, x10, lsl #2]
  402384:	add	x10, x10, #0x1
  402388:	cmp	x10, #0x4
  40238c:	b.ne	40227c <serial4+0x1c>  // b.any
  402390:	ldp	x29, x30, [sp], #16
  402394:	ret

