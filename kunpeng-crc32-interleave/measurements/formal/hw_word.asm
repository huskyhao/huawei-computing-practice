0000000000402170 <hw_word>:
  402170:	sub	x3, x1, #0x8
  402174:	mov	x7, #0x0                   	// #0
  402178:	and	x10, x1, #0x7
  40217c:	stp	x29, x30, [sp, #-16]!
  402180:	and	x9, x3, #0xfffffffffffffff8
  402184:	mov	x29, sp
  402188:	add	x9, x9, #0x8
  40218c:	mov	x8, x9
  402190:	cmp	x1, #0x7
  402194:	b.ls	40224c <hw_word+0xdc>  // b.plast
  402198:	add	x6, x0, x9
  40219c:	mov	x4, x0
  4021a0:	mov	w3, #0xffffffff            	// #-1
  4021a4:	nop
  4021a8:	ldr	x5, [x4], #8
  4021ac:	crc32x	w3, w3, x5
  4021b0:	cmp	x4, x6
  4021b4:	b.ne	4021a8 <hw_word+0x38>  // b.any
  4021b8:	mov	x4, x10
  4021bc:	add	x5, x0, x8
  4021c0:	cbz	x4, 40222c <hw_word+0xbc>
  4021c4:	ldrb	w6, [x5]
  4021c8:	crc32b	w3, w3, w6
  4021cc:	cmp	x4, #0x1
  4021d0:	b.eq	40222c <hw_word+0xbc>  // b.none
  4021d4:	ldrb	w6, [x5, #1]
  4021d8:	crc32b	w3, w3, w6
  4021dc:	cmp	x4, #0x2
  4021e0:	b.eq	40222c <hw_word+0xbc>  // b.none
  4021e4:	ldrb	w6, [x5, #2]
  4021e8:	crc32b	w3, w3, w6
  4021ec:	cmp	x4, #0x3
  4021f0:	b.eq	40222c <hw_word+0xbc>  // b.none
  4021f4:	ldrb	w6, [x5, #3]
  4021f8:	crc32b	w3, w3, w6
  4021fc:	cmp	x4, #0x4
  402200:	b.eq	40222c <hw_word+0xbc>  // b.none
  402204:	ldrb	w6, [x5, #4]
  402208:	crc32b	w3, w3, w6
  40220c:	cmp	x4, #0x5
  402210:	b.eq	40222c <hw_word+0xbc>  // b.none
  402214:	ldrb	w6, [x5, #5]
  402218:	crc32b	w3, w3, w6
  40221c:	cmp	x4, #0x6
  402220:	b.eq	40222c <hw_word+0xbc>  // b.none
  402224:	ldrb	w4, [x5, #6]
  402228:	crc32b	w3, w3, w4
  40222c:	mvn	w3, w3
  402230:	add	x0, x0, x1
  402234:	str	w3, [x2, x7, lsl #2]
  402238:	add	x7, x7, #0x1
  40223c:	cmp	x7, #0x4
  402240:	b.ne	402190 <hw_word+0x20>  // b.any
  402244:	ldp	x29, x30, [sp], #16
  402248:	ret
  40224c:	mov	x4, x1
  402250:	mov	x5, x0
  402254:	mov	w3, #0xffffffff            	// #-1
  402258:	b	4021c0 <hw_word+0x50>

