	.arch armv8.2-a+crc
	.file	"bench.c"
	.text
	.align	2
	.p2align 4,,15
	.type	increment_seq_cst, %function
increment_seq_cst:
.LFB29:
	.cfi_startproc
	stp	x29, x30, [sp, -16]!
	.cfi_def_cfa_offset 16
	.cfi_offset 29, -16
	.cfi_offset 30, -8
	mov	x29, sp
	cbz	x1, .L1
	mov	x2, 0
	mov	x3, 1
	.p2align 3,,7
.L3:
	ldaddal	x3, x4, [x0]
	add	x2, x2, 1
	cmp	x1, x2
	bne	.L3
.L1:
	ldp	x29, x30, [sp], 16
	.cfi_restore 30
	.cfi_restore 29
	.cfi_def_cfa_offset 0
	ret
	.cfi_endproc
.LFE29:
	.size	increment_seq_cst, .-increment_seq_cst
	.align	2
	.p2align 4,,15
	.type	increment_acq_rel, %function
increment_acq_rel:
.LFB28:
	.cfi_startproc
	stp	x29, x30, [sp, -16]!
	.cfi_def_cfa_offset 16
	.cfi_offset 29, -16
	.cfi_offset 30, -8
	mov	x29, sp
	cbz	x1, .L10
	mov	x2, 0
	mov	x3, 1
	.p2align 3,,7
.L12:
	ldaddal	x3, x4, [x0]
	add	x2, x2, 1
	cmp	x1, x2
	bne	.L12
.L10:
	ldp	x29, x30, [sp], 16
	.cfi_restore 30
	.cfi_restore 29
	.cfi_def_cfa_offset 0
	ret
	.cfi_endproc
.LFE28:
	.size	increment_acq_rel, .-increment_acq_rel
	.align	2
	.p2align 4,,15
	.type	increment_relaxed, %function
increment_relaxed:
.LFB27:
	.cfi_startproc
	stp	x29, x30, [sp, -16]!
	.cfi_def_cfa_offset 16
	.cfi_offset 29, -16
	.cfi_offset 30, -8
	mov	x29, sp
	cbz	x1, .L18
	mov	x2, 0
	mov	x3, 1
	.p2align 3,,7
.L20:
	ldadd	x3, x4, [x0]
	add	x2, x2, 1
	cmp	x1, x2
	bne	.L20
.L18:
	ldp	x29, x30, [sp], 16
	.cfi_restore 30
	.cfi_restore 29
	.cfi_def_cfa_offset 0
	ret
	.cfi_endproc
.LFE27:
	.size	increment_relaxed, .-increment_relaxed
	.section	.rodata.str1.8,"aMS",@progbits,1
	.align	3
.LC0:
	.string	"src/bench.c"
	.align	3
.LC1:
	.string	"pthread_barrier_init(&barrier,NULL,threads+1)==0"
	.align	3
.LC2:
	.string	"pthread_create(&ids[i],NULL,work,&workers[i])==0"
	.align	3
.LC3:
	.string	"rc==0 || rc==PTHREAD_BARRIER_SERIAL_THREAD"
	.align	3
.LC4:
	.string	"pthread_join(ids[i],NULL)==0"
	.align	3
.LC5:
	.string	"__atomic_load_n(counter,__ATOMIC_RELAXED)==iterations*threads"
	.align	3
.LC6:
	.string	"pthread_barrier_destroy(&barrier)==0"
	.text
	.align	2
	.p2align 4,,15
	.type	run, %function
run:
.LFB31:
	.cfi_startproc
	sub	sp, sp, #816
	.cfi_def_cfa_offset 816
	stp	x29, x30, [sp]
	.cfi_offset 29, -816
	.cfi_offset 30, -808
	mov	x29, sp
	stp	x25, x26, [sp, 64]
	.cfi_offset 25, -752
	.cfi_offset 26, -744
	add	x25, sp, 319
	stp	x19, x20, [sp, 16]
	stp	x21, x22, [sp, 32]
	.cfi_offset 19, -800
	.cfi_offset 20, -792
	.cfi_offset 21, -784
	.cfi_offset 22, -776
	mov	x21, x0
	and	x0, x25, -128
	stp	x23, x24, [sp, 48]
	stp	x27, x28, [sp, 80]
	.cfi_offset 23, -768
	.cfi_offset 24, -760
	.cfi_offset 27, -736
	.cfi_offset 28, -728
	str	w1, [sp, 108]
	stp	x0, x8, [sp, 112]
	mov	x20, x2
	mov	x24, x3
	str	xzr, [x21]
	add	x22, sp, 160
	add	w2, w1, 1
	mov	x0, x22
	mov	x1, 0
	bl	pthread_barrier_init
	cbnz	w0, .L44
	ldr	x25, [sp, 112]
	mov	x2, 512
	mov	w1, 0
	adrp	x23, work
	mov	x19, 0
	add	x26, sp, 128
	add	x23, x23, :lo12:work
	mov	x0, x25
	bl	memset
	ldr	w28, [sp, 108]
	.p2align 3,,7
