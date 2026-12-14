0000000000402670 <serial4>:
  402670:	stp	x29, x30, [sp, #-16]!
  402674:	mov	x29, sp
  402678:	cmp	x1, #0x40
  40267c:	b.eq	402688 <serial4+0x18>  // b.none
  402680:	ldp	x29, x30, [sp], #16
  402684:	b	402260 <generic_serial4>
  402688:	mov	x3, x0
  40268c:	ldp	x1, x10, [x0]
  402690:	mov	w0, #0xffffffff            	// #-1
  402694:	ldp	x9, x8, [x3, #16]
  402698:	crc32x	w1, w0, x1
  40269c:	ldp	x7, x6, [x3, #32]
  4026a0:	mov	x4, x2
  4026a4:	ldp	x5, x2, [x3, #48]
  4026a8:	crc32x	w1, w1, x10
  4026ac:	crc32x	w1, w1, x9
  4026b0:	crc32x	w1, w1, x8
  4026b4:	crc32x	w1, w1, x7
  4026b8:	crc32x	w1, w1, x6
  4026bc:	crc32x	w1, w1, x5
  4026c0:	crc32x	w1, w1, x2
  4026c4:	mvn	w1, w1
  4026c8:	str	w1, [x4]
  4026cc:	ldp	x1, x10, [x3, #64]
  4026d0:	crc32x	w1, w0, x1
  4026d4:	ldp	x9, x8, [x3, #80]
  4026d8:	ldp	x7, x6, [x3, #96]
  4026dc:	ldp	x5, x2, [x3, #112]
  4026e0:	crc32x	w1, w1, x10
  4026e4:	crc32x	w1, w1, x9
  4026e8:	crc32x	w1, w1, x8
  4026ec:	crc32x	w1, w1, x7
  4026f0:	crc32x	w1, w1, x6
  4026f4:	crc32x	w1, w1, x5
  4026f8:	crc32x	w1, w1, x2
  4026fc:	mvn	w1, w1
  402700:	str	w1, [x4, #4]
  402704:	ldp	x1, x10, [x3, #128]
  402708:	crc32x	w1, w0, x1
  40270c:	ldp	x9, x8, [x3, #144]
  402710:	ldp	x7, x6, [x3, #160]
  402714:	ldp	x5, x2, [x3, #176]
  402718:	crc32x	w1, w1, x10
  40271c:	crc32x	w1, w1, x9
  402720:	crc32x	w1, w1, x8
  402724:	crc32x	w1, w1, x7
  402728:	crc32x	w1, w1, x6
  40272c:	crc32x	w1, w1, x5
  402730:	crc32x	w1, w1, x2
  402734:	mvn	w1, w1
  402738:	str	w1, [x4, #8]
  40273c:	ldp	x1, x9, [x3, #192]
  402740:	crc32x	w0, w0, x1
  402744:	ldp	x8, x7, [x3, #208]
  402748:	ldp	x6, x5, [x3, #224]
  40274c:	ldp	x2, x1, [x3, #240]
  402750:	ldp	x29, x30, [sp], #16
  402754:	crc32x	w0, w0, x9
  402758:	crc32x	w0, w0, x8
  40275c:	crc32x	w0, w0, x7
  402760:	crc32x	w0, w0, x6
  402764:	crc32x	w0, w0, x5
  402768:	crc32x	w0, w0, x2
  40276c:	crc32x	w0, w0, x1
  402770:	mvn	w0, w0
  402774:	str	w0, [x4, #12]
  402778:	ret

