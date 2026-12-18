0000000000401e40 <auto_aos1>:
  401e40:	stp	x29, x30, [sp, #-16]!
  401e44:	mov	x29, sp
  401e48:	cbz	x1, 401e70 <auto_aos1+0x30>
  401e4c:	mov	x2, x0
  401e50:	mov	x0, #0x0                   	// #0
  401e54:	add	x3, x2, x1, lsl #5
  401e58:	ldr	w1, [x2], #32
  401e5c:	add	x0, x0, x1
  401e60:	cmp	x2, x3
  401e64:	b.ne	401e58 <auto_aos1+0x18>  // b.any
  401e68:	ldp	x29, x30, [sp], #16
  401e6c:	ret
  401e70:	mov	x0, #0x0                   	// #0
  401e74:	ldp	x29, x30, [sp], #16
  401e78:	ret

0000000000401e80 <auto_aos2>:
  401e80:	stp	x29, x30, [sp, #-16]!
  401e84:	mov	x29, sp
  401e88:	cbz	x1, 401ee4 <auto_aos2+0x64>
  401e8c:	cmp	x1, #0x1
  401e90:	b.eq	401ef0 <auto_aos2+0x70>  // b.none
  401e94:	movi	v31.4s, #0x0
  401e98:	add	x3, x0, x1, lsl #5
  401e9c:	sub	x2, x1, #0x1
  401ea0:	add	x1, x0, #0x20
  401ea4:	nop
  401ea8:	ldur	d30, [x1, #-32]
  401eac:	add	x1, x1, #0x20
  401eb0:	uaddw	v31.2d, v31.2d, v30.2s
  401eb4:	cmp	x3, x1
  401eb8:	b.ne	401ea8 <auto_aos2+0x28>  // b.any
  401ebc:	addp	d31, v31.2d
  401ec0:	lsl	x1, x2, #5
  401ec4:	ldr	w2, [x0, x1]
  401ec8:	add	x0, x0, x1
  401ecc:	ldp	x29, x30, [sp], #16
  401ed0:	ldr	w0, [x0, #4]
  401ed4:	fmov	x1, d31
  401ed8:	add	x1, x2, x1
  401edc:	add	x0, x0, x1
  401ee0:	ret
  401ee4:	mov	x0, #0x0                   	// #0
  401ee8:	ldp	x29, x30, [sp], #16
  401eec:	ret
  401ef0:	movi	v31.2d, #0x0
  401ef4:	mov	x2, #0x0                   	// #0
  401ef8:	b	401ec0 <auto_aos2+0x40>

0000000000401f00 <auto_aos4>:
  401f00:	stp	x29, x30, [sp, #-16]!
  401f04:	mov	x29, sp
  401f08:	cbz	x1, 401f74 <auto_aos4+0x74>
  401f0c:	cmp	x1, #0x1
  401f10:	b.eq	401f80 <auto_aos4+0x80>  // b.none
  401f14:	movi	v31.4s, #0x0
  401f18:	add	x3, x0, x1, lsl #5
  401f1c:	sub	x2, x1, #0x1
  401f20:	add	x1, x0, #0x20
  401f24:	nop
  401f28:	ldur	q30, [x1, #-32]
  401f2c:	add	x1, x1, #0x20
  401f30:	uaddw	v31.2d, v31.2d, v30.2s
  401f34:	uaddw2	v31.2d, v31.2d, v30.4s
  401f38:	cmp	x3, x1
  401f3c:	b.ne	401f28 <auto_aos4+0x28>  // b.any
  401f40:	addp	d31, v31.2d
  401f44:	lsl	x1, x2, #5
  401f48:	ldr	w2, [x0, x1]
  401f4c:	add	x0, x0, x1
  401f50:	fmov	x4, d31
  401f54:	ldp	w1, w3, [x0, #8]
  401f58:	ldr	w0, [x0, #4]
  401f5c:	ldp	x29, x30, [sp], #16
  401f60:	add	x2, x2, x4
  401f64:	add	x2, x2, x3
  401f68:	add	x0, x1, x0
  401f6c:	add	x0, x0, x2
  401f70:	ret
  401f74:	mov	x0, #0x0                   	// #0
  401f78:	ldp	x29, x30, [sp], #16
  401f7c:	ret
  401f80:	movi	v31.2d, #0x0
  401f84:	mov	x2, #0x0                   	// #0
  401f88:	b	401f44 <auto_aos4+0x44>

0000000000401f90 <auto_aos8>:
  401f90:	stp	x29, x30, [sp, #-16]!
  401f94:	mov	x29, sp
  401f98:	cbz	x1, 401fd8 <auto_aos8+0x48>
  401f9c:	movi	v30.4s, #0x0
  401fa0:	add	x1, x0, x1, lsl #5
  401fa4:	mov	v29.16b, v30.16b
  401fa8:	ldp	q0, q28, [x0], #32
  401fac:	uaddw	v29.2d, v29.2d, v0.2s
  401fb0:	uaddw	v30.2d, v30.2d, v28.2s
  401fb4:	uaddw2	v29.2d, v29.2d, v0.4s
  401fb8:	uaddw2	v30.2d, v30.2d, v28.4s
  401fbc:	cmp	x1, x0
  401fc0:	b.ne	401fa8 <auto_aos8+0x18>  // b.any
  401fc4:	add	v29.2d, v30.2d, v29.2d
  401fc8:	ldp	x29, x30, [sp], #16
  401fcc:	addp	d31, v29.2d
  401fd0:	fmov	x0, d31
  401fd4:	ret
  401fd8:	movi	v31.2d, #0x0
  401fdc:	ldp	x29, x30, [sp], #16
  401fe0:	fmov	x0, d31
  401fe4:	ret

0000000000401ff0 <auto_soa1>:
  401ff0:	stp	x29, x30, [sp, #-16]!
  401ff4:	mov	x29, sp
  401ff8:	cbz	x1, 40208c <auto_soa1+0x9c>
  401ffc:	sub	x2, x1, #0x1
  402000:	cmp	x2, #0x2
  402004:	b.ls	40209c <auto_soa1+0xac>  // b.plast
  402008:	lsr	x3, x1, #2
  40200c:	movi	v31.4s, #0x0
  402010:	add	x3, x0, x3, lsl #4
  402014:	mov	x2, x0
  402018:	ldr	q30, [x2], #16
  40201c:	uaddw	v31.2d, v31.2d, v30.2s
  402020:	uaddw2	v31.2d, v31.2d, v30.4s
  402024:	cmp	x2, x3
  402028:	b.ne	402018 <auto_soa1+0x28>  // b.any
  40202c:	tst	x1, #0x3
  402030:	addp	d31, v31.2d
  402034:	and	x2, x1, #0xfffffffffffffffc
  402038:	b.eq	402080 <auto_soa1+0x90>  // b.none
  40203c:	ldr	w4, [x0, x2, lsl #2]
  402040:	add	x3, x2, #0x1
  402044:	lsl	x5, x2, #2
  402048:	fmov	d30, x4
  40204c:	add	d31, d31, d30
  402050:	cmp	x1, x3
  402054:	b.ls	402080 <auto_soa1+0x90>  // b.plast
  402058:	add	x0, x0, x5
  40205c:	add	x2, x2, #0x2
  402060:	ldr	w3, [x0, #4]
  402064:	fmov	d30, x3
  402068:	add	d31, d31, d30
  40206c:	cmp	x1, x2
  402070:	b.ls	402080 <auto_soa1+0x90>  // b.plast
  402074:	ldr	w0, [x0, #8]
  402078:	fmov	d30, x0
  40207c:	add	d31, d31, d30
  402080:	fmov	x0, d31
  402084:	ldp	x29, x30, [sp], #16
  402088:	ret
  40208c:	movi	v31.2d, #0x0
  402090:	ldp	x29, x30, [sp], #16
  402094:	fmov	x0, d31
  402098:	ret
  40209c:	movi	v31.2d, #0x0
  4020a0:	mov	x2, #0x0                   	// #0
  4020a4:	b	40203c <auto_soa1+0x4c>

00000000004020b0 <auto_soa2>:
  4020b0:	stp	x29, x30, [sp, #-16]!
  4020b4:	mov	x29, sp
  4020b8:	cbz	x1, 4020ec <auto_soa2+0x3c>
  4020bc:	mov	x2, x0
  4020c0:	mov	x0, #0x0                   	// #0
  4020c4:	add	x5, x2, x1, lsl #2
  4020c8:	ldr	w4, [x2, x1, lsl #2]
  4020cc:	ldr	w3, [x2]
  4020d0:	add	x2, x2, #0x4
  4020d4:	add	x3, x3, x4
  4020d8:	add	x0, x0, x3
  4020dc:	cmp	x2, x5
  4020e0:	b.ne	4020c8 <auto_soa2+0x18>  // b.any
  4020e4:	ldp	x29, x30, [sp], #16
  4020e8:	ret
  4020ec:	mov	x0, #0x0                   	// #0
  4020f0:	ldp	x29, x30, [sp], #16
  4020f4:	ret

0000000000402100 <auto_soa4>:
  402100:	stp	x29, x30, [sp, #-16]!
  402104:	mov	x29, sp
  402108:	cbz	x1, 402158 <auto_soa4+0x58>
  40210c:	mov	x7, x0
  402110:	lsl	x8, x1, #2
  402114:	lsl	x9, x1, #3
  402118:	mov	x0, #0x0                   	// #0
  40211c:	add	x2, x7, x8
  402120:	neg	x8, x8
  402124:	add	x7, x7, x9
  402128:	ldr	w3, [x2, x1, lsl #2]
  40212c:	ldr	w6, [x2, x9]
  402130:	ldr	w4, [x2, x8]
  402134:	ldr	w5, [x2], #4
  402138:	add	x3, x3, x6
  40213c:	add	x4, x4, x5
  402140:	add	x3, x3, x4
  402144:	add	x0, x0, x3
  402148:	cmp	x7, x2
  40214c:	b.ne	402128 <auto_soa4+0x28>  // b.any
  402150:	ldp	x29, x30, [sp], #16
  402154:	ret
  402158:	mov	x0, #0x0                   	// #0
  40215c:	ldp	x29, x30, [sp], #16
  402160:	ret

0000000000402170 <auto_soa8>:
  402170:	stp	x29, x30, [sp, #-16]!
  402174:	mov	x29, sp
  402178:	cbz	x1, 4021f8 <auto_soa8+0x88>
  40217c:	lsl	x6, x1, #2
  402180:	add	x4, x0, x6
  402184:	mov	x14, x0
  402188:	lsl	x7, x1, #3
  40218c:	add	x5, x4, x1, lsl #4
  402190:	mov	x0, #0x0                   	// #0
  402194:	neg	x6, x6
  402198:	add	x14, x14, x7
  40219c:	nop
  4021a0:	ldr	w2, [x4, x6]
  4021a4:	ldr	w3, [x4, x1, lsl #2]
  4021a8:	ldr	w12, [x4, x7]
  4021ac:	ldr	w13, [x4]
  4021b0:	add	x4, x4, #0x4
  4021b4:	ldr	w11, [x5, x6]
  4021b8:	ldr	w10, [x5]
  4021bc:	ldr	w9, [x5, x1, lsl #2]
  4021c0:	ldr	w8, [x5, x7]
  4021c4:	add	x5, x5, #0x4
  4021c8:	add	x3, x3, x12
  4021cc:	add	x2, x2, x13
  4021d0:	add	x2, x2, x11
  4021d4:	add	x3, x3, x10
  4021d8:	add	x2, x2, x9
  4021dc:	add	x3, x3, x8
  4021e0:	add	x2, x2, x3
  4021e4:	add	x0, x0, x2
  4021e8:	cmp	x4, x14
  4021ec:	b.ne	4021a0 <auto_soa8+0x30>  // b.any
  4021f0:	ldp	x29, x30, [sp], #16
  4021f4:	ret
  4021f8:	mov	x0, #0x0                   	// #0
  4021fc:	ldp	x29, x30, [sp], #16
  402200:	ret