.L29:
	add	w6, w19, 4
	mov	x3, x25
	mov	x2, x23
	add	x0, x26, w19, uxtw 3
	mov	x1, 0
	str	w6, [x25, 56]
	mov	x27, x26
	stp	x21, x20, [x25]
	stp	x24, x22, [x25, 40]
	bl	pthread_create
	cbnz	w0, .L45
	add	x19, x19, 1
	add	x25, x25, 128
	cmp	x19, x28
	bne	.L29
	mov	x0, x22
	bl	pthread_barrier_wait
	add	w0, w0, 1
	cmp	w0, 1
	bhi	.L46
	add	x19, x26, x19, lsl 3
	.p2align 3,,7
.L32:
	ldr	x0, [x27]
	mov	x1, 0
	bl	pthread_join
	cbnz	w0, .L47
	add	x27, x27, 8
	cmp	x19, x27
	bne	.L32
	ldr	x0, [x21]
	ldr	w1, [sp, 108]
	umull	x20, w20, w1
	cmp	x0, x20
	bne	.L48
	mov	x0, x22
	bl	pthread_barrier_destroy
	cbnz	w0, .L49
	ldr	x2, [sp, 112]
	ldr	w10, [sp, 108]
	mov	x5, x2
	ldr	x4, [x2, 32]
	ldr	q31, [x2, 72]
	add	x0, x2, 16
	ldr	x3, [x5, 88]
	ldp	x0, x1, [x0]
	mov	x2, x0
	cmp	w10, 1
	beq	.L35
	mov	x2, x5
	add	x5, x5, 144
	ldp	x5, x6, [x5]
	cmp	x0, x5
	ldr	q1, [x2, 200]
	mov	x9, x2
	ldr	x8, [x2, 160]
	csel	x2, x0, x5, ls
	ldr	x7, [x9, 216]
	csel	x0, x0, x5, cs
	cmp	x1, x6
	csel	x1, x1, x6, cs
	add	x4, x4, x8
	add	x3, x3, x7
	add	v31.2d, v31.2d, v1.2d
	cmp	w10, 2
	beq	.L35
	add	x5, x9, 512
	ldr	x12, [x9, 288]
	ldr	x11, [x9, 344]
	add	x6, x9, 272
	ldr	q0, [x5, -184]
	ldr	q30, [x5, -56]
	ldp	x6, x8, [x6]
	mov	x5, x9
	ldr	x10, [x9, 416]
	ldr	x9, [x9, 472]
	cmp	x2, x6
	add	x5, x5, 400
	csel	x2, x2, x6, ls
	ldp	x5, x7, [x5]
	cmp	x2, x5
	csel	x2, x2, x5, ls
	cmp	x0, x6
	add	x4, x4, x12
	csel	x0, x0, x6, cs
	add	x3, x3, x11
	cmp	x0, x5
	csel	x0, x0, x5, cs
	add	x4, x4, x10
	cmp	x8, x1
	add	x3, x3, x9
	csel	x1, x8, x1, cs
	add	v31.2d, v0.2d, v31.2d
	cmp	x1, x7
	csel	x1, x1, x7, cs
	add	v31.2d, v31.2d, v30.2d
.L35:
	sub	x1, x1, x2
	sub	x0, x0, x2
	ldr	x2, [sp, 120]
	stp	x1, x4, [x2]
	str	x0, [x2, 16]
	str	q31, [x2, 24]
	str	x3, [x2, 40]
	ldp	x29, x30, [sp]
	ldp	x19, x20, [sp, 16]
	ldp	x21, x22, [sp, 32]
	ldp	x23, x24, [sp, 48]
	ldp	x25, x26, [sp, 64]
	ldp	x27, x28, [sp, 80]
	add	sp, sp, 816
	.cfi_remember_state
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
	.cfi_restore 29
	.cfi_restore 30
	.cfi_def_cfa_offset 0
	ret
