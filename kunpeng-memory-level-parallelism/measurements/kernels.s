	.arch armv8-a
	.file	"bench.c"
	.text
	.align	2
	.p2align 4,,15
	.type	chase1, %function
chase1:
.LFB26:
	.cfi_startproc
	stp	x29, x30, [sp, -16]!
	.cfi_def_cfa_offset 16
	.cfi_offset 29, -16
	.cfi_offset 30, -8
	mov	x29, sp
	ldr	w1, [x1]
	cbz	x2, .L2
	mov	x3, 0
	.p2align 3,,7
.L3:
	add	x3, x3, 1
	ubfiz	x1, x1, 7, 32
	ldr	w1, [x0, x1]
	cmp	x2, x3
	bne	.L3
.L2:
	uxtw	x0, w1
	ldp	x29, x30, [sp], 16
	.cfi_restore 30
	.cfi_restore 29
	.cfi_def_cfa_offset 0
	ret
	.cfi_endproc
.LFE26:
	.size	chase1, .-chase1
	.align	2
	.p2align 4,,15
	.type	chase2, %function
chase2:
.LFB27:
	.cfi_startproc
	stp	x29, x30, [sp, -16]!
	.cfi_def_cfa_offset 16
	.cfi_offset 29, -16
	.cfi_offset 30, -8
	mov	x29, sp
	ldp	w1, w3, [x1]
	cbz	x2, .L11
	mov	x4, 0
	.p2align 3,,7
.L12:
	add	x4, x4, 1
	ubfiz	x1, x1, 7, 32
	ubfiz	x3, x3, 7, 32
	ldr	w1, [x0, x1]
	ldr	w3, [x0, x3]
	cmp	x2, x4
	bne	.L12
.L11:
	uxtw	x1, w1
	ldp	x29, x30, [sp], 16
	.cfi_restore 30
	.cfi_restore 29
	.cfi_def_cfa_offset 0
	add	x0, x1, w3, uxtw 1
	ret
	.cfi_endproc
.LFE27:
	.size	chase2, .-chase2
	.align	2
	.p2align 4,,15
	.type	chase4, %function
chase4:
.LFB28:
	.cfi_startproc
	stp	x29, x30, [sp, -16]!
	.cfi_def_cfa_offset 16
	.cfi_offset 29, -16
	.cfi_offset 30, -8
	mov	x29, sp
	ldp	w5, w4, [x1]
	ldp	w3, w1, [x1, 8]
	cbz	x2, .L19
	mov	x6, 0
	.p2align 3,,7
.L20:
	add	x6, x6, 1
	ubfiz	x5, x5, 7, 32
	ubfiz	x4, x4, 7, 32
	ubfiz	x3, x3, 7, 32
	ubfiz	x1, x1, 7, 32
	ldr	w5, [x0, x5]
	ldr	w4, [x0, x4]
	ldr	w3, [x0, x3]
	ldr	w1, [x0, x1]
	cmp	x2, x6
	bne	.L20
.L19:
	mov	w0, 3
	ubfiz	x4, x4, 1, 32
	uxtw	x5, w5
	ldp	x29, x30, [sp], 16
	.cfi_restore 30
	.cfi_restore 29
	.cfi_def_cfa_offset 0
	umaddl	x0, w3, w0, x4
	add	x1, x5, w1, uxtw 2
	add	x0, x0, x1
	ret
	.cfi_endproc
.LFE28:
	.size	chase4, .-chase4
	.align	2
	.p2align 4,,15
	.type	chase8, %function
chase8:
.LFB29:
	.cfi_startproc
	stp	x29, x30, [sp, -16]!
	.cfi_def_cfa_offset 16
	.cfi_offset 29, -16
	.cfi_offset 30, -8
	mov	x29, sp
	ldp	w3, w9, [x1]
	ldp	w7, w8, [x1, 8]
	ldp	w5, w6, [x1, 16]
	ldp	w4, w1, [x1, 24]
	cbz	x2, .L27
	mov	x10, 0
	.p2align 3,,7
.L28:
	add	x10, x10, 1
	ubfiz	x3, x3, 7, 32
	ubfiz	x9, x9, 7, 32
	ubfiz	x7, x7, 7, 32
	ubfiz	x8, x8, 7, 32
	ubfiz	x5, x5, 7, 32
	ubfiz	x6, x6, 7, 32
	ubfiz	x4, x4, 7, 32
	ubfiz	x1, x1, 7, 32
	ldr	w3, [x0, x3]
	ldr	w9, [x0, x9]
	ldr	w7, [x0, x7]
	ldr	w8, [x0, x8]
	ldr	w5, [x0, x5]
	ldr	w6, [x0, x6]
	ldr	w4, [x0, x4]
	ldr	w1, [x0, x1]
	cmp	x2, x10
	bne	.L28
