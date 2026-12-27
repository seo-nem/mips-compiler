.data
v_a: .word 0
v_b: .word 0
v_t: .word 0
v_x: .word 0
.text
.globl main
main:
    li $t0, 3
    sw $t0, v_a
    li $t1, 4
    sw $t1, v_b
    lw $t2, v_a
    lw $t3, v_b
    mul $t4, $t2, $t3
    sw $t4, v_t
    li $t5, 5
    sw $t5, v_x
    li $t6, 7
    sw $t6, v_x
    lw $t7, v_x
    move $a0, $t7
    li $v0, 1
    syscall
    li $a0, 10
    li $v0, 11
    syscall
    li $v0, 10
    syscall