.L45:
	.cfi_restore_state
	adrp	x3, .LANCHOR0
	adrp	x1, .LC0
	adrp	x0, .LC2
	add	x3, x3, :lo12:.LANCHOR0
	add	x1, x1, :lo12:.LC0
	add	x0, x0, :lo12:.LC2
	mov	w2, 54
	bl	__assert_fail
.L47:
	adrp	x3, .LANCHOR0
	adrp	x1, .LC0
	adrp	x0, .LC4
	add	x3, x3, :lo12:.LANCHOR0
	add	x1, x1, :lo12:.LC0
	add	x0, x0, :lo12:.LC4
	mov	w2, 57
	bl	__assert_fail
.L46:
	adrp	x3, .LANCHOR0
	adrp	x1, .LC0
	adrp	x0, .LC3
	add	x3, x3, :lo12:.LANCHOR0
	add	x1, x1, :lo12:.LC0
	add	x0, x0, :lo12:.LC3
	mov	w2, 56
	bl	__assert_fail
.L48:
	adrp	x3, .LANCHOR0
	adrp	x1, .LC0
	adrp	x0, .LC5
	add	x3, x3, :lo12:.LANCHOR0
	add	x1, x1, :lo12:.LC0
	add	x0, x0, :lo12:.LC5
	mov	w2, 58
	bl	__assert_fail
.L49:
	adrp	x3, .LANCHOR0
	adrp	x1, .LC0
	adrp	x0, .LC6
	add	x3, x3, :lo12:.LANCHOR0
	add	x1, x1, :lo12:.LC0
	add	x0, x0, :lo12:.LC6
	mov	w2, 59
	bl	__assert_fail
.L44:
	adrp	x3, .LANCHOR0
	adrp	x1, .LC0
	adrp	x0, .LC1
	add	x3, x3, :lo12:.LANCHOR0
	add	x1, x1, :lo12:.LC0
	add	x0, x0, :lo12:.LC1
	mov	w2, 50
	bl	__assert_fail
	.cfi_endproc
.LFE31:
	.size	run, .-run
	.section	.rodata.str1.8
	.align	3
.LC7:
	.string	"sched_setaffinity(0,sizeof(set),&set)==0"
	.text
	.align	2
	.p2align 4,,15
	.type	pin.part.0, %function
pin.part.0:
.LFB33:
	.cfi_startproc
	adrp	x3, .LANCHOR0
	adrp	x1, .LC0
	adrp	x0, .LC7
	stp	x29, x30, [sp, -16]!
	.cfi_def_cfa_offset 16
	.cfi_offset 29, -16
	.cfi_offset 30, -8
	add	x3, x3, :lo12:.LANCHOR0
	mov	x29, sp
	add	x1, x1, :lo12:.LC0
	add	x0, x0, :lo12:.LC7
	add	x3, x3, 8
	mov	w2, 17
	bl	__assert_fail
	.cfi_endproc
.LFE33:
	.size	pin.part.0, .-pin.part.0
	.section	.rodata.str1.8
	.align	3
.LC8:
	.string	"clock_gettime(c,&t)==0"
	.text
	.align	2
	.p2align 4,,15
	.type	ns.part.0, %function
ns.part.0:
.LFB34:
	.cfi_startproc
	adrp	x3, .LANCHOR0
	adrp	x1, .LC0
	adrp	x0, .LC8
	stp	x29, x30, [sp, -16]!
	.cfi_def_cfa_offset 16
	.cfi_offset 29, -16
	.cfi_offset 30, -8
	add	x3, x3, :lo12:.LANCHOR0
	mov	x29, sp
	add	x1, x1, :lo12:.LC0
	add	x0, x0, :lo12:.LC8
	add	x3, x3, 16
	mov	w2, 16
	bl	__assert_fail
	.cfi_endproc
.LFE34:
	.size	ns.part.0, .-ns.part.0
	.section	.rodata.str1.8
	.align	3
.LC9:
	.string	"syscall(SYS_move_pages,0,1,pages,NULL,&status,0)==0 && status==0"
	.text
	.align	2
	.p2align 4,,15
	.type	page_node, %function
