00000000004023a0 <interleave4>:
  4023a0:	stp	x29, x30, [sp, #-16]!
  4023a4:	mov	x29, sp
  4023a8:	cmp	x1, #0x7
  4023ac:	b.ls	402648 <interleave4+0x2a8>  // b.plast
  4023b0:	sub	x8, x1, #0x8
  4023b4:	mov	w4, #0xffffffff            	// #-1
  4023b8:	add	x3, x0, #0x8
  4023bc:	lsl	x14, x1, #1
  4023c0:	and	x13, x8, #0xfffffffffffffff8
  4023c4:	mov	w6, w4
  4023c8:	mov	w7, w4
  4023cc:	add	x13, x13, x3
  4023d0:	mov	w5, w4
  4023d4:	add	x15, x14, x1
  4023d8:	mov	x3, x0
  4023dc:	nop
  4023e0:	ldr	x11, [x3, x1]
  4023e4:	ldr	x10, [x3, x14]
  4023e8:	ldr	x9, [x3, x15]
  4023ec:	ldr	x12, [x3]
  4023f0:	add	x3, x3, #0x8
  4023f4:	crc32x	w7, w7, x11
  4023f8:	crc32x	w6, w6, x10
  4023fc:	crc32x	w4, w4, x9
  402400:	crc32x	w5, w5, x12
  402404:	cmp	x13, x3
  402408:	b.ne	4023e0 <interleave4+0x40>  // b.any
  40240c:	and	x3, x8, #0xfffffffffffffff8
  402410:	and	x8, x1, #0x7
  402414:	add	x3, x3, #0x8
  402418:	add	x9, x0, x3
  40241c:	cbz	x8, 402624 <interleave4+0x284>
  402420:	ldrb	w11, [x9]
  402424:	sub	x10, x8, #0x2
  402428:	crc32b	w5, w5, w11
  40242c:	cmp	x8, #0x1
  402430:	b.eq	4025d8 <interleave4+0x238>  // b.none
  402434:	ldrb	w12, [x9, #1]
  402438:	sub	x11, x8, #0x3
  40243c:	crc32b	w5, w5, w12
  402440:	cbz	x10, 402488 <interleave4+0xe8>
  402444:	ldrb	w12, [x9, #2]
  402448:	crc32b	w5, w5, w12
  40244c:	cbz	x11, 402488 <interleave4+0xe8>
  402450:	ldrb	w12, [x9, #3]
  402454:	crc32b	w5, w5, w12
  402458:	cmp	x8, #0x4
  40245c:	b.eq	402488 <interleave4+0xe8>  // b.none
  402460:	ldrb	w12, [x9, #4]
  402464:	crc32b	w5, w5, w12
  402468:	cmp	x8, #0x5
  40246c:	b.eq	402488 <interleave4+0xe8>  // b.none
  402470:	ldrb	w12, [x9, #5]
  402474:	crc32b	w5, w5, w12
  402478:	cmp	x8, #0x6
  40247c:	b.eq	402488 <interleave4+0xe8>  // b.none
  402480:	ldrb	w9, [x9, #6]
  402484:	crc32b	w5, w5, w9
  402488:	mvn	w5, w5
  40248c:	add	x3, x1, x3
  402490:	str	w5, [x2]
  402494:	ldrb	w12, [x0, x3]
  402498:	add	x5, x0, x3
  40249c:	ldrb	w9, [x5, #1]
  4024a0:	crc32b	w7, w7, w12
  4024a4:	crc32b	w7, w7, w9
  4024a8:	cbz	x10, 4024f0 <interleave4+0x150>
  4024ac:	ldrb	w9, [x5, #2]
  4024b0:	crc32b	w7, w7, w9
  4024b4:	cbz	x11, 4024f0 <interleave4+0x150>
  4024b8:	ldrb	w9, [x5, #3]
  4024bc:	crc32b	w7, w7, w9
  4024c0:	cmp	x8, #0x4
  4024c4:	b.eq	4024f0 <interleave4+0x150>  // b.none
  4024c8:	ldrb	w9, [x5, #4]
  4024cc:	crc32b	w7, w7, w9
  4024d0:	cmp	x8, #0x5
  4024d4:	b.eq	4024f0 <interleave4+0x150>  // b.none
  4024d8:	ldrb	w9, [x5, #5]
  4024dc:	crc32b	w7, w7, w9
  4024e0:	cmp	x8, #0x6
  4024e4:	b.eq	4024f0 <interleave4+0x150>  // b.none
  4024e8:	ldrb	w5, [x5, #6]
  4024ec:	crc32b	w7, w7, w5
  4024f0:	mvn	w7, w7
  4024f4:	add	x3, x3, x1
  4024f8:	str	w7, [x2, #4]
  4024fc:	ldrb	w9, [x0, x3]
  402500:	add	x5, x0, x3
  402504:	ldrb	w7, [x5, #1]
  402508:	crc32b	w6, w6, w9
  40250c:	crc32b	w6, w6, w7
  402510:	cbz	x10, 40255c <interleave4+0x1bc>
  402514:	ldrb	w7, [x5, #2]
  402518:	crc32b	w6, w6, w7
  40251c:	cmp	x8, #0x3
  402520:	b.eq	40255c <interleave4+0x1bc>  // b.none
  402524:	ldrb	w7, [x5, #3]
  402528:	crc32b	w6, w6, w7
  40252c:	cmp	x8, #0x4
  402530:	b.eq	40255c <interleave4+0x1bc>  // b.none
  402534:	ldrb	w7, [x5, #4]
  402538:	crc32b	w6, w6, w7
  40253c:	cmp	x8, #0x5
  402540:	b.eq	40255c <interleave4+0x1bc>  // b.none
  402544:	ldrb	w7, [x5, #5]
  402548:	crc32b	w6, w6, w7
  40254c:	cmp	x8, #0x6
  402550:	b.eq	40255c <interleave4+0x1bc>  // b.none
  402554:	ldrb	w5, [x5, #6]
  402558:	crc32b	w6, w6, w5
  40255c:	add	x3, x1, x3
  402560:	mvn	w6, w6
  402564:	str	w6, [x2, #8]
  402568:	ldrb	w1, [x0, x3]
  40256c:	add	x0, x0, x3
  402570:	ldrb	w3, [x0, #1]
  402574:	crc32b	w1, w4, w1
  402578:	crc32b	w4, w1, w3
  40257c:	cbz	x10, 4025c8 <interleave4+0x228>
  402580:	ldrb	w1, [x0, #2]
  402584:	crc32b	w4, w4, w1
  402588:	cmp	x8, #0x3
  40258c:	b.eq	4025c8 <interleave4+0x228>  // b.none
  402590:	ldrb	w1, [x0, #3]
  402594:	crc32b	w4, w4, w1
  402598:	cmp	x8, #0x4
  40259c:	b.eq	4025c8 <interleave4+0x228>  // b.none
  4025a0:	ldrb	w1, [x0, #4]
  4025a4:	crc32b	w4, w4, w1
  4025a8:	cmp	x8, #0x5
  4025ac:	b.eq	4025c8 <interleave4+0x228>  // b.none
  4025b0:	ldrb	w1, [x0, #5]
  4025b4:	crc32b	w4, w4, w1
  4025b8:	cmp	x8, #0x6
  4025bc:	b.eq	4025c8 <interleave4+0x228>  // b.none
  4025c0:	ldrb	w0, [x0, #6]
  4025c4:	crc32b	w4, w4, w0
  4025c8:	mvn	w4, w4
  4025cc:	ldp	x29, x30, [sp], #16
  4025d0:	str	w4, [x2, #12]
  4025d4:	ret
  4025d8:	add	x3, x1, x3
  4025dc:	mvn	w5, w5
  4025e0:	ldp	x29, x30, [sp], #16
  4025e4:	str	w5, [x2]
  4025e8:	ldrb	w5, [x0, x3]
  4025ec:	add	x3, x1, x3
  4025f0:	add	x8, x0, x3
  4025f4:	crc32b	w5, w7, w5
  4025f8:	mvn	w5, w5
  4025fc:	str	w5, [x2, #4]
  402600:	ldrb	w0, [x0, x3]
  402604:	crc32b	w0, w6, w0
  402608:	mvn	w0, w0
  40260c:	str	w0, [x2, #8]
  402610:	ldrb	w0, [x8, x1]
  402614:	crc32b	w4, w4, w0
  402618:	mvn	w4, w4
  40261c:	str	w4, [x2, #12]
  402620:	ret
  402624:	mvn	w5, w5
  402628:	mvn	w7, w7
  40262c:	mvn	w6, w6
  402630:	ldp	x29, x30, [sp], #16
  402634:	mvn	w4, w4
  402638:	stp	w5, w7, [x2]
  40263c:	str	w6, [x2, #8]
  402640:	str	w4, [x2, #12]
  402644:	ret
  402648:	mov	w4, #0xffffffff            	// #-1
  40264c:	mov	x3, #0x0                   	// #0
  402650:	mov	x9, x0
  402654:	mov	x8, x1
  402658:	mov	w6, w4
  40265c:	mov	w7, w4
  402660:	mov	w5, w4
  402664:	b	40241c <interleave4+0x7c>

