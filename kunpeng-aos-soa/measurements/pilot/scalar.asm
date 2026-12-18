0000000000401b50 <scalar_aos1>:
  401b50:	stp	x29, x30, [sp, #-16]!
  401b54:	mov	x29, sp
  401b58:	cbz	x1, 401b80 <scalar_aos1+0x30>
  401b5c:	mov	x2, x0
  401b60:	mov	x0, #0x0                   	// #0
  401b64:	add	x3, x2, x1, lsl #5
  401b68:	ldr	w1, [x2], #32
  401b6c:	add	x0, x0, x1
  401b70:	cmp	x3, x2
  401b74:	b.ne	401b68 <scalar_aos1+0x18>  // b.any
  401b78:	ldp	x29, x30, [sp], #16
  401b7c:	ret
  401b80:	mov	x0, #0x0                   	// #0
  401b84:	ldp	x29, x30, [sp], #16
  401b88:	ret

0000000000401b90 <scalar_aos2>:
  401b90:	stp	x29, x30, [sp, #-16]!
  401b94:	mov	x29, sp
  401b98:	cbz	x1, 401bc8 <scalar_aos2+0x38>
  401b9c:	mov	x2, x0
  401ba0:	mov	x0, #0x0                   	// #0
  401ba4:	add	x4, x2, x1, lsl #5
  401ba8:	ldp	w1, w3, [x2]
  401bac:	add	x2, x2, #0x20
  401bb0:	add	x1, x1, x3
  401bb4:	add	x0, x0, x1
  401bb8:	cmp	x4, x2
  401bbc:	b.ne	401ba8 <scalar_aos2+0x18>  // b.any
  401bc0:	ldp	x29, x30, [sp], #16
  401bc4:	ret
  401bc8:	mov	x0, #0x0                   	// #0
  401bcc:	ldp	x29, x30, [sp], #16
  401bd0:	ret

0000000000401be0 <scalar_aos4>:
  401be0:	stp	x29, x30, [sp, #-16]!
  401be4:	mov	x29, sp
  401be8:	cbz	x1, 401c24 <scalar_aos4+0x44>
  401bec:	mov	x2, x0
  401bf0:	mov	x0, #0x0                   	// #0
  401bf4:	add	x6, x2, x1, lsl #5
  401bf8:	ldp	w3, w4, [x2]
  401bfc:	ldp	w1, w5, [x2, #8]
  401c00:	add	x2, x2, #0x20
  401c04:	add	x1, x1, x5
  401c08:	add	x3, x3, x4
  401c0c:	add	x1, x1, x3
  401c10:	add	x0, x0, x1
  401c14:	cmp	x6, x2
  401c18:	b.ne	401bf8 <scalar_aos4+0x18>  // b.any
  401c1c:	ldp	x29, x30, [sp], #16
  401c20:	ret
  401c24:	mov	x0, #0x0                   	// #0
  401c28:	ldp	x29, x30, [sp], #16
  401c2c:	ret

0000000000401c30 <scalar_aos8>:
  401c30:	stp	x29, x30, [sp, #-16]!
  401c34:	mov	x29, sp
  401c38:	cbz	x1, 401c8c <scalar_aos8+0x5c>
  401c3c:	mov	x2, x0
  401c40:	mov	x0, #0x0                   	// #0
  401c44:	add	x10, x2, x1, lsl #5
  401c48:	ldp	w1, w9, [x2]
  401c4c:	ldp	w3, w8, [x2, #8]
  401c50:	ldp	w7, w6, [x2, #16]
  401c54:	ldp	w5, w4, [x2, #24]
  401c58:	add	x2, x2, #0x20
  401c5c:	add	x1, x1, x9
  401c60:	add	x3, x3, x8
  401c64:	add	x1, x1, x7
  401c68:	add	x3, x3, x6
  401c6c:	add	x1, x1, x5
  401c70:	add	x3, x3, x4
  401c74:	add	x1, x1, x3
  401c78:	add	x0, x0, x1
  401c7c:	cmp	x10, x2
  401c80:	b.ne	401c48 <scalar_aos8+0x18>  // b.any
  401c84:	ldp	x29, x30, [sp], #16
  401c88:	ret
  401c8c:	mov	x0, #0x0                   	// #0
  401c90:	ldp	x29, x30, [sp], #16
  401c94:	ret

0000000000401ca0 <scalar_soa1>:
  401ca0:	stp	x29, x30, [sp, #-16]!
  401ca4:	mov	x29, sp
  401ca8:	cbz	x1, 401cd0 <scalar_soa1+0x30>
  401cac:	mov	x2, x0
  401cb0:	mov	x0, #0x0                   	// #0
  401cb4:	add	x3, x2, x1, lsl #2
  401cb8:	ldr	w1, [x2], #4
  401cbc:	add	x0, x0, x1
  401cc0:	cmp	x3, x2
  401cc4:	b.ne	401cb8 <scalar_soa1+0x18>  // b.any
  401cc8:	ldp	x29, x30, [sp], #16
  401ccc:	ret
  401cd0:	mov	x0, #0x0                   	// #0
  401cd4:	ldp	x29, x30, [sp], #16
  401cd8:	ret

0000000000401ce0 <scalar_soa2>:
  401ce0:	stp	x29, x30, [sp, #-16]!
  401ce4:	mov	x29, sp
  401ce8:	cbz	x1, 401d1c <scalar_soa2+0x3c>
  401cec:	mov	x2, x0
  401cf0:	mov	x0, #0x0                   	// #0
  401cf4:	add	x5, x2, x1, lsl #2
  401cf8:	ldr	w4, [x2, x1, lsl #2]
  401cfc:	ldr	w3, [x2]
  401d00:	add	x2, x2, #0x4
  401d04:	add	x3, x3, x4
  401d08:	add	x0, x0, x3
  401d0c:	cmp	x5, x2
  401d10:	b.ne	401cf8 <scalar_soa2+0x18>  // b.any
  401d14:	ldp	x29, x30, [sp], #16
  401d18:	ret
  401d1c:	mov	x0, #0x0                   	// #0
  401d20:	ldp	x29, x30, [sp], #16
  401d24:	ret

0000000000401d30 <scalar_soa4>:
  401d30:	stp	x29, x30, [sp, #-16]!
  401d34:	mov	x29, sp
  401d38:	cbz	x1, 401d88 <scalar_soa4+0x58>
  401d3c:	mov	x7, x0
  401d40:	lsl	x8, x1, #2
  401d44:	lsl	x9, x1, #3
  401d48:	mov	x0, #0x0                   	// #0
  401d4c:	add	x2, x7, x8
  401d50:	neg	x8, x8
  401d54:	add	x7, x7, x9
  401d58:	ldr	w3, [x2, x1, lsl #2]
  401d5c:	ldr	w6, [x2, x9]
  401d60:	ldr	w4, [x2, x8]
  401d64:	ldr	w5, [x2], #4
  401d68:	add	x3, x3, x6
  401d6c:	add	x4, x4, x5
  401d70:	add	x3, x3, x4
  401d74:	add	x0, x0, x3
  401d78:	cmp	x7, x2
  401d7c:	b.ne	401d58 <scalar_soa4+0x28>  // b.any
  401d80:	ldp	x29, x30, [sp], #16
  401d84:	ret
  401d88:	mov	x0, #0x0                   	// #0
  401d8c:	ldp	x29, x30, [sp], #16
  401d90:	ret

0000000000401da0 <scalar_soa8>:
  401da0:	stp	x29, x30, [sp, #-16]!
  401da4:	mov	x29, sp
  401da8:	cbz	x1, 401e28 <scalar_soa8+0x88>
  401dac:	lsl	x6, x1, #2
  401db0:	add	x4, x0, x6
  401db4:	mov	x14, x0
  401db8:	lsl	x7, x1, #3
  401dbc:	add	x5, x4, x1, lsl #4
  401dc0:	mov	x0, #0x0                   	// #0
  401dc4:	neg	x6, x6
  401dc8:	add	x14, x14, x7
  401dcc:	nop
  401dd0:	ldr	w2, [x4, x6]
  401dd4:	ldr	w3, [x4, x1, lsl #2]
  401dd8:	ldr	w12, [x4, x7]
  401ddc:	ldr	w13, [x4]
  401de0:	add	x4, x4, #0x4
  401de4:	ldr	w11, [x5, x6]
  401de8:	ldr	w10, [x5]
  401dec:	ldr	w9, [x5, x1, lsl #2]
  401df0:	ldr	w8, [x5, x7]
  401df4:	add	x5, x5, #0x4
  401df8:	add	x3, x3, x12
  401dfc:	add	x2, x2, x13
  401e00:	add	x2, x2, x11
  401e04:	add	x3, x3, x10
  401e08:	add	x2, x2, x9
  401e0c:	add	x3, x3, x8
  401e10:	add	x2, x2, x3
  401e14:	add	x0, x0, x2
  401e18:	cmp	x14, x4
  401e1c:	b.ne	401dd0 <scalar_soa8+0x30>  // b.any
  401e20:	ldp	x29, x30, [sp], #16
  401e24:	ret
  401e28:	mov	x0, #0x0                   	// #0
  401e2c:	ldp	x29, x30, [sp], #16
  401e30:	ret