page_node:
.LFB26:
	.cfi_startproc
	stp	x29, x30, [sp, -32]!
	.cfi_def_cfa_offset 32
	.cfi_offset 29, -32
	.cfi_offset 30, -24
	mov	x7, x0
	mov	x29, sp
	mov	w0, -1
	mov	w6, 0
	add	x5, sp, 20
	mov	x4, 0
	add	x3, sp, 24
	mov	w2, 1
	mov	w1, 0
	str	w0, [sp, 20]
	mov	x0, 239
	str	x7, [sp, 24]
	bl	syscall
	cbnz	x0, .L55
	ldr	w0, [sp, 20]
	cbnz	w0, .L55
	ldp	x29, x30, [sp], 32
	.cfi_remember_state
	.cfi_restore 30
	.cfi_restore 29
	.cfi_def_cfa_offset 0
	ret
.L55:
	.cfi_restore_state
	adrp	x3, .LANCHOR0
	adrp	x1, .LC0
	adrp	x0, .LC9
	add	x3, x3, :lo12:.LANCHOR0
	add	x1, x1, :lo12:.LC0
	add	x0, x0, :lo12:.LC9
	add	x3, x3, 24
	mov	w2, 18
	bl	__assert_fail
	.cfi_endproc
.LFE26:
	.size	page_node, .-page_node
	.section	.rodata.str1.8
	.align	3
.LC10:
	.string	"getrusage(RUSAGE_THREAD,&before)==0"
	.align	3
.LC11:
	.string	"getrusage(RUSAGE_THREAD,&after)==0"
	.align	3
.LC12:
	.string	"w->cpu_start==w->cpu && w->cpu_end==w->cpu"
	.text
	.align	2
	.p2align 4,,15
	.type	work, %function
work:
.LFB30:
	.cfi_startproc
	stp	x29, x30, [sp, -384]!
	.cfi_def_cfa_offset 384
	.cfi_offset 29, -384
	.cfi_offset 30, -376
	mov	x29, sp
	movi	v31.4s, 0
	stp	x19, x20, [sp, 16]
	stp	x21, x22, [sp, 32]
	.cfi_offset 19, -368
	.cfi_offset 20, -360
	.cfi_offset 21, -352
	.cfi_offset 22, -344
	ldr	w1, [x0, 56]
	mov	x19, x0
	str	q31, [sp, 240]
	stp	q31, q31, [sp, 256]
	stp	q31, q31, [sp, 288]
	stp	q31, q31, [sp, 320]
	str	q31, [sp, 352]
	sxtw	x0, w1
	cmp	x0, 1023
	bhi	.L59
	add	x2, sp, 240
	ubfx	x0, x0, 6, 32
	mov	x3, 1
	ldr	x2, [x2, x0, lsl 3]
	lsl	x1, x3, x1
	orr	x1, x2, x1
	add	x2, sp, 240
	str	x1, [x2, x0, lsl 3]
.L59:
	add	x2, sp, 240
	mov	x1, 128
	mov	w0, 0
	bl	sched_setaffinity
	cbnz	w0, .L69
	ldr	x0, [x19, 48]
	bl	pthread_barrier_wait
	add	w0, w0, 1
	cmp	w0, 1
	bhi	.L70
	add	x1, sp, 96
	mov	w0, 1
	bl	getrusage
	cbnz	w0, .L71
	bl	sched_getcpu
	mov	w2, w0
	add	x1, sp, 240
	mov	w0, 4
	str	w2, [x19, 60]
	bl	clock_gettime
	cbnz	w0, .L64
	mov	x20, 51712
	ldp	x2, x3, [sp, 240]
	add	x1, sp, 80
	mov	w0, 3
	movk	x20, 0x3b9a, lsl 16
	madd	x2, x2, x20, x3
	str	x2, [x19, 16]
	bl	clock_gettime
	cbnz	w0, .L64
	ldr	x2, [x19, 40]
	ldp	x0, x1, [x19]
	ldp	x21, x22, [sp, 80]
	mul	x21, x21, x20
	blr	x2
	add	x1, sp, 64
	mov	w0, 3
	bl	clock_gettime
	cbnz	w0, .L64
	ldp	x3, x2, [sp, 64]
	mul	x3, x3, x20
	sub	x2, x2, x21
	add	x1, sp, 48
	mov	w0, 4
	sub	x3, x3, x22
	add	x2, x2, x3
	str	x2, [x19, 32]
	bl	clock_gettime
	cbnz	w0, .L64
	ldp	x0, x1, [sp, 48]
	madd	x0, x0, x20, x1
	str	x0, [x19, 24]
	bl	sched_getcpu
	mov	w2, w0
	add	x1, sp, 240
	mov	w0, 1
	str	w2, [x19, 64]
	bl	getrusage
	cbnz	w0, .L72
	ldp	w1, w0, [x19, 56]
	cmp	w0, w1
	bne	.L66
	ldr	w1, [x19, 64]
	cmp	w0, w1
	bne	.L66
	ldr	q30, [sp, 160]
	ldr	q31, [sp, 304]
	mov	x0, 0
	ldr	x2, [sp, 232]
	ldr	x1, [sp, 376]
	sub	x1, x1, x2
	sub	v30.2d, v31.2d, v30.2d
	str	x1, [x19, 88]
	str	q30, [x19, 72]
	ldp	x19, x20, [sp, 16]
	ldp	x21, x22, [sp, 32]
	ldp	x29, x30, [sp], 384
	.cfi_remember_state
	.cfi_restore 30
	.cfi_restore 29
	.cfi_restore 21
	.cfi_restore 22
	.cfi_restore 19
	.cfi_restore 20
	.cfi_def_cfa_offset 0
	ret
