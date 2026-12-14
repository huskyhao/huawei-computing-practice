0000000000402780 <interleave4>:
  402780:	cmp	x1, #0x40
  402784:	b.eq	40278c <interleave4+0xc>  // b.none
  402788:	b	4023a0 <generic_interleave4>
  40278c:	stp	x29, x30, [sp, #-32]!
  402790:	mov	w1, #0xffffffff            	// #-1
  402794:	mov	x29, sp
  402798:	mov	x3, x0
  40279c:	stp	x19, x20, [sp, #16]
  4027a0:	ldp	x4, x15, [x3, #64]
  4027a4:	ldp	x0, x17, [x0]
  4027a8:	crc32x	w4, w1, x4
  4027ac:	ldp	x6, x14, [x3, #192]
  4027b0:	mov	x5, x2
  4027b4:	ldp	x2, x16, [x3, #128]
  4027b8:	crc32x	w0, w1, x0
  4027bc:	ldp	x13, x9, [x3, #16]
  4027c0:	ldp	x11, x7, [x3, #80]
  4027c4:	ldp	x12, x8, [x3, #144]
  4027c8:	crc32x	w2, w1, x2
  4027cc:	crc32x	w0, w0, x17
  4027d0:	ldp	x20, x17, [x3, #32]
  4027d4:	crc32x	w1, w1, x6
  4027d8:	ldp	x10, x6, [x3, #208]
  4027dc:	crc32x	w4, w4, x15
  4027e0:	ldp	x30, x15, [x3, #96]
  4027e4:	crc32x	w2, w2, x16
  4027e8:	ldp	x19, x16, [x3, #160]
  4027ec:	crc32x	w1, w1, x14
  4027f0:	ldp	x18, x14, [x3, #224]
  4027f4:	crc32x	w0, w0, x13
  4027f8:	crc32x	w4, w4, x11
  4027fc:	crc32x	w2, w2, x12
  402800:	crc32x	w4, w4, x7
  402804:	crc32x	w1, w1, x10
  402808:	crc32x	w0, w0, x9
  40280c:	ldp	x13, x9, [x3, #48]
  402810:	ldp	x11, x7, [x3, #112]
  402814:	crc32x	w2, w2, x8
  402818:	ldp	x12, x8, [x3, #176]
  40281c:	crc32x	w1, w1, x6
  402820:	ldp	x10, x6, [x3, #240]
  402824:	crc32x	w0, w0, x20
  402828:	crc32x	w3, w4, x30
  40282c:	crc32x	w2, w2, x19
  402830:	crc32x	w1, w1, x18
  402834:	crc32x	w0, w0, x17
  402838:	crc32x	w3, w3, x15
  40283c:	crc32x	w2, w2, x16
  402840:	crc32x	w1, w1, x14
  402844:	crc32x	w0, w0, x13
  402848:	crc32x	w3, w3, x11
  40284c:	crc32x	w0, w0, x9
  402850:	crc32x	w2, w2, x12
  402854:	crc32x	w1, w1, x10
  402858:	fmov	s31, w0
  40285c:	crc32x	w3, w3, x7
  402860:	crc32x	w2, w2, x8
  402864:	crc32x	w0, w1, x6
  402868:	fmov	s30, w3
  40286c:	mov	v31.s[1], w2
  402870:	mov	v30.s[1], w0
  402874:	zip1	v31.4s, v31.4s, v30.4s
  402878:	mvn	v31.16b, v31.16b
  40287c:	str	q31, [x5]
  402880:	ldp	x19, x20, [sp, #16]
  402884:	ldp	x29, x30, [sp], #32
  402888:	ret