.L27:
	mov	w0, 3
	mov	w10, 5
	ubfiz	x9, x9, 1, 32
	ubfiz	x8, x8, 2, 32
	umaddl	x7, w7, w0, x9
	mov	w2, 7
	mov	w0, 6
	ldp	x29, x30, [sp], 16
	.cfi_restore 30
	.cfi_restore 29
	.cfi_def_cfa_offset 0
	umaddl	x5, w5, w10, x8
	umaddl	x6, w6, w0, x7
	add	x0, x6, w1, uxtw 3
	umaddl	x4, w4, w2, x5
	add	x3, x4, w3, uxtw
	add	x0, x0, x3
	ret
	.cfi_endproc
.LFE29:
	.size	chase8, .-chase8
	.align	2
	.p2align 4,,15
	.type	chase16, %function
chase16:
.LFB30:
	.cfi_startproc
	stp	x29, x30, [sp, -32]!
	.cfi_def_cfa_offset 32
	.cfi_offset 29, -32
	.cfi_offset 30, -24
	mov	x29, sp
	stp	x19, x20, [sp, 16]
	.cfi_offset 19, -16
	.cfi_offset 20, -8
	ldp	w3, w11, [x1]
	ldp	w10, w18, [x1, 8]
	ldp	w9, w8, [x1, 16]
	ldp	w17, w16, [x1, 24]
	ldp	w6, w7, [x1, 32]
	ldp	w4, w5, [x1, 40]
	ldp	w14, w15, [x1, 48]
	ldp	w13, w12, [x1, 56]
	cbz	x2, .L35
	mov	x1, 0
	.p2align 3,,7
.L36:
	add	x1, x1, 1
	ubfiz	x3, x3, 7, 32
	ubfiz	x11, x11, 7, 32
	ubfiz	x10, x10, 7, 32
	ubfiz	x18, x18, 7, 32
	ubfiz	x9, x9, 7, 32
	ubfiz	x8, x8, 7, 32
	ubfiz	x17, x17, 7, 32
	ubfiz	x16, x16, 7, 32
	ubfiz	x6, x6, 7, 32
	ubfiz	x7, x7, 7, 32
	ubfiz	x4, x4, 7, 32
	ubfiz	x5, x5, 7, 32
	ubfiz	x14, x14, 7, 32
	ubfiz	x15, x15, 7, 32
	ubfiz	x13, x13, 7, 32
	ubfiz	x12, x12, 7, 32
	ldr	w3, [x0, x3]
	ldr	w11, [x0, x11]
	ldr	w10, [x0, x10]
	ldr	w18, [x0, x18]
	ldr	w9, [x0, x9]
	ldr	w8, [x0, x8]
	ldr	w17, [x0, x17]
	ldr	w16, [x0, x16]
	ldr	w6, [x0, x6]
	ldr	w7, [x0, x7]
	ldr	w4, [x0, x4]
	ldr	w5, [x0, x5]
	ldr	w14, [x0, x14]
	ldr	w15, [x0, x15]
	ldr	w13, [x0, x13]
	ldr	w12, [x0, x12]
	cmp	x2, x1
	bne	.L36
.L35:
	mov	w1, 3
	ubfiz	x11, x11, 1, 32
	mov	w0, 6
	mov	w30, 9
	umaddl	x10, w10, w1, x11
	mov	w1, 5
	ubfiz	x18, x18, 2, 32
	mov	w11, 11
	umaddl	x9, w9, w1, x18
	mov	w20, 7
	mov	w19, 10
	mov	w1, 13
	mov	w18, 12
	mov	w2, 14
	umaddl	x8, w8, w0, x10
	mov	w0, 15
	umaddl	x17, w17, w20, x9
	add	x16, x17, w16, uxtw 3
	umaddl	x7, w7, w19, x16
	ldp	x19, x20, [sp, 16]
	umaddl	x6, w6, w30, x8
	ldp	x29, x30, [sp], 32
	.cfi_restore 30
	.cfi_restore 29
	.cfi_restore 19
	.cfi_restore 20
	.cfi_def_cfa_offset 0
	umaddl	x5, w5, w18, x7
	umaddl	x4, w4, w11, x6
	umaddl	x15, w15, w2, x5
	add	x3, x15, w3, uxtw
	umaddl	x14, w14, w1, x4
	umaddl	x13, w13, w0, x14
	add	x0, x13, w12, uxtw 4
	add	x0, x0, x3
	ret
	.cfi_endproc
