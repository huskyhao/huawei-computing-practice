	.arch armv8.2-a+crc
	.file	"kernels.c"
	.text
	.align	2
	.p2align 4,,15
	.global	sum_branch
	.type	sum_branch, %function
sum_branch:
.LFB0:
	.cfi_startproc
	stp	x29, x30, [sp, -16]!
	.cfi_def_cfa_offset 16
	.cfi_offset 29, -16
	.cfi_offset 30, -8
	mov	x29, sp
	cbz	x1, .L5
	mov	x2, x0
	mov	x0, 0
	add	x3, x2, x1, lsl 2
	.p2align 3,,7
.L4:
	ldr	w1, [x2]
	add	x2, x2, 4
	lsr	w4, w1, 1
	tbz	x1, 0, .L3
	add	x0, x0, x4
.L3:
	cmp	x3, x2
	bne	.L4
	ldp	x29, x30, [sp], 16
	.cfi_remember_state
	.cfi_restore 30
	.cfi_restore 29
	.cfi_def_cfa_offset 0
	ret
	.p2align 2,,3
.L5:
	.cfi_restore_state
	mov	x0, 0
	ldp	x29, x30, [sp], 16
	.cfi_restore 30
	.cfi_restore 29
	.cfi_def_cfa_offset 0
	ret
	.cfi_endproc
.LFE0:
	.size	sum_branch, .-sum_branch
	.align	2
	.p2align 4,,15
	.global	sum_mask
	.type	sum_mask, %function
sum_mask:
.LFB1:
	.cfi_startproc
	stp	x29, x30, [sp, -16]!
	.cfi_def_cfa_offset 16
	.cfi_offset 29, -16
	.cfi_offset 30, -8
	mov	x29, sp
	cbz	x1, .L15
	mov	x2, x0
	mov	x0, 0
	add	x4, x2, x1, lsl 2
	.p2align 3,,7
.L14:
	ldr	w1, [x2], 4
	lsr	w3, w1, 1
	and	w1, w1, 1
	umaddl	x0, w1, w3, x0
	cmp	x4, x2
	bne	.L14
	ldp	x29, x30, [sp], 16
	.cfi_remember_state
	.cfi_restore 30
	.cfi_restore 29
	.cfi_def_cfa_offset 0
	ret
	.p2align 2,,3
.L15:
	.cfi_restore_state
	mov	x0, 0
	ldp	x29, x30, [sp], 16
	.cfi_restore 30
	.cfi_restore 29
	.cfi_def_cfa_offset 0
	ret
	.cfi_endproc
.LFE1:
	.size	sum_mask, .-sum_mask
	.ident	"GCC: (GNU) 14.3.0"
	.section	.note.GNU-stack,"",@progbits
