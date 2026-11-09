	.arch armv8-a
	.file	"bench.c"
	.text
	.align	2
	.p2align 4,,15
	.type	read_contiguous, %function
read_contiguous:
.LFB25:
	.cfi_startproc
	stp	x29, x30, [sp, -16]!
	.cfi_def_cfa_offset 16
	.cfi_offset 29, -16
	.cfi_offset 30, -8
	mov	x29, sp
	cbz	x2, .L1
	lsl	x5, x2, 2
	mov	x6, x1
	mov	x7, 0
	add	x4, x0, x5
	.p2align 3,,7
.L3:
	sub	x1, x4, x5
	mov	x0, x6
	.p2align 3,,7
.L4:
	ldr	w3, [x1], 4
	str	w3, [x0]
	add	x0, x0, x5
	cmp	x4, x1
	bne	.L4
	add	x7, x7, 1
	add	x6, x6, 4
	add	x4, x4, x5
	cmp	x2, x7
	bne	.L3
.L1:
	ldp	x29, x30, [sp], 16
	.cfi_restore 30
	.cfi_restore 29
	.cfi_def_cfa_offset 0
	ret
	.cfi_endproc
.LFE25:
	.size	read_contiguous, .-read_contiguous
	.align	2
	.p2align 4,,15
	.type	write_contiguous, %function
write_contiguous:
.LFB26:
	.cfi_startproc
	stp	x29, x30, [sp, -16]!
	.cfi_def_cfa_offset 16
	.cfi_offset 29, -16
	.cfi_offset 30, -8
	mov	x29, sp
	cbz	x2, .L11
	lsl	x5, x2, 2
	mov	x6, x0
	mov	x7, 0
	add	x4, x1, x5
	.p2align 3,,7
.L13:
	sub	x1, x4, x5
	mov	x0, x6
	.p2align 3,,7
.L14:
	ldr	w3, [x0]
	add	x0, x0, x5
	str	w3, [x1], 4
	cmp	x4, x1
	bne	.L14
	add	x7, x7, 1
	add	x6, x6, 4
	add	x4, x4, x5
	cmp	x2, x7
	bne	.L13
.L11:
	ldp	x29, x30, [sp], 16
	.cfi_restore 30
	.cfi_restore 29
	.cfi_def_cfa_offset 0
	ret
	.cfi_endproc
.LFE26:
	.size	write_contiguous, .-write_contiguous
	.align	2
	.p2align 4,,15
	.type	tile16, %function
tile16:
.LFB27:
	.cfi_startproc
	cbz	x2, .L35
	stp	x29, x30, [sp, -160]!
	.cfi_def_cfa_offset 160
	.cfi_offset 29, -160
	.cfi_offset 30, -152
	mov	x29, sp
	mov	x7, x2
	stp	x27, x28, [sp, 80]
	.cfi_offset 27, -80
	.cfi_offset 28, -72
	mov	x28, x1
	mov	x1, x0
	lsl	x0, x2, 3
	mov	x3, x28
	stp	x23, x24, [sp, 48]
	.cfi_offset 23, -112
	.cfi_offset 24, -104
	add	x24, x0, x2
	str	x0, [sp, 128]
	mov	x0, 0
	lsl	x27, x2, 6
	stp	x19, x20, [sp, 16]
	stp	x21, x22, [sp, 32]
	.cfi_offset 19, -144
	.cfi_offset 20, -136
	.cfi_offset 21, -128
	.cfi_offset 22, -120
	lsl	x21, x2, 2
	stp	x25, x26, [sp, 64]
	.cfi_offset 25, -96
	.cfi_offset 26, -88
	lsl	x26, x2, 1
.L22:
	mov	x30, x0
	add	x0, x0, 16
	cmn	x30, #17
	bhi	.L24
	ldr	x8, [sp, 128]
	mov	x2, 0
	mov	x6, 0
	add	x30, x30, 16
	mov	x5, x3
	mov	x4, x1
	mov	x9, x28
	stp	x0, x1, [sp, 136]
	str	x3, [sp, 152]
	mov	x11, x8