.LFE30:
	.size	chase16, .-chase16
	.section	.rodata.str1.8,"aMS",@progbits,1
	.align	3
.LC0:
	.string	"src/bench.c"
	.align	3
.LC1:
	.string	"clock_gettime(CLOCK_MONOTONIC_RAW,&t)==0"
	.text
	.align	2
	.p2align 4,,15
	.type	ns.part.0, %function
ns.part.0:
.LFB32:
	.cfi_startproc
	adrp	x3, .LANCHOR0
	adrp	x1, .LC0
	adrp	x0, .LC1
	stp	x29, x30, [sp, -16]!
	.cfi_def_cfa_offset 16
	.cfi_offset 29, -16
	.cfi_offset 30, -8
	add	x3, x3, :lo12:.LANCHOR0
	mov	x29, sp
	add	x1, x1, :lo12:.LC0
	add	x0, x0, :lo12:.LC1
	mov	w2, 21
	bl	__assert_fail
	.cfi_endproc
.LFE32:
	.size	ns.part.0, .-ns.part.0
	.align	2
	.p2align 4,,15
	.type	ns, %function
ns:
.LFB24:
	.cfi_startproc
	stp	x29, x30, [sp, -32]!
	.cfi_def_cfa_offset 32
	.cfi_offset 29, -32
	.cfi_offset 30, -24
	mov	w0, 4
	mov	x29, sp
	add	x1, sp, 16
	bl	clock_gettime
	cbnz	w0, .L47
	mov	x0, 51712
	ldp	x2, x1, [sp, 16]
	ldp	x29, x30, [sp], 32
	.cfi_remember_state
	.cfi_restore 30
	.cfi_restore 29
	.cfi_def_cfa_offset 0
	movk	x0, 0x3b9a, lsl 16
	madd	x0, x2, x0, x1
	ret
.L47:
	.cfi_restore_state
	bl	ns.part.0
	.cfi_endproc
.LFE24:
	.size	ns, .-ns
	.section	.rodata.str1.8
	.align	3
.LC2:
	.string	"pages && status"
	.align	3
.LC3:
	.string	"move_pages query"
	.align	3
.LC4:
	.string	"page %zu on %d, expected %d\n"
	.text
	.align	2
	.p2align 4,,15
	.type	verify_pages.constprop.0, %function
verify_pages.constprop.0:
.LFB34:
	.cfi_startproc
	stp	x29, x30, [sp, -48]!
	.cfi_def_cfa_offset 48
	.cfi_offset 29, -48
	.cfi_offset 30, -40
	mov	x29, sp
	stp	x19, x20, [sp, 16]
	.cfi_offset 19, -32
	.cfi_offset 20, -24
	lsr	x20, x1, 12
	mov	x19, x0
	lsl	x0, x20, 3
	stp	x21, x22, [sp, 32]
	.cfi_offset 21, -16
	.cfi_offset 22, -8
	bl	malloc
	mov	x22, x0
	lsl	x0, x20, 2
	bl	malloc
	cmp	x22, 0
	ccmp	x0, 0, 4, ne
	beq	.L49
	mov	x21, x0
	cbz	x20, .L63
	add	x2, x19, x20, lsl 12
	mov	x3, x19
	mov	x1, x22
	.p2align 3,,7
.L52:
	str	x3, [x1], 8
	add	x3, x3, 4096
	cmp	x3, x2
	bne	.L52
	mov	x2, x20
	mov	w6, 0
	mov	x5, x21
	mov	x4, 0
	mov	x3, x22
	mov	w1, 0
	mov	x0, 239
	bl	syscall
	mov	x2, 0
	tbnz	x0, #63, .L55
	.p2align 3,,7
.L53:
	ldr	w3, [x21, x2, lsl 2]
	cbnz	w3, .L64
	add	x2, x2, 1
	cmp	x20, x2
	bne	.L53
.L56:
	mov	x0, x21
	bl	free
	ldp	x19, x20, [sp, 16]
	mov	x0, x22
	ldp	x21, x22, [sp, 32]
	ldp	x29, x30, [sp], 48
	.cfi_remember_state
	.cfi_restore 30
	.cfi_restore 29
	.cfi_restore 21
	.cfi_restore 22
	.cfi_restore 19
	.cfi_restore 20
	.cfi_def_cfa_offset 0
	b	free