.L64:
	.cfi_restore_state
	bl	ns.part.0
.L66:
	adrp	x3, .LANCHOR0
	adrp	x1, .LC0
	adrp	x0, .LC12
	add	x3, x3, :lo12:.LANCHOR0
	add	x1, x1, :lo12:.LC0
	add	x0, x0, :lo12:.LC12
	add	x3, x3, 40
	mov	w2, 43
	bl	__assert_fail
.L72:
	adrp	x3, .LANCHOR0
	adrp	x1, .LC0
	adrp	x0, .LC11
	add	x3, x3, :lo12:.LANCHOR0
	add	x1, x1, :lo12:.LC0
	add	x0, x0, :lo12:.LC11
	add	x3, x3, 40
	mov	w2, 42
	bl	__assert_fail
.L69:
	bl	pin.part.0
.L70:
	adrp	x3, .LANCHOR0
	adrp	x1, .LC0
	adrp	x0, .LC3
	add	x3, x3, :lo12:.LANCHOR0
	add	x1, x1, :lo12:.LC0
	add	x0, x0, :lo12:.LC3
	add	x3, x3, 40
	mov	w2, 37
	bl	__assert_fail
.L71:
	adrp	x3, .LANCHOR0
	adrp	x1, .LC0
	adrp	x0, .LC10
	add	x3, x3, :lo12:.LANCHOR0
	add	x1, x1, :lo12:.LC0
	add	x0, x0, :lo12:.LC10
	add	x3, x3, 40
	mov	w2, 38
	bl	__assert_fail
	.cfi_endproc
.LFE30:
	.size	work, .-work
	.section	.rodata.str1.8
	.align	3
.LC13:
	.string	"relaxed"
	.align	3
.LC14:
	.string	"acq_rel"
	.align	3
.LC15:
	.string	"seq_cst"
	.align	3
.LC16:
	.string	"counter!=MAP_FAILED"
	.align	3
.LC17:
	.string	"((uintptr_t)counter%128)==0"
	.align	3
.LC18:
	.ascii	"{\"threads\":%u,\"policy\":\"%s\",\"iterations_per_thread\":"
	.ascii	"%l"
	.string	"u,\"operations\":%lu,\"elapsed_ns\":%lu,\"cpu_sum_ns\":%lu,\"start_skew_ns\":%lu,\"minor_faults\":%ld,\"major_faults\":%ld,\"involuntary_switches\":%ld,\"controller_cpu\":12,\"first_worker_cpu\":4,\"numa_node\":0,\"page_checks\":2,\"counter\":%lu,\"lock_free\":true,\"correct\":true}\n"
	.section	.text.startup,"ax",@progbits
	.align	2
	.p2align 4,,15
	.global	main
	.type	main, %function
main:
.LFB32:
	.cfi_startproc
	sub	sp, sp, #304
	.cfi_def_cfa_offset 304
	stp	x29, x30, [sp, 32]
	.cfi_offset 29, -272
	.cfi_offset 30, -264
	add	x29, sp, 32
	stp	x21, x22, [sp, 64]
	cmp	w0, 4
	.cfi_offset 21, -240
	.cfi_offset 22, -232
	beq	.L74