.L26:
	add	x17, x11, x7
	add	x22, x2, x7, lsl 1
	sub	x25, x11, x26
	add	x16, x7, x17
	add	x15, x7, x16
	add	x20, x7, x22
	add	x14, x7, x15
	add	x19, x7, x20
	add	x13, x7, x14
	add	x18, x7, x19
	add	x12, x7, x13
	add	x10, x26, x18
	add	x8, x7, x12
	cmn	x6, #17
	bhi	.L25
	add	x23, x30, x2
	sub	x22, x22, x2
	sub	x20, x20, x2
	stp	x4, x26, [sp, 104]
	add	x23, x9, x23, lsl 2
	sub	x19, x19, x2
	sub	x18, x18, x2
	sub	x25, x25, x2
	sub	x11, x11, x2
	sub	x17, x17, x2
	sub	x16, x16, x2
	str	x6, [sp, 120]
	sub	x15, x15, x2
	sub	x14, x14, x2
	sub	x13, x13, x2
	sub	x12, x12, x2
	sub	x28, x10, x2
	mov	x0, x5
	mov	x1, x4
	sub	x2, x8, x2
	.p2align 3,,7
.L23:
	ldp	w26, w6, [x1]
	ldp	w4, w3, [x1, 8]
	str	w26, [x0]
	str	w6, [x0, x7, lsl 2]
	str	w4, [x0, x22, lsl 2]
	ldp	w4, w6, [x1, 16]
	str	w3, [x0, x20, lsl 2]
	str	w4, [x0, x19, lsl 2]
	ldp	w3, w4, [x1, 24]
	str	w6, [x0, x18, lsl 2]
	str	w3, [x0, x25, lsl 2]
	ldp	w3, w6, [x1, 32]
	str	w4, [x0, x28, lsl 2]
	str	w3, [x0, x11, lsl 2]
	ldp	w3, w4, [x1, 40]
	str	w6, [x0, x17, lsl 2]
	str	w3, [x0, x16, lsl 2]
	ldp	w3, w6, [x1, 48]
	str	w4, [x0, x15, lsl 2]
	str	w3, [x0, x14, lsl 2]
	ldp	w4, w3, [x1, 56]
	add	x1, x1, x21
	str	w6, [x0, x13, lsl 2]
	str	w4, [x0, x12, lsl 2]
	str	w3, [x0, x2, lsl 2]
	add	x0, x0, 4
	cmp	x23, x0
	bne	.L23
	ldp	x6, x0, [sp, 120]
	add	x11, x0, x7
	add	x6, x6, 16
	ldp	x4, x26, [sp, 104]
	add	x2, x11, x10
	add	x5, x5, x27
	add	x4, x4, 64
	add	x11, x11, x8
	cmp	x7, x6
	bhi	.L26
	ldr	x3, [sp, 152]
	mov	x28, x9
	ldp	x0, x1, [sp, 136]
.L24:
	add	x1, x1, x27
	add	x3, x3, 64
	cmp	x7, x0
	bhi	.L22
.L20:
	ldp	x19, x20, [sp, 16]
	ldp	x21, x22, [sp, 32]
	ldp	x23, x24, [sp, 48]
	ldp	x25, x26, [sp, 64]
	ldp	x27, x28, [sp, 80]
	ldp	x29, x30, [sp], 160
	.cfi_remember_state
	.cfi_restore 30
	.cfi_restore 29
	.cfi_restore 27
	.cfi_restore 28
	.cfi_restore 25
	.cfi_restore 26
	.cfi_restore 23
	.cfi_restore 24
	.cfi_restore 21
	.cfi_restore 22
	.cfi_restore 19
	.cfi_restore 20
	.cfi_def_cfa_offset 0
	ret
.L25:
	.cfi_restore_state
	add	x4, x4, 64
	add	x5, x5, x27
	add	x2, x10, x24
	add	x11, x8, x24
	cbz	x7, .L20
	mov	x6, 0
	b	.L26
.L35:
	.cfi_def_cfa_offset 0
	.cfi_restore 19
	.cfi_restore 20
	.cfi_restore 21
	.cfi_restore 22
	.cfi_restore 23
	.cfi_restore 24
	.cfi_restore 25
	.cfi_restore 26
	.cfi_restore 27
	.cfi_restore 28
	.cfi_restore 29
	.cfi_restore 30
	ret
	.cfi_endproc
