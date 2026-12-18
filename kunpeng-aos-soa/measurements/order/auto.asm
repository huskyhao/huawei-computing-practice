0000000000402c00 <auto_aos8>:
  402c00:	stp	x29, x30, [sp, #-16]!
  402c04:	mov	x29, sp
  402c08:	cbz	x1, 402c48 <auto_aos8+0x48>
  402c0c:	movi	v30.4s, #0x0
  402c10:	add	x1, x0, x1, lsl #5
  402c14:	mov	v29.16b, v30.16b
  402c18:	ldp	q0, q28, [x0], #32
  402c1c:	uaddw	v29.2d, v29.2d, v0.2s
  402c20:	uaddw	v30.2d, v30.2d, v28.2s
  402c24:	uaddw2	v29.2d, v29.2d, v0.4s
  402c28:	uaddw2	v30.2d, v30.2d, v28.4s
  402c2c:	cmp	x1, x0
  402c30:	b.ne	402c18 <auto_aos8+0x18>  // b.any
  402c34:	add	v29.2d, v30.2d, v29.2d
  402c38:	ldp	x29, x30, [sp], #16
  402c3c:	addp	d31, v29.2d
  402c40:	fmov	x0, d31
  402c44:	ret
  402c48:	movi	v31.2d, #0x0
  402c4c:	ldp	x29, x30, [sp], #16
  402c50:	fmov	x0, d31
  402c54:	ret

0000000000402de0 <auto_soa8>:
  402de0:	stp	x29, x30, [sp, #-16]!
  402de4:	mov	x29, sp
  402de8:	cbz	x1, 402e68 <auto_soa8+0x88>
  402dec:	lsl	x6, x1, #2
  402df0:	add	x4, x0, x6
  402df4:	mov	x14, x0
  402df8:	lsl	x7, x1, #3
  402dfc:	add	x5, x4, x1, lsl #4
  402e00:	mov	x0, #0x0                   	// #0
  402e04:	neg	x6, x6
  402e08:	add	x14, x14, x7
  402e0c:	nop
  402e10:	ldr	w2, [x4, x6]
  402e14:	ldr	w3, [x4, x1, lsl #2]
  402e18:	ldr	w12, [x4, x7]
  402e1c:	ldr	w13, [x4]
  402e20:	add	x4, x4, #0x4
  402e24:	ldr	w11, [x5, x6]
  402e28:	ldr	w10, [x5]
  402e2c:	ldr	w9, [x5, x1, lsl #2]
  402e30:	ldr	w8, [x5, x7]
  402e34:	add	x5, x5, #0x4
  402e38:	add	x3, x3, x12
  402e3c:	add	x2, x2, x13
  402e40:	add	x2, x2, x11
  402e44:	add	x3, x3, x10
  402e48:	add	x2, x2, x9
  402e4c:	add	x3, x3, x8
  402e50:	add	x2, x2, x3
  402e54:	add	x0, x0, x2
  402e58:	cmp	x4, x14
  402e5c:	b.ne	402e10 <auto_soa8+0x30>  // b.any
  402e60:	ldp	x29, x30, [sp], #16
  402e64:	ret
  402e68:	mov	x0, #0x0                   	// #0
  402e6c:	ldp	x29, x30, [sp], #16
  402e70:	ret

0000000000402c60 <auto_soa1>:
  402c60:	stp	x29, x30, [sp, #-16]!
  402c64:	mov	x29, sp
  402c68:	cbz	x1, 402cfc <auto_soa1+0x9c>
  402c6c:	sub	x2, x1, #0x1
  402c70:	cmp	x2, #0x2
  402c74:	b.ls	402d0c <auto_soa1+0xac>  // b.plast
  402c78:	lsr	x3, x1, #2
  402c7c:	movi	v31.4s, #0x0
  402c80:	add	x3, x0, x3, lsl #4
  402c84:	mov	x2, x0
  402c88:	ldr	q30, [x2], #16
  402c8c:	uaddw	v31.2d, v31.2d, v30.2s
  402c90:	uaddw2	v31.2d, v31.2d, v30.4s
  402c94:	cmp	x2, x3
  402c98:	b.ne	402c88 <auto_soa1+0x28>  // b.any
  402c9c:	tst	x1, #0x3
  402ca0:	addp	d31, v31.2d
  402ca4:	and	x2, x1, #0xfffffffffffffffc
  402ca8:	b.eq	402cf0 <auto_soa1+0x90>  // b.none
  402cac:	ldr	w4, [x0, x2, lsl #2]
  402cb0:	add	x3, x2, #0x1
  402cb4:	lsl	x5, x2, #2
  402cb8:	fmov	d30, x4
  402cbc:	add	d31, d31, d30
  402cc0:	cmp	x1, x3
  402cc4:	b.ls	402cf0 <auto_soa1+0x90>  // b.plast
  402cc8:	add	x0, x0, x5
  402ccc:	add	x2, x2, #0x2
  402cd0:	ldr	w3, [x0, #4]
  402cd4:	fmov	d30, x3
  402cd8:	add	d31, d31, d30
  402cdc:	cmp	x1, x2
  402ce0:	b.ls	402cf0 <auto_soa1+0x90>  // b.plast
  402ce4:	ldr	w0, [x0, #8]
  402ce8:	fmov	d30, x0
  402cec:	add	d31, d31, d30
  402cf0:	fmov	x0, d31
  402cf4:	ldp	x29, x30, [sp], #16
  402cf8:	ret
  402cfc:	movi	v31.2d, #0x0
  402d00:	ldp	x29, x30, [sp], #16
  402d04:	fmov	x0, d31
  402d08:	ret
  402d0c:	movi	v31.2d, #0x0
  402d10:	mov	x2, #0x0                   	// #0
  402d14:	b	402cac <auto_soa1+0x4c>

