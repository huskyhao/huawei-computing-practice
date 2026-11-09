	.arch armv8.2-a+crc
	.file	"kernels.c"
	.text
	.align	2
	.p2align 4,,15
	.global	read_sum
	.type	read_sum, %function
read_sum:
.LFB0:
	.cfi_startproc
	stp	x29, x30, [sp, -16]!
	.cfi_def_cfa_offset 16
	.cfi_offset 29, -16
	.cfi_offset 30, -8
	mov	x29, sp
	cbz	x1, .L4
	mov	x2, x0
	mov	x0, 0
	add	x3, x2, x1, lsl 3
	.p2align 3,,7
.L3:
	ldr	x1, [x2], 8
	add	x0, x0, x1
	cmp	x3, x2
	bne	.L3
	ldp	x29, x30, [sp], 16
	.cfi_remember_state
	.cfi_restore 30
	.cfi_restore 29
	.cfi_def_cfa_offset 0
	ret
	.p2align 2,,3
.L4:
	.cfi_restore_state
	mov	x0, 0
	ldp	x29, x30, [sp], 16
	.cfi_restore 30
	.cfi_restore 29
	.cfi_def_cfa_offset 0
	ret
	.cfi_endproc
.LFE0:
	.size	read_sum, .-read_sum
	.align	2
	.p2align 4,,15
	.global	write_values
	.type	write_values, %function
write_values:
.LFB1:
	.cfi_startproc
	stp	x29, x30, [sp, -16]!
	.cfi_def_cfa_offset 16
	.cfi_offset 29, -16
	.cfi_offset 30, -8
	mov	x29, sp
	cbz	x1, .L8
	add	x1, x0, x1, lsl 3
	.p2align 3,,7
.L10:
	str	x2, [x0], 8
	add	x2, x2, 17
	cmp	x0, x1
	bne	.L10
.L8:
	ldp	x29, x30, [sp], 16
	.cfi_restore 30
	.cfi_restore 29
	.cfi_def_cfa_offset 0
	ret
	.cfi_endproc
.LFE1:
	.size	write_values, .-write_values
	.align	2
	.p2align 4,,15
	.global	touch_pages
	.type	touch_pages, %function
touch_pages:
.LFB2:
	.cfi_startproc
	stp	x29, x30, [sp, -16]!
	.cfi_def_cfa_offset 16
	.cfi_offset 29, -16
	.cfi_offset 30, -8
	mov	x29, sp
	cbz	x1, .L16
	mov	x2, 0
	.p2align 3,,7
.L18:
	str	xzr, [x0, x2, lsl 3]
	add	x2, x2, 512
	cmp	x1, x2
	bhi	.L18
.L16:
	ldp	x29, x30, [sp], 16
	.cfi_restore 30
	.cfi_restore 29
	.cfi_def_cfa_offset 0
	ret
	.cfi_endproc
.LFE2:
	.size	touch_pages, .-touch_pages
	.ident	"GCC: (GNU) 14.3.0"
	.section	.note.GNU-stack,"",@progbits