.LFE27:
	.size	tile16, .-tile16
	.align	2
	.p2align 4,,15
	.type	tile32, %function
tile32:
.LFB28:
	.cfi_startproc
	cbz	x2, .L55
	stp	x29, x30, [sp, -48]!
	.cfi_def_cfa_offset 48
	.cfi_offset 29, -48
	.cfi_offset 30, -40
	mov	x29, sp
	mov	x9, x2
	mov	x10, x0
	mov	x14, x1
	mov	x16, x0
	stp	x19, x20, [sp, 16]
	mov	x15, 0
	mov	x13, 0
	.cfi_offset 19, -32
	.cfi_offset 20, -24
	mov	x19, 32
	lsl	x20, x2, 7
	lsl	x4, x2, 2
	stp	x21, x22, [sp, 32]
	.cfi_offset 21, -16
	.cfi_offset 22, -8
	lsl	x21, x2, 5
.L40:
	add	x18, x13, 32
	cmn	x13, #33
	bhi	.L43
	add	x1, x13, 1
	add	x18, x13, 32
	mov	x30, x14
	cmp	x1, x18
	mov	x0, 0
	csinc	x11, x19, xzr, ls
	mov	x17, x16
	add	x11, x11, x13
.L45:
	add	x22, x0, 32
	cmn	x0, #33
	bhi	.L42
	add	x1, x0, 1
	add	x22, x0, 32
	mov	x8, x15
	cmp	x1, x22
	mov	x7, x30
	csinc	x12, x19, xzr, ls
	mov	x6, x17
	add	x12, x12, x0
	mov	x5, x13
	.p2align 3,,7
.L44:
	add	x3, x12, x8
	mov	x1, x7
	mov	x0, x6
	add	x3, x10, x3, lsl 2
	.p2align 3,,7
.L41:
	ldr	w2, [x0], 4
	str	w2, [x1]
	add	x1, x1, x4
	cmp	x0, x3
	bne	.L41
	add	x5, x5, 1
	add	x6, x6, x4
	add	x7, x7, 4
	add	x8, x8, x9
	cmp	x5, x11
	bne	.L44
.L42:
	mov	x0, x22
	add	x17, x17, 128
	add	x30, x30, x20
	cmp	x9, x22
	bhi	.L45
.L43:
	mov	x13, x18
	add	x16, x16, x20
	add	x14, x14, 128
	add	x15, x15, x21
	cmp	x9, x18
	bhi	.L40
	ldp	x19, x20, [sp, 16]
	ldp	x21, x22, [sp, 32]
	ldp	x29, x30, [sp], 48
	.cfi_restore 30
	.cfi_restore 29
	.cfi_restore 21
	.cfi_restore 22
	.cfi_restore 19
	.cfi_restore 20
	.cfi_def_cfa_offset 0
	ret
.L55:
	ret
	.cfi_endproc
.LFE28:
	.size	tile32, .-tile32
	.align	2
	.p2align 4,,15
	.type	tile64, %function
tile64:
.LFB29:
	.cfi_startproc
	cbz	x2, .L73
	stp	x29, x30, [sp, -48]!
	.cfi_def_cfa_offset 48
	.cfi_offset 29, -48
	.cfi_offset 30, -40
	mov	x29, sp
	mov	x9, x2
	mov	x10, x0
	mov	x13, x1
	mov	x16, x0
	stp	x21, x22, [sp, 32]
	mov	x15, 0
	mov	x14, 0
	.cfi_offset 21, -16
	.cfi_offset 22, -8
	mov	x21, 64
	lsl	x22, x2, 6
	lsl	x4, x2, 2
	stp	x19, x20, [sp, 16]
	.cfi_offset 19, -32
	.cfi_offset 20, -24
	lsl	x20, x2, 8
.L60:
	mov	x30, x14
	add	x14, x14, 64
	cmn	x30, #65
	bhi	.L63
	mov	x12, x14
	mov	x18, x13
	mov	x17, x16
	mov	x0, 0
.L65:
	add	x19, x0, 64
	cmn	x0, #65
	bhi	.L62
	add	x1, x0, 1
	add	x19, x0, 64
	mov	x8, x15
	cmp	x1, x19
	mov	x7, x18
	csinc	x11, x21, xzr, ls
	mov	x6, x17
	add	x11, x11, x0
	mov	x5, x30
	.p2align 3,,7