.L63:
	.cfi_restore_state
	mov	x5, x0
	mov	w6, 0
	mov	x4, 0
	mov	x3, x22
	mov	x2, 0
	mov	w1, 0
	mov	x0, 239
	bl	syscall
	tbz	x0, #63, .L56
.L55:
	adrp	x0, .LC3
	add	x0, x0, :lo12:.LC3
	bl	perror
	mov	w0, 3
	bl	exit
.L64:
	adrp	x1, .LC4
	adrp	x0, stderr
	mov	w4, 0
	ldr	x0, [x0, #:lo12:stderr]
	add	x1, x1, :lo12:.LC4
	bl	fprintf
	mov	w0, 4
	bl	exit
.L49:
	adrp	x3, .LANCHOR0
	adrp	x1, .LC0
	adrp	x0, .LC2
	add	x3, x3, :lo12:.LANCHOR0
	add	x1, x1, :lo12:.LC0
	add	x0, x0, :lo12:.LC2
	add	x3, x3, 8
	mov	w2, 26
	bl	__assert_fail
	.cfi_endproc
.LFE34:
	.size	verify_pages.constprop.0, .-verify_pages.constprop.0
	.section	.rodata.str1.8
	.align	3
.LC5:
	.string	"usage: bench MiB chains target_seconds\n"
	.align	3
.LC6:
	.string	"nodes!=MAP_FAILED && sysconf(_SC_PAGESIZE)==4096"
	.align	3
.LC7:
	.string	"madvise(nodes,bytes,MADV_NOHUGEPAGE)==0"
	.align	3
.LC8:
	.string	"order"
	.align	3
.LC9:
	.string	"fn && fn(nodes,heads,length)==expected"
	.align	3
.LC10:
	.string	"answer==expected"
	.align	3
.LC11:
	.string	"getrusage(RUSAGE_SELF,&before)==0"
	.align	3
.LC12:
	.string	"getrusage(RUSAGE_SELF,&after)==0"
	.align	3
.LC13:
	.string	"answer==expected && cpu_before==4 && cpu_after==4"
	.align	3
.LC14:
	.ascii	"{\"mib\":%u,\"chains\":%u,\"passes\":%lu,\"l"
	.string	"oads\":%lu,\"elapsed_ns\":%lu,\"ns_per_load\":%.9f,\"cpu_before\":%d,\"cpu_after\":%d,\"minor_faults\":%ld,\"major_faults\":%ld,\"voluntary_switches\":%ld,\"involuntary_switches\":%ld,\"pages_per_check\":%zu,\"page_checks\":2,\"numa_node\":0,\"node_bytes\":128,\"checksum_ok\":true}\n"
	.section	.text.startup,"ax",@progbits
	.align	2
	.p2align 4,,15
	.global	main
	.type	main, %function
main:
.LFB31:
	.cfi_startproc
	sub	sp, sp, #544
	.cfi_def_cfa_offset 544
	stp	x29, x30, [sp, 48]
	.cfi_offset 29, -496
	.cfi_offset 30, -488
	add	x29, sp, 48
	stp	x23, x24, [sp, 96]
	cmp	w0, 4
	.cfi_offset 23, -448
	.cfi_offset 24, -440
	bne	.L109
	stp	x19, x20, [sp, 64]
	.cfi_offset 20, -472
	.cfi_offset 19, -480
	mov	x19, x1
	mov	w2, 10
	mov	x1, 0
	stp	x21, x22, [sp, 80]
	.cfi_offset 22, -456
	.cfi_offset 21, -464
	stp	d14, d15, [sp, 144]
	.cfi_offset 79, -392
	.cfi_offset 78, -400
	ldr	x0, [x19, 8]
	bl	__isoc23_strtoul
	mov	x21, x0
	ldr	x0, [x19, 16]
	mov	w2, 10
	mov	x1, 0
	str	x21, [sp, 176]
	bl	__isoc23_strtoul
	mov	x20, x0
	ldr	x0, [x19, 24]
	mov	x1, 0
	str	x20, [sp, 168]
	bl	strtod
	sub	w0, w21, #1
	fmov	d15, d0
	cmp	w0, 255
	bhi	.L106
	adrp	x0, .LC15
	ldr	d31, [x0, #:lo12:.LC15]
	fcmpe	d0, d31
	bmi	.L106
	fmov	d31, 2.0e+0
	fcmpe	d0, d31
	bgt	.L106
	ldr	x2, [sp, 168]
	stp	x25, x26, [sp, 112]
	.cfi_offset 26, -424
	.cfi_offset 25, -432
	sub	w0, w2, #1
	mov	w26, w2
	cmp	w0, 15
	bhi	.L107
	mov	x1, -32908
	stp	x27, x28, [sp, 128]
	.cfi_offset 28, -408
	.cfi_offset 27, -416
	asr	x0, x1, x0
	tbnz	x0, 0, .L108
	ldr	x0, [sp, 176]
	and	x25, x2, 4294967295
	ubfiz	x1, x0, 20, 32
	ubfiz	x19, x0, 13, 32
	mov	x5, 0
	mov	w4, -1
	mov	w3, 34
	str	x1, [sp, 184]
	mov	w2, 3
	udiv	x23, x19, x25
	mov	x0, 0
	bl	mmap
	mov	x22, x0
	cmn	x0, #1
	beq	.L72
	mov	w0, 30
	bl	sysconf
	cmp	x0, 4096
	bne	.L72
	ldr	x1, [sp, 184]
	mov	w2, 15
	mov	x0, x22
	bl	madvise
	cbnz	w0, .L110
	lsl	x0, x19, 2
	bl	malloc
	mov	x24, x0
	cbz	x0, .L74
	mov	x0, 0
	cbz	x19, .L77
	.p2align 3,,7
.L75:
	str	w0, [x24, x0, lsl 2]
	add	x0, x0, 1
	cmp	x19, x0
	bne	.L75
.L77:
	mov	x9, 31765
	mov	x7, 58809
	mov	x6, 4587
	movk	x9, 0x7f4a, lsl 16
	movk	x7, 0x1ce4, lsl 16
	movk	x6, 0x1331, lsl 16
	movk	x9, 0x79b9, lsl 32
	movk	x7, 0x476d, lsl 32
	movk	x6, 0x49bb, lsl 32
	sub	x1, x19, #1
	mov	x3, 731
	movk	x9, 0x9e37, lsl 48
	movk	x7, 0xbf58, lsl 48
	movk	x6, 0x94d0, lsl 48
	.p2align 3,,7
.L76:
	add	x3, x3, x9
	add	x4, x1, 1
	ldr	w5, [x24, x1, lsl 2]
	eor	x0, x3, x3, lsr 30
	mul	x0, x0, x7
	eor	x0, x0, x0, lsr 27
	mul	x0, x0, x6
	eor	x0, x0, x0, lsr 31
	udiv	x2, x0, x4
	msub	x0, x2, x4, x0
	ldr	w2, [x24, x0, lsl 2]
	str	w2, [x24, x1, lsl 2]
	str	w5, [x24, x0, lsl 2]
	subs	x1, x1, #1
	bne	.L76
	mov	x4, 0
	mov	w6, 0
	mov	x0, x24
	lsl	x7, x23, 2
	add	x5, sp, 192
	.p2align 3,,7
.L80:
	ldr	w1, [x0]
	str	w1, [x5]
	cmp	x19, x25
	bcc	.L78
	mov	x2, 0
	b	.L79
	.p2align 2,,3
.L111:
	ldr	w1, [x0, x2, lsl 2]
.L79:
	add	x2, x2, 1
	ubfiz	x3, x1, 7, 32
	udiv	x1, x2, x23
	msub	x1, x1, x23, x2
	add	x1, x1, x4
	ldr	w1, [x24, x1, lsl 2]
	str	w1, [x22, x3]
	cmp	x2, x23
	bcc	.L111
.L78:
	add	w6, w6, 1
	add	x0, x0, x7
	add	x5, x5, 4
	add	x4, x4, x23
	cmp	w26, w6
	bhi	.L80
	ldr	x2, [sp, 168]
	ldr	w25, [sp, 192]
	cmp	w2, 1
	beq	.L94
	ldr	w0, [sp, 196]
	add	x25, x25, w0, uxtw 1
	cmp	w2, 2
	beq	.L95
	ldr	w0, [sp, 200]
	mov	w1, 3
	umaddl	x0, w0, w1, x25
	cmp	w2, 3
	beq	.L82
	ldr	w25, [sp, 204]
	add	x25, x0, w25, uxtw 2
	cmp	w2, 4
	beq	.L96
	ldr	w1, [sp, 208]
	mov	w0, 5
	umaddl	x25, w1, w0, x25
	cmp	w2, 5
	beq	.L83
	ldr	w1, [sp, 212]
	mov	w0, 6
	umaddl	x25, w1, w0, x25
	cmp	w2, 6
	beq	.L83
	ldr	w1, [sp, 216]
	mov	w0, 7
	umaddl	x25, w1, w0, x25
	cmp	w2, 7
	beq	.L83
	ldr	w0, [sp, 220]
	add	x25, x25, w0, uxtw 3
	cmp	w2, 8
	beq	.L97
	ldr	w1, [sp, 224]
	mov	w0, 9
	umaddl	x25, w1, w0, x25
	cmp	w2, 9
	beq	.L83
	ldr	w1, [sp, 228]
	mov	w0, 10
	umaddl	x25, w1, w0, x25
	cmp	w2, 10
	beq	.L83
	ldr	w1, [sp, 232]
	mov	w0, 11
	umaddl	x25, w1, w0, x25
	cmp	w2, 11
	beq	.L83
	ldr	w1, [sp, 236]
	mov	w0, 12
	umaddl	x25, w1, w0, x25
	cmp	w2, 12
	beq	.L83
	ldr	w1, [sp, 240]
	mov	w0, 13
	umaddl	x25, w1, w0, x25
	cmp	w2, 13
	beq	.L83
	ldr	w1, [sp, 244]
	mov	w0, 14
	umaddl	x25, w1, w0, x25
	cmp	w2, 14
	beq	.L83
	ldr	w1, [sp, 248]
	mov	w0, 15
	umaddl	x25, w1, w0, x25
	cmp	w2, 16
	bne	.L82
	ldr	w0, [sp, 252]
	add	x25, x25, w0, uxtw 4
.L83:
	ldr	w0, [sp, 168]
	cmp	w0, 16
	bne	.L82
	adrp	x27, chase16
	add	x0, x27, :lo12:chase16
	str	x0, [sp, 160]
.L81:
	ldr	x3, [sp, 160]
	mov	x2, x23
	add	x1, sp, 192
	mov	x0, x22
	blr	x3
	cmp	x0, x25
	bne	.L82
	mov	x0, x24
	mov	x28, 51712
	mov	x24, 1
	bl	free
	ldr	x1, [sp, 184]
	mov	x0, x22
	movk	x28, 0x3b9a, lsl 16
	bl	verify_pages.constprop.0
	mov	x0, 225833675390976
	movk	x0, 0x41cd, lsl 48
	fmov	d14, x0
	b	.L89
	.p2align 2,,3
.L113:
	ubfiz	x24, x24, 1, 32
.L89:
	add	x1, sp, 400
	mov	w0, 4
	bl	clock_gettime
	cbnz	w0, .L86
	mul	x26, x24, x23
	ldr	x3, [sp, 160]
	add	x1, sp, 192
	ldp	x4, x27, [sp, 400]
	mov	x0, x22
	mul	x20, x4, x28
	mov	x2, x26
	blr	x3
	mov	x21, x0
	add	x1, sp, 256
	mov	w0, 4
	bl	clock_gettime
	cbnz	w0, .L86
	ldp	x2, x1, [sp, 256]
	mul	x2, x2, x28
	sub	x1, x1, x20
	sub	x2, x2, x27
	add	x1, x1, x2
	cmp	x21, x25
	bne	.L112
	fmul	d31, d15, d14
	cmp	x24, 4095
	fcvtzu	x2, d31
	ccmp	x2, x1, 0, ls
	bhi	.L113
	add	x1, sp, 256
	bl	getrusage
	cbnz	w0, .L114
	bl	sched_getcpu
	mov	w28, w0
	bl	ns
	ldr	x3, [sp, 160]
	mov	x2, x26
	add	x1, sp, 192
	mov	x23, x0
	mov	x0, x22
	blr	x3
	str	x0, [sp, 160]
	bl	ns
	sub	x26, x0, x23
	bl	sched_getcpu
	mov	w27, w0
	add	x1, sp, 400
	mov	w0, 0
	bl	getrusage
	ldr	x2, [sp, 160]
	mov	w23, w0
	cbnz	w0, .L115
	cmp	x2, x25
	ccmp	w28, 4, 0, eq
	ccmp	w27, 4, 0, eq
	bne	.L116
	ldr	x20, [sp, 184]
	mov	x0, x22
	mov	x1, x20
	bl	verify_pages.constprop.0
	mul	x4, x24, x19
	ucvtf	d0, x26
	ldr	x9, [sp, 528]
	ldr	x10, [sp, 536]
	mov	w7, 4
	lsr	x6, x20, 12
	ldr	w1, [sp, 176]
	adrp	x0, .LC14
	ldp	x15, x16, [sp, 320]
	ldp	x13, x14, [sp, 384]
	mov	x5, x26
	ldp	x11, x12, [sp, 464]
	scvtf	d31, x4
	sub	x12, x12, x16
	sub	x11, x11, x15
	ldr	w2, [sp, 168]
	sub	x10, x10, x14
	sub	x9, x9, x13
	mov	x3, x24
	str	x6, [sp, 32]
	add	x0, x0, :lo12:.LC14
	mov	w6, w7
	stp	x11, x12, [sp]
	stp	x9, x10, [sp, 16]
	fdiv	d0, d0, d31
	bl	printf
	mov	x1, x20
	mov	x0, x22
	bl	munmap
	ldp	x19, x20, [sp, 64]
	.cfi_restore 20
	.cfi_restore 19
	ldp	x21, x22, [sp, 80]
	.cfi_restore 22
	.cfi_restore 21
	ldp	x25, x26, [sp, 112]
	.cfi_restore 26
	.cfi_restore 25
	ldp	d14, d15, [sp, 144]
	.cfi_restore 79
	.cfi_restore 78
	ldp	x27, x28, [sp, 128]
	.cfi_restore 28
	.cfi_restore 27
	b	.L65
.L106:
	.cfi_offset 19, -480
	.cfi_offset 20, -472
	.cfi_offset 21, -464
	.cfi_offset 22, -456
	.cfi_offset 78, -400
	.cfi_offset 79, -392
	ldp	d14, d15, [sp, 144]
	.cfi_restore 79
	.cfi_restore 78
	ldp	x19, x20, [sp, 64]
	.cfi_restore 20
	.cfi_restore 19
	ldp	x21, x22, [sp, 80]
	.cfi_restore 22
	.cfi_restore 21
.L67:
	mov	w23, 2
.L65:
	mov	w0, w23
	ldp	x29, x30, [sp, 48]
	ldp	x23, x24, [sp, 96]
	add	sp, sp, 544
	.cfi_remember_state
	.cfi_restore 23
	.cfi_restore 24
	.cfi_restore 29
	.cfi_restore 30
	.cfi_def_cfa_offset 0
	ret
.L109:
	.cfi_restore_state
	adrp	x1, stderr
	adrp	x0, .LC5
	mov	x2, 39
	ldr	x3, [x1, #:lo12:stderr]
	add	x0, x0, :lo12:.LC5
	mov	x1, 1
	bl	fwrite
	b	.L67
.L107:
	.cfi_offset 19, -480
	.cfi_offset 20, -472
	.cfi_offset 21, -464
	.cfi_offset 22, -456
	.cfi_offset 25, -432
	.cfi_offset 26, -424
	.cfi_offset 78, -400
	.cfi_offset 79, -392
	ldp	d14, d15, [sp, 144]
	.cfi_restore 79
	.cfi_restore 78
	ldp	x19, x20, [sp, 64]
	.cfi_restore 20
	.cfi_restore 19
	ldp	x21, x22, [sp, 80]
	.cfi_restore 22
	.cfi_restore 21
	ldp	x25, x26, [sp, 112]
	.cfi_restore 26
	.cfi_restore 25
	b	.L67
.L108:
	.cfi_offset 19, -480
	.cfi_offset 20, -472
	.cfi_offset 21, -464
	.cfi_offset 22, -456
	.cfi_offset 25, -432
	.cfi_offset 26, -424
	.cfi_offset 27, -416
	.cfi_offset 28, -408
	.cfi_offset 78, -400
	.cfi_offset 79, -392
	ldp	d14, d15, [sp, 144]
	.cfi_remember_state
	.cfi_restore 79
	.cfi_restore 78
	ldp	x19, x20, [sp, 64]
	.cfi_restore 20
	.cfi_restore 19
	ldp	x21, x22, [sp, 80]
	.cfi_restore 22
	.cfi_restore 21
	ldp	x25, x26, [sp, 112]
	.cfi_restore 26
	.cfi_restore 25
	ldp	x27, x28, [sp, 128]
	.cfi_restore 28
	.cfi_restore 27
	b	.L67
.L94:
	.cfi_restore_state
	adrp	x27, chase1
	add	x0, x27, :lo12:chase1
	str	x0, [sp, 160]
	b	.L81
.L95:
	adrp	x27, chase2
	add	x0, x27, :lo12:chase2
	str	x0, [sp, 160]
	b	.L81
.L96:
	adrp	x27, chase4
	add	x0, x27, :lo12:chase4
	str	x0, [sp, 160]
	b	.L81
.L97:
	adrp	x27, chase8
	add	x0, x27, :lo12:chase8
	str	x0, [sp, 160]
	b	.L81
.L86:
	bl	ns.part.0
.L82:
	adrp	x3, .LANCHOR0
	adrp	x1, .LC0
	adrp	x0, .LC9
	add	x3, x3, :lo12:.LANCHOR0
	add	x1, x1, :lo12:.LC0
	add	x0, x0, :lo12:.LC9
	add	x3, x3, 24
	mov	w2, 142
	bl	__assert_fail
.L112:
	adrp	x3, .LANCHOR0
	adrp	x1, .LC0
	adrp	x0, .LC10
	add	x3, x3, :lo12:.LANCHOR0
	add	x1, x1, :lo12:.LC0
	add	x0, x0, :lo12:.LC10
	add	x3, x3, 24
	mov	w2, 144
	bl	__assert_fail
.L110:
	adrp	x3, .LANCHOR0
	adrp	x1, .LC0
	adrp	x0, .LC7
	add	x3, x3, :lo12:.LANCHOR0
	add	x1, x1, :lo12:.LC0
	add	x0, x0, :lo12:.LC7
	add	x3, x3, 24
	mov	w2, 133
	bl	__assert_fail
.L72:
	adrp	x3, .LANCHOR0
	adrp	x1, .LC0
	adrp	x0, .LC6
	add	x3, x3, :lo12:.LANCHOR0
	add	x1, x1, :lo12:.LC0
	add	x0, x0, :lo12:.LC6
	add	x3, x3, 24
	mov	w2, 132
	bl	__assert_fail
.L74:
	adrp	x3, .LANCHOR0
	adrp	x1, .LC0
	adrp	x0, .LC8
	add	x3, x3, :lo12:.LANCHOR0
	add	x1, x1, :lo12:.LC0
	add	x0, x0, :lo12:.LC8
	add	x3, x3, 24
	mov	w2, 134
	bl	__assert_fail
.L116:
	adrp	x3, .LANCHOR0
	adrp	x1, .LC0
	adrp	x0, .LC13
	add	x3, x3, :lo12:.LANCHOR0
	add	x1, x1, :lo12:.LC0
	add	x0, x0, :lo12:.LC13
	add	x3, x3, 24
	mov	w2, 151
	bl	__assert_fail
.L115:
	adrp	x3, .LANCHOR0
	adrp	x1, .LC0
	adrp	x0, .LC12
	add	x3, x3, :lo12:.LANCHOR0
	add	x1, x1, :lo12:.LC0
	add	x0, x0, :lo12:.LC12
	add	x3, x3, 24
	mov	w2, 150
	bl	__assert_fail
.L114:
	adrp	x3, .LANCHOR0
	adrp	x1, .LC0
	adrp	x0, .LC11
	add	x3, x3, :lo12:.LANCHOR0
	add	x1, x1, :lo12:.LC0
	add	x0, x0, :lo12:.LC11
	add	x3, x3, 24
	mov	w2, 148
	bl	__assert_fail
	.cfi_endproc
.LFE31:
	.size	main, .-main
	.section	.rodata.cst8,"aM",@progbits,8
	.align	3
.LC15:
	.word	-755914244
	.word	1062232653
	.section	.rodata
	.align	3
	.set	.LANCHOR0,. + 0
	.type	__PRETTY_FUNCTION__.1, %object
	.size	__PRETTY_FUNCTION__.1, 3
__PRETTY_FUNCTION__.1:
	.string	"ns"
	.zero	5
	.type	__PRETTY_FUNCTION__.0, %object
	.size	__PRETTY_FUNCTION__.0, 13
__PRETTY_FUNCTION__.0:
	.string	"verify_pages"
	.zero	3
	.type	__PRETTY_FUNCTION__.2, %object
	.size	__PRETTY_FUNCTION__.2, 5
__PRETTY_FUNCTION__.2:
	.string	"main"
	.ident	"GCC: (GNU) 14.3.0"
	.section	.note.GNU-stack,"",@progbits