.L76:
	mov	w21, 2
.L73:
	mov	w0, w21
	ldp	x29, x30, [sp, 32]
	ldp	x21, x22, [sp, 64]
	add	sp, sp, 304
	.cfi_remember_state
	.cfi_restore 21
	.cfi_restore 22
	.cfi_restore 29
	.cfi_restore 30
	.cfi_def_cfa_offset 0
	ret
.L74:
	.cfi_restore_state
	stp	x19, x20, [sp, 48]
	.cfi_offset 20, -248
	.cfi_offset 19, -256
	mov	x19, x1
	mov	w2, 10
	mov	x1, 0
	stp	x23, x24, [sp, 80]
	.cfi_offset 24, -216
	.cfi_offset 23, -224
	stp	d14, d15, [sp, 112]
	.cfi_offset 79, -184
	.cfi_offset 78, -192
	ldr	x0, [x19, 8]
	bl	__isoc23_strtoul
	mov	x20, x0
	mov	w24, w0
	ldr	x0, [x19, 24]
	mov	x1, 0
	bl	strtod
	fmov	d15, d0
	sub	w0, w20, #1
	cmp	w0, 1
	ccmp	w20, 4, 4, hi
	bne	.L103
	fcmpe	d0, #0.0
	bmi	.L103
	fmov	d31, 1.0e+0
	fcmpe	d0, d31
	bgt	.L103
	ldr	x21, [x19, 16]
	adrp	x1, .LC13
	adrp	x22, increment_relaxed
	add	x1, x1, :lo12:.LC13
	add	x22, x22, :lo12:increment_relaxed
	mov	x0, x21
	bl	strcmp
	mov	w2, w0
	adrp	x1, .LC14
	mov	x0, x21
	cmp	w2, 0
	add	x1, x1, :lo12:.LC14
	csel	x22, x22, xzr, eq
	bl	strcmp
	cbnz	w0, .L78
	adrp	x22, increment_acq_rel
	add	x22, x22, :lo12:increment_acq_rel
.L78:
	adrp	x1, .LC15
	mov	x0, x21
	add	x1, x1, :lo12:.LC15
	bl	strcmp
	cbz	w0, .L89
	cbz	x22, .L103
	stp	x25, x26, [sp, 96]
	.cfi_offset 26, -200
	.cfi_offset 25, -208
.L79:
	movi	v31.4s, 0
	mov	x23, 4096
	add	x3, sp, 184
	add	x2, sp, 176
	str	x23, [sp, 176]
	mov	x1, 128
	mov	w0, 0
	str	q31, [sp, 184]
	stp	q31, q31, [x3, 16]
	str	xzr, [sp, 296]
	stp	q31, q31, [x3, 48]
	stp	q31, q31, [x3, 80]
	bl	sched_setaffinity
	mov	w21, w0
	cbnz	w0, .L105
	mov	x1, x23
	mov	x5, 0
	mov	w4, -1
	mov	w3, 34
	mov	w2, 3
	mov	x0, 0
	bl	mmap
	mov	x26, x0
	cmn	x0, #1
	beq	.L106
	str	xzr, [x0]
	tst	x0, 127
	bne	.L107
	bl	page_node
	fcmp	d15, #0.0
	beq	.L90
	fcmpe	d15, #0.0
	bgt	.L92
	mov	x23, 34464
	movk	x23, 0x1, lsl 16
.L83:
	add	x8, sp, 176
	mov	x3, x22
	mov	x2, x23
	mov	w1, w20
	mov	x0, x26
	bl	run
	mov	x0, x26
	bl	page_node
	ldr	x2, [x19, 16]
	ldp	x3, x8, [sp, 208]
	ldr	x9, [x26]
	ldp	x7, x1, [sp, 192]
	adrp	x0, .LC18
	umull	x4, w23, w20
	stp	x1, x3, [sp]
	mov	x3, x23
	mov	w1, w20
	add	x0, x0, :lo12:.LC18
	ldp	x5, x6, [sp, 176]
	stp	x8, x9, [sp, 16]
	bl	printf
	mov	x0, x26
	mov	x1, 4096
	bl	munmap
	ldp	x19, x20, [sp, 48]
	.cfi_restore 20
	.cfi_restore 19
	ldp	x23, x24, [sp, 80]
	.cfi_restore 24
	.cfi_restore 23
	ldp	x25, x26, [sp, 96]
	.cfi_restore 26
	.cfi_restore 25
	ldp	d14, d15, [sp, 112]
	.cfi_restore 79
	.cfi_restore 78
	b	.L73