.L64:
	add	x3, x11, x8
	mov	x1, x7
	mov	x0, x6
	add	x3, x10, x3, lsl 2
	.p2align 3,,7
.L61:
	ldr	w2, [x0], 4
	str	w2, [x1]
	add	x1, x1, x4
	cmp	x0, x3
	bne	.L61
	add	x5, x5, 1
	add	x6, x6, x4
	add	x7, x7, 4
	add	x8, x8, x9
	cmp	x5, x12
	bne	.L64
.L62:
	mov	x0, x19
	add	x17, x17, 256
	add	x18, x18, x20
	cmp	x9, x19
	bhi	.L65
.L63:
	add	x16, x16, x20
	add	x13, x13, 256
	add	x15, x15, x22
	cmp	x14, x9
	bcc	.L60
	ldp	x19, x20, [sp, 16]
	ldp	x21, x22, [sp, 32]
	ldp	x29, x30, [sp], 48
	.cfi_restore 30
	.cfi_restore 29
	.cfi_restore 21
	.cfi_restore 22
	.cfi_restore 19
	.cfi_restore 20
	.cfi_def_cfa_offset 0
	ret
.L73:
	ret
	.cfi_endproc
.LFE29:
	.size	tile64, .-tile64
	.section	.rodata.str1.8,"aMS",@progbits,1
	.align	3
.LC0:
	.string	"src/bench.c"
	.align	3
.LC1:
	.string	"b[j*n+i]==a[i*n+j]"
	.text
	.align	2
	.p2align 4,,15
	.type	validate, %function
validate:
.LFB30:
	.cfi_startproc
	ubfiz	x5, x2, 2, 32
	mov	x7, 0
	mov	x8, x2
	mov	x6, x0
	add	x4, x1, x5
	.p2align 3,,7
.L77:
	sub	x0, x4, x5
	mov	x1, x6
	.p2align 3,,7
.L79:
	ldr	w3, [x0]
	ldr	w2, [x1]
	cmp	w3, w2
	bne	.L85
	add	x0, x0, 4
	add	x1, x1, x5
	cmp	x4, x0
	bne	.L79
	add	x7, x7, 1
	add	x4, x4, x5
	add	x6, x6, 4
	cmp	x8, x7
	bne	.L77
	ret
.L85:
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
	mov	w2, 42
	bl	__assert_fail
	.cfi_endproc
.LFE30:
	.size	validate, .-validate
	.section	.rodata.str1.8
	.align	3
.LC2:
	.string	"clock_gettime(clock,&t)==0"
	.text
	.align	2
	.p2align 4,,15
	.type	clock_ns, %function
clock_ns:
.LFB23:
	.cfi_startproc
	stp	x29, x30, [sp, -32]!
	.cfi_def_cfa_offset 32
	.cfi_offset 29, -32
	.cfi_offset 30, -24
	mov	x29, sp
	add	x1, sp, 16
	bl	clock_gettime
	cbnz	w0, .L89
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
.L89:
	.cfi_restore_state
	adrp	x3, .LANCHOR0
	adrp	x1, .LC0
	adrp	x0, .LC2
	add	x3, x3, :lo12:.LANCHOR0
	add	x1, x1, :lo12:.LC0
	add	x0, x0, :lo12:.LC2
	add	x3, x3, 16
	mov	w2, 14
	bl	__assert_fail
	.cfi_endproc
.LFE23:
	.size	clock_ns, .-clock_ns
	.section	.rodata.str1.8
	.align	3
.LC3:
	.string	"pages && status"
	.align	3
.LC4:
	.string	"move_pages query"
	.align	3
.LC5:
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
	ubfx	x20, x1, 12, 32
	mov	x19, x0
	lsl	x0, x20, 3
	stp	x21, x22, [sp, 32]
	.cfi_offset 21, -16
	.cfi_offset 22, -8
	lsr	x21, x1, 12
	bl	malloc
	mov	x22, x0
	lsl	x0, x20, 2
	bl	malloc
	cmp	x22, 0
	ccmp	x0, 0, 4, ne
	beq	.L100
	mov	w2, 4096
	mov	x20, x0
	mov	x3, x19
	umaddl	x2, w21, w2, x19
	mov	x1, x22
	.p2align 3,,7
.L92:
	str	x3, [x1], 8
	add	x3, x3, 4096
	cmp	x3, x2
	bne	.L92
	mov	x2, x21
	mov	w6, 0
	mov	x5, x20
	mov	x4, 0
	mov	x3, x22
	mov	w1, 0
	mov	x0, 239
	bl	syscall
	mov	x2, 0
	tbnz	x0, #63, .L101
	.p2align 3,,7
.L93:
	ldr	w3, [x20, x2, lsl 2]
	cbnz	w3, .L102
	add	x2, x2, 1
	cmp	x21, x2
	bne	.L93
	mov	x0, x20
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
.L102:
	.cfi_restore_state
	adrp	x1, .LC5
	adrp	x0, stderr
	mov	w4, 0
	ldr	x0, [x0, #:lo12:stderr]
	add	x1, x1, :lo12:.LC5
	bl	fprintf
	mov	w0, 4
	bl	exit
.L100:
	adrp	x3, .LANCHOR0
	adrp	x1, .LC0
	adrp	x0, .LC3
	add	x3, x3, :lo12:.LANCHOR0
	add	x1, x1, :lo12:.LC0
	add	x0, x0, :lo12:.LC3
	add	x3, x3, 32
	mov	w2, 17
	bl	__assert_fail
.L101:
	adrp	x0, .LC4
	add	x0, x0, :lo12:.LC4
	bl	perror
	mov	w0, 3
	bl	exit
	.cfi_endproc
.LFE34:
	.size	verify_pages.constprop.0, .-verify_pages.constprop.0
	.section	.rodata.str1.8
	.align	3
.LC6:
	.string	"read_contiguous"
	.align	3
.LC7:
	.string	"write_contiguous"
	.align	3
.LC8:
	.string	"tile16"
	.align	3
.LC9:
	.string	"tile32"
	.align	3
.LC10:
	.string	"tile64"
	.align	3
.LC11:
	.string	"a!=MAP_FAILED && sysconf(_SC_PAGESIZE)==4096"
	.align	3
.LC12:
	.string	"madvise(a,total,MADV_NOHUGEPAGE)==0"
	.align	3
.LC13:
	.string	"getrusage(RUSAGE_SELF,&before)==0"
	.align	3
.LC14:
	.string	"getrusage(RUSAGE_SELF,&after)==0"
	.align	3
.LC15:
	.string	"cpu0==4 && cpu1==4 && cpu_ns<=wall_ns"
	.align	3
.LC16:
	.string	"{\"n\":%zu,\"policy\":\"%s\",\"passes\":%lu,\"elements\":%lu,\"wall_ns\":%lu,\"cpu_ns\":%lu,\"cpu_before\":%d,\"cpu_after\":%d,\"major_faults\":%ld,\"minor_faults\":%ld,\"involuntary_switches\":%ld,\"pages_per_check\":%zu,\"page_checks\":2,\"numa_node\":0,\"correct\":true}\n"
	.section	.text.startup,"ax",@progbits
	.align	2
	.p2align 4,,15
	.global	main
	.type	main, %function
main:
.LFB31:
	.cfi_startproc
	sub	sp, sp, #464
	.cfi_def_cfa_offset 464
	stp	x29, x30, [sp, 48]
	.cfi_offset 29, -416
	.cfi_offset 30, -408
	add	x29, sp, 48
	stp	x27, x28, [sp, 128]
	cmp	w0, 4
	.cfi_offset 27, -336
	.cfi_offset 28, -328
	beq	.L104
.L106:
	mov	w28, 2
.L103:
	mov	w0, w28
	ldp	x29, x30, [sp, 48]
	ldp	x27, x28, [sp, 128]
	add	sp, sp, 464
	.cfi_remember_state
	.cfi_restore 27
	.cfi_restore 28
	.cfi_restore 29
	.cfi_restore 30
	.cfi_def_cfa_offset 0
	ret
.L104:
	.cfi_restore_state
	stp	x23, x24, [sp, 96]
	.cfi_offset 24, -360
	.cfi_offset 23, -368
	mov	x24, x1
	mov	w2, 10
	mov	x1, 0
	stp	x19, x20, [sp, 64]
	.cfi_offset 20, -392
	.cfi_offset 19, -400
	stp	d14, d15, [sp, 144]
	.cfi_offset 79, -312
	.cfi_offset 78, -320
	ldr	x0, [x24, 8]
	bl	__isoc23_strtoul
	mov	x20, x0
	ldr	x0, [x24, 24]
	mov	x1, 0
	bl	strtod
	fmov	d15, d0
	sub	x0, x20, #64
	cmp	x0, 4032
	bhi	.L143
	stp	x25, x26, [sp, 112]
	.cfi_offset 26, -344
	.cfi_offset 25, -352
	ands	x25, x20, 63
	bne	.L146
	adrp	x0, .LC17
	ldr	d31, [x0, #:lo12:.LC17]
	fcmpe	d0, d31
	bmi	.L146
	fmov	d31, 1.0e+0
	fcmpe	d0, d31
	bgt	.L146
	stp	x21, x22, [sp, 80]
	.cfi_offset 22, -376
	.cfi_offset 21, -384
	ldr	x19, [x24, 16]
	adrp	x1, .LC6
	add	x1, x1, :lo12:.LC6
	mov	x0, x19
	bl	strcmp
	mov	w3, w0
	adrp	x1, .LC7
	adrp	x2, read_contiguous
	cmp	w3, 0
	add	x2, x2, :lo12:read_contiguous
	mov	x0, x19
	csel	x22, x2, xzr, eq
	add	x1, x1, :lo12:.LC7
	bl	strcmp
	cbnz	w0, .L108
	adrp	x22, write_contiguous
	add	x22, x22, :lo12:write_contiguous
.L108:
	adrp	x1, .LC8
	mov	x0, x19
	add	x1, x1, :lo12:.LC8
	bl	strcmp
	cbnz	w0, .L109
	adrp	x22, tile16
	add	x22, x22, :lo12:tile16
.L109:
	adrp	x1, .LC9
	mov	x0, x19
	add	x1, x1, :lo12:.LC9
	bl	strcmp
	cbnz	w0, .L110
	adrp	x22, tile32
	add	x22, x22, :lo12:tile32
.L110:
	adrp	x1, .LC10
	mov	x0, x19
	add	x1, x1, :lo12:.LC10
	bl	strcmp
	cbz	w0, .L129
	cbz	x22, .L147
.L111:
	mul	x26, x20, x20
	ubfiz	x0, x26, 3, 32
	mov	x5, 0
	mov	x1, x0
	mov	w4, -1
	mov	w3, 34
	mov	w2, 3
	str	x0, [sp, 160]
	mov	x0, 0
	ubfiz	x19, x26, 2, 32
	bl	mmap
	mov	x21, x0
	cmn	x0, #1
	beq	.L113
	mov	w0, 30
	bl	sysconf
	cmp	x0, 4096
	bne	.L113
	ldr	x1, [sp, 160]
	mov	w2, 15
	mov	x0, x21
	bl	madvise
	cbnz	w0, .L148
	mov	w2, 31153
	mov	x0, 0
	mov	w1, 0
	add	x23, x21, x19
	movk	w2, 0x9e37, lsl 16
	.p2align 3,,7
.L115:
	str	w1, [x21, x0, lsl 2]
	add	x0, x0, 1
	add	w1, w1, w2
	cmp	x0, x26
	bcc	.L115
	mov	x2, x19
	mov	w1, 165
	mov	x0, x23
	bl	memset
	mov	x2, x20
	mov	x1, x23
	mov	x0, x21
	blr	x22
	mov	x2, x20
	mov	x1, x23
	mov	x0, x21
	bl	validate
	ldr	x1, [sp, 160]
	mov	x0, x21
	mov	x19, 1
	bl	verify_pages.constprop.0
	mov	x0, 225833675390976
	movk	x0, 0x41cd, lsl 48
	fmov	d14, x0
	.p2align 3,,7
.L119:
	mov	w0, 4
	bl	clock_ns
	mov	x28, x0
	cbz	x19, .L116
	mov	x27, 0
	.p2align 3,,7
.L117:
	mov	x2, x20
	mov	x1, x23
	mov	x0, x21
	blr	x22
	add	x27, x27, 1
	cmp	x19, x27
	bne	.L117
.L116:
	mov	w0, 4
	bl	clock_ns
	fmul	d31, d15, d14
	cmp	x19, 4095
	sub	x0, x0, x28
	fcvtzu	x1, d31
	ccmp	x1, x0, 0, ls
	bls	.L118
	ubfiz	x19, x19, 1, 32
	b	.L119
.L146:
	.cfi_restore 21
	.cfi_restore 22
	ldp	d14, d15, [sp, 144]
	.cfi_restore 79
	.cfi_restore 78
	ldp	x19, x20, [sp, 64]
	.cfi_restore 20
	.cfi_restore 19
	ldp	x23, x24, [sp, 96]
	.cfi_restore 24
	.cfi_restore 23
	ldp	x25, x26, [sp, 112]
	.cfi_restore 26
	.cfi_restore 25
	b	.L106
.L118:
	.cfi_offset 19, -400
	.cfi_offset 20, -392
	.cfi_offset 21, -384
	.cfi_offset 22, -376
	.cfi_offset 23, -368
	.cfi_offset 24, -360
	.cfi_offset 25, -352
	.cfi_offset 26, -344
	.cfi_offset 78, -320
	.cfi_offset 79, -312
	add	x1, sp, 176
	mov	w0, 0
	bl	getrusage
	cbnz	w0, .L149
	bl	sched_getcpu
	mov	w1, w0
	mov	w0, 4
	mov	w27, w1
	bl	clock_ns
	mov	x1, x0
	mov	w0, 3
	str	x1, [sp, 168]
	bl	clock_ns
	mov	x28, x0
	cbz	x19, .L121
	.p2align 3,,7
.L122:
	mov	x2, x20
	mov	x1, x23
	mov	x0, x21
	blr	x22
	add	x25, x25, 1
	cmp	x19, x25
	bne	.L122
.L121:
	mov	w0, 3
	bl	clock_ns
	mov	x22, x0
	mov	w0, 4
	bl	clock_ns
	ldr	x1, [sp, 168]
	sub	x22, x22, x28
	sub	x25, x0, x1
	bl	sched_getcpu
	mov	w2, w0
	add	x1, sp, 320
	mov	w0, 0
	str	w2, [sp, 168]
	bl	getrusage
	ldr	w2, [sp, 168]
	mov	w28, w0
	cbnz	w0, .L150
	cmp	w27, 4
	ccmp	w2, 4, 0, eq
	ccmp	x22, x25, 2, eq
	bhi	.L151
	mov	x2, x20
	mov	x1, x23
	mov	x0, x21
	bl	validate
	ldr	x23, [sp, 160]
	mov	x0, x21
	mov	x1, x23
	bl	verify_pages.constprop.0
	ldr	x13, [sp, 312]
	ldr	x10, [sp, 456]
	mov	w7, 4
	adrp	x0, .LC16
	ldr	x2, [x24, 16]
	umull	x4, w19, w26
	lsr	x12, x23, 12
	ldp	x14, x11, [sp, 240]
	mov	x6, x22
	mov	x5, x25
	mov	x3, x19
	ldp	x9, x8, [sp, 384]
	mov	x1, x20
	sub	x9, x9, x14
	sub	x8, x8, x11
	str	w7, [sp]
	sub	x10, x10, x13
	add	x0, x0, :lo12:.LC16
	stp	x8, x9, [sp, 8]
	stp	x10, x12, [sp, 24]
	bl	printf
	mov	x1, x23
	mov	x0, x21
	bl	munmap
	ldp	x19, x20, [sp, 64]
	.cfi_restore 20
	.cfi_restore 19
	ldp	x21, x22, [sp, 80]
	.cfi_restore 22
	.cfi_restore 21
	ldp	x23, x24, [sp, 96]
	.cfi_restore 24
	.cfi_restore 23
	ldp	d14, d15, [sp, 144]
	.cfi_restore 79
	.cfi_restore 78
	ldp	x25, x26, [sp, 112]
	.cfi_restore 26
	.cfi_restore 25
	b	.L103
.L143:
	.cfi_offset 19, -400
	.cfi_offset 20, -392
	.cfi_offset 23, -368
	.cfi_offset 24, -360
	.cfi_offset 78, -320
	.cfi_offset 79, -312
	ldp	d14, d15, [sp, 144]
	.cfi_restore 79
	.cfi_restore 78
	ldp	x19, x20, [sp, 64]
	.cfi_restore 20
	.cfi_restore 19
	ldp	x23, x24, [sp, 96]
	.cfi_restore 24
	.cfi_restore 23
	b	.L106
.L129:
	.cfi_offset 19, -400
	.cfi_offset 20, -392
	.cfi_offset 21, -384
	.cfi_offset 22, -376
	.cfi_offset 23, -368
	.cfi_offset 24, -360
	.cfi_offset 25, -352
	.cfi_offset 26, -344
	.cfi_offset 78, -320
	.cfi_offset 79, -312
	adrp	x22, tile64
	add	x22, x22, :lo12:tile64
	b	.L111
.L147:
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
	ldp	x23, x24, [sp, 96]
	.cfi_restore 24
	.cfi_restore 23
	ldp	x25, x26, [sp, 112]
	.cfi_restore 26
	.cfi_restore 25
	b	.L106
.L151:
	.cfi_restore_state
	adrp	x3, .LANCHOR0
	adrp	x1, .LC0
	adrp	x0, .LC15
	add	x3, x3, :lo12:.LANCHOR0
	add	x1, x1, :lo12:.LC0
	add	x0, x0, :lo12:.LC15
	add	x3, x3, 48
	mov	w2, 74
	bl	__assert_fail
.L150:
	adrp	x3, .LANCHOR0
	adrp	x1, .LC0
	adrp	x0, .LC14
	add	x3, x3, :lo12:.LANCHOR0
	add	x1, x1, :lo12:.LC0
	add	x0, x0, :lo12:.LC14
	add	x3, x3, 48
	mov	w2, 73
	bl	__assert_fail
.L149:
	adrp	x3, .LANCHOR0
	adrp	x1, .LC0
	adrp	x0, .LC13
	add	x3, x3, :lo12:.LANCHOR0
	add	x1, x1, :lo12:.LC0
	add	x0, x0, :lo12:.LC13
	add	x3, x3, 48
	mov	w2, 69
	bl	__assert_fail
.L148:
	adrp	x3, .LANCHOR0
	adrp	x1, .LC0
	adrp	x0, .LC12
	add	x3, x3, :lo12:.LANCHOR0
	add	x1, x1, :lo12:.LC0
	add	x0, x0, :lo12:.LC12
	add	x3, x3, 48
	mov	w2, 57
	bl	__assert_fail
.L113:
	adrp	x3, .LANCHOR0
	adrp	x1, .LC0
	adrp	x0, .LC11
	add	x3, x3, :lo12:.LANCHOR0
	add	x1, x1, :lo12:.LC0
	add	x0, x0, :lo12:.LC11
	add	x3, x3, 48
	mov	w2, 57
	bl	__assert_fail
	.cfi_endproc
.LFE31:
	.size	main, .-main
	.section	.rodata.cst8,"aM",@progbits,8
	.align	3
.LC17:
	.word	-755914244
	.word	1062232653
	.section	.rodata
	.align	3
	.set	.LANCHOR0,. + 0
	.type	__PRETTY_FUNCTION__.1, %object
	.size	__PRETTY_FUNCTION__.1, 9
__PRETTY_FUNCTION__.1:
	.string	"validate"
	.zero	7
	.type	__PRETTY_FUNCTION__.2, %object
	.size	__PRETTY_FUNCTION__.2, 9
__PRETTY_FUNCTION__.2:
	.string	"clock_ns"
	.zero	7
	.type	__PRETTY_FUNCTION__.0, %object
	.size	__PRETTY_FUNCTION__.0, 13
__PRETTY_FUNCTION__.0:
	.string	"verify_pages"
	.zero	3
	.type	__PRETTY_FUNCTION__.3, %object
	.size	__PRETTY_FUNCTION__.3, 5
__PRETTY_FUNCTION__.3:
	.string	"main"
	.ident	"GCC: (GNU) 14.3.0"
	.section	.note.GNU-stack,"",@progbits