.L103:
	.cfi_offset 19, -256
	.cfi_offset 20, -248
	.cfi_offset 23, -224
	.cfi_offset 24, -216
	.cfi_offset 78, -192
	.cfi_offset 79, -184
	ldp	d14, d15, [sp, 112]
	.cfi_remember_state
	.cfi_restore 79
	.cfi_restore 78
	ldp	x19, x20, [sp, 48]
	.cfi_restore 20
	.cfi_restore 19
	ldp	x23, x24, [sp, 80]
	.cfi_restore 24
	.cfi_restore 23
	b	.L76
.L89:
	.cfi_restore_state
	adrp	x22, increment_seq_cst
	stp	x25, x26, [sp, 96]
	.cfi_offset 26, -200
	.cfi_offset 25, -208
	add	x22, x22, :lo12:increment_seq_cst
	b	.L79
.L90:
	mov	x23, 1000
	b	.L83
.L92:
	mov	w1, w20
	add	x8, sp, 128
	mov	x3, x22
	mov	x2, 10000
	mov	x0, x26
	mov	x23, 34464
	bl	run
	mov	x1, 225833675390976
	mov	w25, 10
	movk	x23, 0x1, lsl 16
	movk	x1, 0x41cd, lsl 48
	fmov	d14, x1
	b	.L86
.L108:
	uxtw	x23, w23
	lsl	x23, x23, 1
.L86:
	add	x8, sp, 176
	mov	x3, x22
	mov	x2, x23
	mov	w1, w24
	mov	x0, x26
	bl	run
	ldr	d30, [sp, 176]
	fmul	d31, d15, d14
	ucvtf	d30, d30
	fcmpe	d30, d31
	bge	.L83
	subs	w25, w25, #1
	bne	.L108
	b	.L83
.L107:
	adrp	x3, .LANCHOR0
	adrp	x1, .LC0
	adrp	x0, .LC17
	add	x3, x3, :lo12:.LANCHOR0
	add	x1, x1, :lo12:.LC0
	add	x0, x0, :lo12:.LC17
	add	x3, x3, 48
	mov	w2, 80
	bl	__assert_fail
.L106:
	adrp	x3, .LANCHOR0
	adrp	x1, .LC0
	adrp	x0, .LC16
	add	x3, x3, :lo12:.LANCHOR0
	add	x1, x1, :lo12:.LC0
	add	x0, x0, :lo12:.LC16
	add	x3, x3, 48
	mov	w2, 79
	bl	__assert_fail
.L105:
	bl	pin.part.0
	.cfi_endproc
.LFE32:
	.size	main, .-main
	.section	.rodata
	.align	3
	.set	.LANCHOR0,. + 0
	.type	__PRETTY_FUNCTION__.3, %object
	.size	__PRETTY_FUNCTION__.3, 4
__PRETTY_FUNCTION__.3:
	.string	"run"
	.zero	4
	.type	__PRETTY_FUNCTION__.4, %object
	.size	__PRETTY_FUNCTION__.4, 4
__PRETTY_FUNCTION__.4:
	.string	"pin"
	.zero	4
	.type	__PRETTY_FUNCTION__.1, %object
	.size	__PRETTY_FUNCTION__.1, 3
__PRETTY_FUNCTION__.1:
	.string	"ns"
	.zero	5
	.type	__PRETTY_FUNCTION__.0, %object
	.size	__PRETTY_FUNCTION__.0, 10
__PRETTY_FUNCTION__.0:
	.string	"page_node"
	.zero	6
	.type	__PRETTY_FUNCTION__.2, %object
	.size	__PRETTY_FUNCTION__.2, 5
__PRETTY_FUNCTION__.2:
	.string	"work"
	.zero	3
	.type	__PRETTY_FUNCTION__.5, %object
	.size	__PRETTY_FUNCTION__.5, 5
__PRETTY_FUNCTION__.5:
	.string	"main"
	.ident	"GCC: (GNU) 14.3.0"
	.section	.note.GNU-stack,"",@progbits
